#!/usr/bin/env python3
"""Drive a local Chrome or Edge over the DevTools protocol with the standard library only.

`pfui.py shots` asks the browser for one screenshot per process. That cannot
measure anything on the page, and cannot wait for it. This module keeps one
headless browser open and talks to it: load a page, wait until it has settled,
size the viewport, run a script in it, take a screenshot.

It speaks just enough WebSocket (RFC 6455) for that: one client, text frames,
no extensions. Nothing is installed and nothing leaves 127.0.0.1.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlsplit

WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
SETTLE = (
    "new Promise(function (done) {"
    " var fonts = document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve();"
    # A headless browser may draw no frame at all, so the two frames are waited for only briefly.
    " fonts.then(function () { var spare = setTimeout(function () { done(false); }, 200);"
    " requestAnimationFrame(function () { requestAnimationFrame(function () { clearTimeout(spare); done(true); }); }); });"
    " setTimeout(function () { done(false); }, 3000);"
    "})"
)


TRACE = os.environ.get("PFUI_CAPTURE_TRACE") == "1"
STARTED = time.time()


def trace(text: str) -> None:
    """With PFUI_CAPTURE_TRACE=1, say on stderr when each step with the browser ends."""
    if TRACE:
        print("capture %6.2fs %s" % (time.time() - STARTED, text), file=sys.stderr, flush=True)


class CaptureError(RuntimeError):
    """The browser could not be started, reached or made to answer."""


class WebSocket:
    """A minimal WebSocket client: enough to exchange JSON text messages with a local browser."""

    def __init__(self, url: str, timeout: float = 30.0) -> None:
        parts = urlsplit(url)
        if parts.scheme != "ws" or parts.hostname not in {"127.0.0.1", "localhost"}:
            raise CaptureError("only a local ws:// address is used, got %s" % url)
        self.sock = socket.create_connection((parts.hostname, parts.port or 80), timeout=timeout)
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.buffer = b""
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        request = (
            "GET %s HTTP/1.1\r\nHost: %s:%d\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
            "Sec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n" % (parts.path or "/", parts.hostname, parts.port or 80, key)
        )
        self.sock.sendall(request.encode("ascii"))
        head = self._until(b"\r\n\r\n").decode("latin-1")
        accept = base64.b64encode(hashlib.sha1((key + WS_GUID).encode("ascii")).digest()).decode("ascii")
        if " 101 " not in head.split("\r\n", 1)[0] or accept.lower() not in head.lower():
            raise CaptureError("the browser refused the connection: %s" % head.split("\r\n", 1)[0])

    def _until(self, mark: bytes) -> bytes:
        while mark not in self.buffer:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise CaptureError("the browser closed the connection")
            self.buffer += chunk
        head, self.buffer = self.buffer.split(mark, 1)
        return head

    def _take(self, count: int) -> bytes:
        while len(self.buffer) < count:
            chunk = self.sock.recv(max(65536, count - len(self.buffer)))
            if not chunk:
                raise CaptureError("the browser closed the connection")
            self.buffer += chunk
        data, self.buffer = self.buffer[:count], self.buffer[count:]
        return data

    def _frame(self, opcode: int, payload: bytes) -> None:
        mask = os.urandom(4)
        length = len(payload)
        if length < 126:
            head = struct.pack("!BB", 0x80 | opcode, 0x80 | length)
        elif length < 65536:
            head = struct.pack("!BBH", 0x80 | opcode, 0x80 | 126, length)
        else:
            head = struct.pack("!BBQ", 0x80 | opcode, 0x80 | 127, length)
        # XOR with the repeated mask in one big-integer operation; byte-by-byte is slow for long scripts.
        repeated = (mask * (length // 4 + 1))[:length]
        masked = (int.from_bytes(payload, "big") ^ int.from_bytes(repeated, "big")).to_bytes(length, "big") if length else b""
        self.sock.sendall(head + mask + masked)

    def send(self, text: str) -> None:
        self._frame(0x1, text.encode("utf-8"))

    def receive(self, timeout: float) -> Optional[str]:
        """The next text message, or None when none arrives in time."""
        self.sock.settimeout(timeout)
        message = b""
        try:
            while True:
                first, second = struct.unpack("!BB", self._take(2))
                opcode, length = first & 0x0F, second & 0x7F
                if length == 126:
                    length = struct.unpack("!H", self._take(2))[0]
                elif length == 127:
                    length = struct.unpack("!Q", self._take(8))[0]
                payload = self._take(length)
                if opcode == 0x9:
                    self._frame(0xA, payload)
                    continue
                if opcode == 0x8:
                    raise CaptureError("the browser closed the connection")
                if opcode in (0x0, 0x1, 0x2):
                    message += payload
                    if first & 0x80:
                        return message.decode("utf-8", "replace")
        except socket.timeout:
            if message or self.buffer:
                raise CaptureError("the browser stopped in the middle of a message")
            return None

    def close(self) -> None:
        try:
            self._frame(0x8, b"")
        except OSError:
            pass
        try:
            self.sock.close()
        except OSError:
            pass


class Browser:
    """One headless browser with one page, closed and cleaned up by close() or `with`."""

    def __init__(self, executable: str, sandbox: bool = True, timeout: float = 30.0) -> None:
        self.timeout = timeout
        self.profile = tempfile.mkdtemp(prefix="pfui-capture-")
        self.process: Optional[subprocess.Popen] = None
        self.socket: Optional[WebSocket] = None
        self.next_id = 0
        self.session: Optional[str] = None
        self.events: List[Dict[str, object]] = []
        command = [
            executable, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--no-default-browser-check",
            "--disable-extensions", "--force-device-scale-factor=1", "--remote-debugging-port=0", "--user-data-dir=%s" % self.profile, "about:blank",
        ]
        if not sandbox:
            command.insert(1, "--no-sandbox")
        try:
            self.process = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            trace("started %s" % Path(executable).name)
            self.socket = WebSocket(self._endpoint(), timeout)
            trace("connected")
            target = self.call("Target.createTarget", {"url": "about:blank"}, browser=True)["targetId"]
            self.session = str(self.call("Target.attachToTarget", {"targetId": target, "flatten": True}, browser=True)["sessionId"])
            for domain in ("Page", "Runtime", "Log"):
                self.call("%s.enable" % domain)
        except (OSError, CaptureError, KeyError) as exc:
            self.close()
            raise CaptureError("could not start %s for capture: %s" % (Path(executable).name, exc))

    def __enter__(self) -> "Browser":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _endpoint(self) -> str:
        """The browser writes its port and address into the profile once it listens."""
        marker = Path(self.profile) / "DevToolsActivePort"
        deadline = time.time() + self.timeout
        while time.time() < deadline:
            if self.process is not None and self.process.poll() is not None:
                raise CaptureError("the browser exited at once (code %s)" % self.process.returncode)
            try:
                lines = marker.read_text(encoding="utf-8").split()
            except OSError:
                lines = []
            if len(lines) >= 2 and lines[0].isdigit():
                return "ws://127.0.0.1:%s%s" % (lines[0], lines[1])
            time.sleep(0.05)
        raise CaptureError("the browser did not open its DevTools port in %ds" % self.timeout)

    def call(self, method: str, params: Optional[Dict[str, object]] = None, browser: bool = False, timeout: Optional[float] = None) -> Dict[str, object]:
        if self.socket is None:
            raise CaptureError("the browser is closed")
        self.next_id += 1
        wanted = self.next_id
        message: Dict[str, object] = {"id": wanted, "method": method, "params": params or {}}
        if not browser and self.session:
            message["sessionId"] = self.session
        self.socket.send(json.dumps(message))
        deadline = time.time() + (timeout or self.timeout)
        while True:
            left = deadline - time.time()
            text = self.socket.receive(left) if left > 0 else None
            if text is None:
                trace("%s: no answer" % method)
                raise CaptureError("%s got no answer in %ds" % (method, timeout or self.timeout))
            answer = json.loads(text)
            if answer.get("id") == wanted:
                trace(method)
                if "error" in answer:
                    raise CaptureError("%s: %s" % (method, answer["error"].get("message", answer["error"])))
                return answer.get("result", {})
            if "method" in answer:
                self.events.append(answer)

    def wait_event(self, name: str, timeout: float) -> bool:
        deadline = time.time() + timeout
        while True:
            for index, event in enumerate(self.events):
                if event.get("method") == name:
                    # Only this one is used up: an error raised before it is still to be reported.
                    del self.events[index]
                    return True
            left = deadline - time.time()
            text = self.socket.receive(left) if left > 0 and self.socket is not None else None
            if text is None:
                return False
            answer = json.loads(text)
            if "method" in answer:
                self.events.append(answer)

    def resize(self, width: int, height: int) -> None:
        self.call("Emulation.setDeviceMetricsOverride", {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": False})

    def open(self, url: str, settle: bool = True) -> List[str]:
        """Load a page and wait for it; returns the script errors it raised while loading."""
        self.events = []
        result = self.call("Page.navigate", {"url": url})
        if result.get("errorText"):
            raise CaptureError("%s: %s" % (url, result["errorText"]))
        # Moving to another #fragment of the page already open loads nothing, and the browser names no loader for it.
        loaded = "loaderId" not in result or self.wait_event("Page.loadEventFired", self.timeout)
        trace("load event" if loaded else "no load event")
        if not loaded:
            raise CaptureError("%s did not finish loading in %ds" % (url, self.timeout))
        if settle:
            self.evaluate(SETTLE)
        return self.errors()

    def errors(self) -> List[str]:
        found: List[str] = []
        for event in self.events:
            params = event.get("params") if isinstance(event.get("params"), dict) else {}
            if event.get("method") == "Runtime.exceptionThrown":
                details = params.get("exceptionDetails", {})  # type: ignore[union-attr]
                text = (details.get("exception") or {}).get("description") or details.get("text") or "script error"
                found.append(str(text).splitlines()[0][:240])
            elif event.get("method") == "Log.entryAdded":
                entry = params.get("entry", {})  # type: ignore[union-attr]
                if entry.get("level") == "error" and not str(entry.get("url", "")).endswith("/favicon.ico"):
                    found.append(("%s %s" % (entry.get("text", ""), entry.get("url", ""))).strip()[:240])
        return found

    def evaluate(self, expression: str, timeout: Optional[float] = None) -> object:
        result = self.call("Runtime.evaluate", {"expression": expression, "returnByValue": True, "awaitPromise": True}, timeout=timeout)
        if result.get("exceptionDetails"):
            details = result["exceptionDetails"]
            raise CaptureError(str((details.get("exception") or {}).get("description") or details.get("text") or "script error").splitlines()[0])  # type: ignore[union-attr]
        return (result.get("result") or {}).get("value")  # type: ignore[union-attr]

    def screenshot(self, target: Path, full_page: bool = False) -> Tuple[int, int]:
        params: Dict[str, object] = {"format": "png"}
        if full_page:
            params["captureBeyondViewport"] = True
            size = self.evaluate("[Math.ceil(document.documentElement.scrollWidth), Math.ceil(document.documentElement.scrollHeight)]")
            if isinstance(size, list) and len(size) == 2:
                params["clip"] = {"x": 0, "y": 0, "width": min(int(size[0]), 4096), "height": min(int(size[1]), 16384), "scale": 1}
        data = base64.b64decode(str(self.call("Page.captureScreenshot", params)["data"]))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")

    def close(self) -> None:
        if self.socket is not None:
            try:
                self.call("Browser.close", browser=True, timeout=3)
            except (CaptureError, OSError, ValueError):
                pass
            self.socket.close()
            self.socket = None
            trace("asked to close")
        if self.process is not None:
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                try:
                    self.process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    pass
            trace("browser gone")
            self.process = None
        # The browser can still hold a file for a moment on Windows; a leftover temp folder is harmless.
        shutil.rmtree(self.profile, ignore_errors=True)


# What a rendered page can be measured for. Each finding names the element so it can be found again.
PROBE = r"""
(function probe(options) {
  var out = [];
  var seen = {};
  var vw = window.innerWidth;
  function visible(el) {
    if (!el.getClientRects().length) return false;
    var style = getComputedStyle(el);
    var box = el.getBoundingClientRect();
    // One pixel and clipped is text kept for screen readers only: nothing to see, nothing to press.
    if (box.width <= 2 || box.height <= 2) return false;
    return style.visibility !== "hidden" && style.opacity !== "0";
  }
  function selectorFor(element) {
    var parts = [];
    var node = element;
    while (node && node.nodeType === 1 && node !== document.body && node !== document.documentElement && parts.length < 14) {
      if (node.id && /^[A-Za-z][\w-]*$/.test(node.id) && document.querySelectorAll("#" + node.id).length === 1) { parts.unshift("#" + node.id); return parts.join(" > "); }
      var view = node.getAttribute("data-state-view");
      if (view && /^[a-z0-9-]+$/.test(view) && document.querySelectorAll('[data-state-view="' + view + '"]').length === 1) { parts.unshift('[data-state-view="' + view + '"]'); return parts.join(" > "); }
      var tag = node.tagName.toLowerCase();
      var position = 1, alike = 0, parent = node.parentElement;
      for (var i = 0; parent && i < parent.children.length; i += 1) {
        if (parent.children[i].tagName !== node.tagName) continue;
        alike += 1;
        if (parent.children[i] === node) position = alike;
      }
      parts.unshift(alike > 1 ? tag + ":nth-of-type(" + position + ")" : tag);
      node = parent;
    }
    return parts.length ? "body > " + parts.join(" > ") : "body";
  }
  function labelFor(el) {
    var named = el.getAttribute("aria-label") || el.getAttribute("alt") || el.getAttribute("placeholder") || el.getAttribute("title");
    var text = (named || el.textContent || "").replace(/\s+/g, " ").trim();
    return text ? text.slice(0, 80) : el.tagName.toLowerCase();
  }
  function add(rule, el, detail) {
    var selector = selectorFor(el);
    if (seen[rule + selector] || out.length >= 40) return;
    seen[rule + selector] = true;
    var box = el.getBoundingClientRect();
    out.push({ rule: rule, selector: selector, label: labelFor(el), detail: detail, rect: [Math.round(box.left), Math.round(box.top), Math.round(box.width), Math.round(box.height)] });
  }
  function ownText(el) {
    for (var i = 0; i < el.childNodes.length; i += 1) if (el.childNodes[i].nodeType === 3 && el.childNodes[i].nodeValue.trim()) return true;
    return false;
  }
  function scrolls(el) {
    for (var node = el.parentElement; node && node !== document.documentElement; node = node.parentElement) {
      var style = getComputedStyle(node);
      if (/(auto|scroll)/.test(style.overflowX) && node.scrollWidth > node.clientWidth) return true;
    }
    return false;
  }

  var all = document.body ? document.body.querySelectorAll("*") : [];
  var wide = document.documentElement.scrollWidth - vw;
  if (wide > 1) {
    var offenders = [];
    for (var a = 0; a < all.length; a += 1) {
      var el = all[a];
      if (!visible(el) || scrolls(el)) continue;
      var box = el.getBoundingClientRect();
      if (box.right > vw + 1 && box.width <= vw * 3) offenders.push(el);
      // Content wider than its own box (a long word, a fixed-width child) widens the page without the box moving.
      else if (getComputedStyle(el).overflowX === "visible" && el.scrollWidth > el.clientWidth + 1 && box.left + el.scrollWidth > vw + 1 && el.clientWidth > 0) offenders.push(el);
    }
    // Report the innermost ones: an ancestor is only wide because of what it holds.
    offenders.filter(function (el) { return !offenders.some(function (other) { return other !== el && el.contains(other); }); }).slice(0, 4).forEach(function (el) {
      var edge = Math.max(el.getBoundingClientRect().right, el.getBoundingClientRect().left + el.scrollWidth);
      add("page-overflow", el, "reaches " + Math.round(edge - vw) + "px past the right edge at " + vw + "px wide; the page scrolls sideways");
    });
    if (!out.length) add("page-overflow", document.body, "the page is " + Math.round(wide) + "px wider than the " + vw + "px window and scrolls sideways");
  }
  for (var b = 0; b < all.length; b += 1) {
    var node = all[b];
    if (!visible(node)) continue;
    var style = getComputedStyle(node);
    if (ownText(node) && /(hidden|clip)/.test(style.overflowX) && node.scrollWidth > node.clientWidth + 1 && style.textOverflow !== "ellipsis") {
      add("clipped-text", node, "text is cut off with no ellipsis: " + (node.scrollWidth - node.clientWidth) + "px of it is hidden");
    } else if (ownText(node) && /(hidden|clip)/.test(style.overflowY) && node.scrollHeight > node.clientHeight + 2 && !style.webkitLineClamp.match(/\d/) && style.textOverflow !== "ellipsis" && node.clientHeight > 0) {
      add("clipped-text", node, "text is cut off at the bottom: " + (node.scrollHeight - node.clientHeight) + "px of it is hidden");
    }
    if (node.tagName === "IMG" && node.complete && node.naturalWidth === 0 && node.getAttribute("src")) add("broken-image", node, "the image did not load: " + node.getAttribute("src"));
  }
  var controls = document.querySelectorAll("a[href], button, input:not([type=hidden]), select, textarea, summary, [role=button], [role=tab], [role=menuitem], [role=checkbox], [role=switch], [role=link]");
  var targets = [];
  for (var c = 0; c < controls.length; c += 1) {
    var control = controls[c];
    if (control.disabled || control.closest("[inert], [aria-hidden=true]")) continue;
    // A checkbox or radio is pressed through its label, so the label is the target.
    var label = /^(checkbox|radio)$/.test(control.type || "") ? (control.closest("label") || (control.id && document.querySelector('label[for="' + control.id + '"]'))) : null;
    var subject = label || control;
    if (!visible(subject)) continue;
    if (control.tagName === "A" && getComputedStyle(control).display === "inline" && control.closest("p, li, td, dd, blockquote, figcaption, label, span")) continue;
    targets.push({ el: control, subject: subject, rect: subject.getBoundingClientRect() });
  }
  targets.forEach(function (entry) {
    var rect = entry.rect, size = options.target;
    var w = Math.round(rect.width * 10) / 10, h = Math.round(rect.height * 10) / 10;
    if (w >= size - 0.5 && h >= size - 0.5) return;
    // A smaller control still passes when nothing else pressable lies within the target-sized square around its centre.
    var cx = rect.left + rect.width / 2, cy = rect.top + rect.height / 2, half = size / 2;
    var crowded = targets.some(function (other) {
      if (other === entry || other.subject.contains(entry.subject) || entry.subject.contains(other.subject)) return false;
      return other.rect.left < cx + half && other.rect.right > cx - half && other.rect.top < cy + half && other.rect.bottom > cy - half;
    });
    if (crowded) add("small-target", entry.subject, "is " + w + " by " + h + "px and another control sits within " + size + "px of its centre, so a press can land on the wrong one");
  });
  return out;
})
"""


def probe_page(browser: Browser, url: str, width: int, height: int, target: int) -> Dict[str, object]:
    """Measure one address at one size: sideways scroll, clipped text, small targets, broken images, missing files, script errors."""
    browser.resize(width, height)
    browser.open(url)
    findings = browser.evaluate("%s(%s)" % (PROBE, json.dumps({"target": target})))
    result = list(findings) if isinstance(findings, list) else []
    errors = browser.errors()
    for message in errors[:5]:
        # A file the page asks for and does not get is its own finding: nothing ran wrongly, something is absent.
        rule = "missing-file" if message.startswith("Failed to load resource") else "script-error"
        result.append({"rule": rule, "selector": None, "label": "", "detail": message, "rect": None})
    return {"url": url, "width": width, "height": height, "findings": result}
