#!/usr/bin/env python3
"""The local preview server and the data behind the review workbench.

Serves a folder on 127.0.0.1 and adds, under /__pfui/:

  /__pfui/               the review workbench
  /__pfui/manifest.json  projects, screens, pages and where each stands
  /__pfui/api/project    one project in full: rounds, comments, brief (GET)
  /__pfui/api/comment    the user's comment on a page (POST)
  /__pfui/api/item       close, reopen, reword or delete a comment (POST)
  /__pfui/api/decision   approve, or request changes (POST)
  /__pfui/api/stop       confirm the brief, or choose a direction (POST)
  /__pfui/events         server-sent events when files on disk change

Requests must name this machine in their Host header, and a write must carry
the session token and come from the workbench's own origin, so another web page
open in the same browser cannot read or change a project. That keeps other
sites out; it does not make an approval tamper-proof, since anything that can
write the project's files can write its records too.

Standard library only (Python 3.9+).
"""

from __future__ import annotations

import http.server
import json
from pathlib import Path
import queue
import re
import secrets
import socketserver
import threading
import time
from typing import Dict, List, Optional, Set, Tuple
from urllib.parse import parse_qs, unquote, urlsplit

import pfui_records as records
import pfui_review as review_ops
from pfui_review import Refusal

SKILL_ROOT = Path(__file__).resolve().parent.parent
WORKBENCH = SKILL_ROOT / "assets" / "review"
STATIC_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
}
STATIC_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*\Z")
MAX_BODY = 64 * 1024
WATCH_INTERVAL = 0.6
WATCH_SLOW_FILES = 4000


def workbench_file(route: str) -> Optional[Tuple[Path, str]]:
    """The workbench's own file behind a /__pfui/ address: a plain name in assets/review, nothing deeper."""
    name = route[len("/__pfui/"):] or "review.html"
    content_type = STATIC_TYPES.get(Path(name).suffix)
    if content_type is None or not STATIC_NAME.match(name):
        return None
    path = WORKBENCH / name
    return (path, content_type) if path.is_file() else None


def workbench_stamp() -> str:
    """When a decision was made in the workbench, as its evidence records it."""
    return time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())


def owning_project(page: str, projects: List[str]) -> Optional[str]:
    """The deepest project folder a page sits in."""
    best: Optional[str] = None
    for path in projects:
        if path == ".":
            best = best or "."
        elif page.startswith(path + "/") and (best in (None, ".") or len(path) > len(str(best))):
            best = path
    return best


def round_summary(round_: Optional[Dict[str, object]]) -> Optional[Dict[str, object]]:
    if round_ is None:
        return None
    return {key: round_.get(key) for key in ("n", "assets", "submittedAt", "note", "questions", "changes", "shots", "decisions")}


def last_activity(project: Path, log: Dict[str, object]) -> Optional[str]:
    stamps = [str(item.get("at")) for item in list(log.get("events", [])) + list(log.get("items", [])) if isinstance(item, dict) and item.get("at")]  # type: ignore[arg-type]
    stamps.extend(str(round_.get("submittedAt")) for round_ in records.rounds_of(log) if round_.get("submittedAt"))
    return max(stamps) if stamps else None


def project_entry(project: Path, root: Path) -> Dict[str, object]:
    """A project as the workbench lists it: its status plus screens, flows and the latest round."""
    entry = review_ops.project_status(project, root)
    config = records.load_config(project)
    prefix = "" if entry["path"] == "." else "%s/" % entry["path"]
    try:
        log = records.load_log(project)
    except records.RecordError:
        log = records.empty_log()
    screens = []
    for screen in records.screens_of(project, config):
        item = dict(screen)
        item["url"] = prefix + str(screen["page"])
        screens.append(item)
    entry["screens"] = screens
    entry["flows"] = records.flows_of(config)
    entry["latestRound"] = round_summary(records.last_round(log))
    entry["lastActivity"] = last_activity(project, log)
    entry["prefix"] = prefix
    entry["briefState"] = records.brief_state(project)[0]
    if config is not None:
        stops = config.get("stops")
        if isinstance(stops, dict):
            entry["stops"] = {"brief": stops.get("brief"), "direction": stops.get("direction"), "chosen": config.get("chosenDirection")}
        for key in ("brand", "calibration"):
            if isinstance(config.get(key), dict):
                entry[key] = config[key]
    return entry


def build_manifest(root: Path) -> Dict[str, object]:
    """Everything under a served folder: design projects with their status, and every HTML page."""
    root = root.resolve()
    folders = records.find_projects(root)
    projects = [project_entry(folder, root) for folder in folders]
    paths = [str(entry["path"]) for entry in projects]
    contract_states: Dict[str, List[str]] = {}
    for folder, entry in zip(folders, projects):
        contract = records.load_json(folder / records.CONTRACT_NAME)
        for surface in (contract.get("surfaces") or []) if isinstance(contract, dict) else []:
            prototype = surface.get("prototype") if isinstance(surface, dict) else None
            if isinstance(prototype, dict) and isinstance(prototype.get("entry"), str) and isinstance(prototype.get("states"), list):
                contract_states[str(entry["prefix"]) + prototype["entry"]] = [str(state) for state in prototype["states"]]
    pages = []
    for path in records.walk_files(root, max_depth=4):
        relative = path.relative_to(root)
        if path.suffix.lower() not in {".html", ".htm"} or records.OUTPUT_DIRS & set(relative.parts[:-1]):
            continue
        text = records.read_page(path)
        scan = records.scan_page(text)
        name = relative.as_posix()
        pages.append({
            "path": name,
            "kind": "page",
            "title": records.page_title(text),
            "project": owning_project(name, paths),
            "states": scan["states"] or contract_states.get(name, []),
            "variants": scan["variants"],
            "fixtures": scan["fixtures"],
        })
    pages.sort(key=lambda page: (page["path"] not in {"index.html", records.GALLERY_PAGE, records.SPEC_PAGE}, page["path"]))
    return {"schemaVersion": 2, "root": str(root), "skill": records.skill_version(), "projects": projects, "pages": pages}


def project_detail(project: Path, root: Path) -> Dict[str, object]:
    """One project in full, for its page in the workbench."""
    entry = project_entry(project, root)
    try:
        log = records.load_log(project)
    except records.RecordError as exc:
        log = records.empty_log()
        entry.setdefault("problems", []).append(str(exc))  # type: ignore[union-attr]
    state, unwritten = records.brief_state(project)
    text = None
    if state != "missing":
        try:
            text = (project / records.BRIEF_NAME).read_text(encoding="utf-8")[:60000]
        except (OSError, UnicodeError):
            text = None
    entry["brief"] = {"state": state, "unwritten": unwritten, "text": text}
    entry["rounds"] = records.rounds_of(log)
    entry["items"] = [item for item in log.get("items", []) if isinstance(item, dict)]  # type: ignore[union-attr]
    entry["events"] = [event for event in log.get("events", []) if isinstance(event, dict)]  # type: ignore[union-attr]
    return entry


# --------------------------------------------------------------------------
# Watching the folder
# --------------------------------------------------------------------------


class Watcher:
    """Polls file times under the root and tells every open workbench what changed."""

    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        self.subscribers: List["queue.Queue[Dict[str, object]]"] = []
        self.lock = threading.Lock()
        self.thread: Optional[threading.Thread] = None
        self.stopped = threading.Event()

    def snapshot(self) -> Dict[str, Tuple[int, int]]:
        seen: Dict[str, Tuple[int, int]] = {}
        for path in records.walk_files(self.root, max_depth=5):
            relative = path.relative_to(self.root)
            if records.OUTPUT_DIRS & set(relative.parts[:-1]) or path.name == records.LOCK_NAME or path.name.endswith(".tmp"):
                continue
            try:
                stat = path.stat()
            except OSError:
                continue
            seen[relative.as_posix()] = (stat.st_mtime_ns, stat.st_size)
        return seen

    def run(self) -> None:
        before = self.snapshot()
        while not self.stopped.is_set():
            self.stopped.wait(WATCH_INTERVAL if len(before) < WATCH_SLOW_FILES else WATCH_INTERVAL * 5)
            with self.lock:
                if not self.subscribers:
                    continue
            after = self.snapshot()
            changed = sorted(name for name in set(before) | set(after) if before.get(name) != after.get(name))
            before = after
            if changed:
                self.publish({"type": "change", "paths": changed[:80], "more": max(0, len(changed) - 80)})

    def publish(self, event: Dict[str, object]) -> None:
        with self.lock:
            for subscriber in self.subscribers:
                subscriber.put(event)

    def subscribe(self) -> "queue.Queue[Dict[str, object]]":
        channel: "queue.Queue[Dict[str, object]]" = queue.Queue()
        with self.lock:
            self.subscribers.append(channel)
            if self.thread is None:
                self.thread = threading.Thread(target=self.run, name="pfui-watch", daemon=True)
                self.thread.start()
        return channel

    def unsubscribe(self, channel: "queue.Queue[Dict[str, object]]") -> None:
        with self.lock:
            if channel in self.subscribers:
                self.subscribers.remove(channel)


class Session:
    """What one running server shares between requests."""

    def __init__(self, root: Path, writable: bool = True, verbose: bool = False) -> None:
        self.root = root.resolve()
        self.writable = writable
        self.verbose = verbose
        self.token = secrets.token_urlsafe(24)
        self.watcher = Watcher(self.root)
        self.port = 0

    def hosts(self) -> Set[str]:
        return {"127.0.0.1:%d" % self.port, "localhost:%d" % self.port, "[::1]:%d" % self.port}


# --------------------------------------------------------------------------
# Requests
# --------------------------------------------------------------------------


class ReviewHandler(http.server.SimpleHTTPRequestHandler):
    session: Session

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002 - signature from base class
        if self.session.verbose:
            super().log_message(format, *args)

    def translate_path(self, path: str) -> str:
        translated = Path(super().translate_path(path)).resolve()
        root = self.session.root
        if translated != root and root not in translated.parents:
            return str(root / "__outside_root__")
        return str(translated)

    # -- answers ---------------------------------------------------------

    def _send(self, status: int, body: bytes, content_type: str, head: bool = False) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.end_headers()
        if not head:
            self.wfile.write(body)

    def _json(self, status: int, value: object, head: bool = False) -> None:
        self._send(status, json.dumps(value, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8", head)

    def _refuse(self, status: int, message: str) -> None:
        self._json(status, {"ok": False, "errors": [message]})

    def _local(self) -> bool:
        """The request names this server by a loopback name: another site's hostname pointed here is refused."""
        return (self.headers.get("Host") or "").strip().lower() in self.session.hosts()

    def _project(self, name: object) -> Optional[Path]:
        if not isinstance(name, str):
            return None
        for folder in records.find_projects(self.session.root):
            relative = folder.resolve().relative_to(self.session.root).as_posix() or "."
            if relative == name:
                return folder
        return None

    # -- GET -------------------------------------------------------------

    def _internal(self, head: bool) -> bool:
        parts = urlsplit(self.path)
        route = unquote(parts.path)
        if not self._local():
            self._send(403, b"This preview answers only on 127.0.0.1 and localhost.\n", "text/plain; charset=utf-8", head)
            return True
        if route == "/" and not (self.session.root / "index.html").is_file():
            self.send_response(302)
            self.send_header("Location", "/__pfui/")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return True
        if not route.startswith("/__pfui"):
            return False
        if route == "/__pfui/manifest.json":
            manifest = build_manifest(self.session.root)
            manifest["session"] = {"token": self.session.token, "writable": self.session.writable}
            self._json(200, manifest, head)
        elif route == "/__pfui/api/project":
            project = self._project((parse_qs(parts.query).get("path") or [None])[0])
            if project is None:
                self._json(404, {"ok": False, "errors": ["no such project"]}, head)
            else:
                self._json(200, project_detail(project, self.session.root), head)
        elif route == "/__pfui/events" and not head:
            self._events()
        elif workbench_file(route) is not None:
            path, content_type = workbench_file(route)
            self._send(200, path.read_bytes(), content_type, head)
        else:
            self.send_error(404, "Unknown review resource")
        return True

    def _events(self) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.end_headers()
        channel = self.session.watcher.subscribe()
        try:
            self.wfile.write(b"retry: 1500\n\n")
            self.wfile.flush()
            while True:
                try:
                    event = channel.get(timeout=15)
                except queue.Empty:
                    self.wfile.write(b": still here\n\n")
                else:
                    self.wfile.write(b"data: " + json.dumps(event, ensure_ascii=True).encode("ascii") + b"\n\n")
                self.wfile.flush()
        except OSError:
            pass  # the page closed
        finally:
            self.session.watcher.unsubscribe(channel)

    def do_GET(self) -> None:  # noqa: N802 - http.server naming
        if not self._internal(False):
            super().do_GET()

    def do_HEAD(self) -> None:  # noqa: N802
        if not self._internal(True):
            super().do_HEAD()

    # -- POST ------------------------------------------------------------

    def do_POST(self) -> None:  # noqa: N802
        route = unquote(urlsplit(self.path).path)
        session = self.session
        origin = self.headers.get("Origin")
        if not self._local() or (origin is not None and origin.lower() not in {"http://%s" % host for host in session.hosts()}):
            self._refuse(403, "this request did not come from the review workbench")
            return
        if not session.writable:
            self._refuse(403, "this preview is read-only")
            return
        if not secrets.compare_digest(self.headers.get("X-PFUI-Token") or "", session.token):
            self._refuse(403, "the session has ended; reload the page")
            return
        try:
            length = int(self.headers.get("Content-Length") or "0")
        except ValueError:
            length = -1
        if not 0 < length <= MAX_BODY or "application/json" not in (self.headers.get("Content-Type") or ""):
            self._refuse(400, "send a JSON body of at most %d bytes" % MAX_BODY)
            return
        try:
            body = json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeError, json.JSONDecodeError):
            body = None
        if not isinstance(body, dict):
            self._refuse(400, "the body is not a JSON object")
            return
        project = self._project(body.get("project"))
        if project is None:
            self._refuse(404, "no such project")
            return
        try:
            if route == "/__pfui/api/comment":
                result: object = self._comment(project, body)
            elif route == "/__pfui/api/item":
                result = review_ops.set_item(project, str(body.get("id")), str(body.get("action")), body.get("text") if isinstance(body.get("text"), str) else None)
            elif route == "/__pfui/api/decision":
                result = self._decision(project, body)
            elif route == "/__pfui/api/stop":
                result = self._stop(project, body)
            else:
                self._refuse(404, "unknown action")
                return
        except Refusal as refusal:
            self._json(409, {"ok": False, "errors": refusal.reasons})
            return
        except records.RecordError as exc:
            self._json(409, {"ok": False, "errors": [str(exc)]})
            return
        self._json(200, {"ok": True, "result": result})
        session.watcher.publish({"type": "records", "project": body.get("project")})

    def _comment(self, project: Path, body: Dict[str, object]) -> Dict[str, object]:
        def text(key: str) -> Optional[str]:
            value = body.get(key)
            return value if isinstance(value, str) and value else None

        width = body.get("width")
        return review_ops.add_comment(
            project,
            text("text"),
            page=text("page"),
            state=text("state"),
            variant=text("variant"),
            data=text("data"),
            theme=text("theme"),
            width=int(width) if isinstance(width, (int, float)) and not isinstance(width, bool) else None,
            anchor=body.get("anchor"),
            source="reviewer",
            via="workbench",
        )

    def _stop(self, project: Path, body: Dict[str, object]) -> Dict[str, object]:
        stop = body.get("stop")
        chosen = body.get("chosen") if isinstance(body.get("chosen"), str) and body.get("chosen") else None
        words = str(body.get("words") or "").strip()
        if stop == "brief":
            evidence = "Confirmed in the review workbench on %s" % workbench_stamp()
            chosen = None
        elif stop == "direction":
            if chosen is None:
                raise Refusal(["choose one of the directions shown"])
            evidence = "Chose %s in the review workbench on %s" % (chosen, workbench_stamp())
        else:
            raise Refusal(["unknown stop"], 2)
        if words:
            evidence += ": %s" % words
        return review_ops.record_stop(project, str(stop), evidence, chosen, via="workbench")  # type: ignore[arg-type]

    def _decision(self, project: Path, body: Dict[str, object]) -> Dict[str, object]:
        decision = body.get("decision")
        assets = [str(value) for value in body.get("assets", []) if isinstance(value, str)] if isinstance(body.get("assets"), list) else []
        words = str(body.get("words") or "").strip()
        if decision == "changes-requested":
            return review_ops.request_changes(project, assets or None, words, via="workbench")
        if decision != "approved":
            raise Refusal(["unknown decision"], 2)
        if not assets:
            raise Refusal(["choose at least one file to approve"])
        log = records.load_log(project)
        approved: List[Dict[str, object]] = []
        refused: Dict[str, List[str]] = {}
        for asset in assets:
            round_ = records.last_round(log, asset)
            evidence = "Approved in the review workbench%s on %s" % (", round %s" % round_["n"] if round_ else "", workbench_stamp())
            if words:
                evidence += ": %s" % words
            try:
                approved.append(review_ops.approve(project, asset, evidence, via="workbench"))
            except Refusal as refusal:
                refused[asset] = refusal.reasons
        if refused and not approved:
            raise Refusal(["%s: %s" % (asset, reason) for asset, reasons in refused.items() for reason in reasons])
        return {"approved": approved, "refused": refused}


class LocalServer(http.server.ThreadingHTTPServer):
    """The standard server, minus the look-up of this machine's own name.

    HTTPServer asks the resolver for the host's full name when it binds, only to fill in a field
    nothing here reads. On macOS that question can take half a minute to go unanswered.
    """

    def server_bind(self) -> None:
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[0], self.server_address[1]


def serve_folder(root: Path, port: int = 0, *, writable: bool = True, verbose: bool = False, fallback: bool = True) -> Optional[Tuple[http.server.ThreadingHTTPServer, Session]]:
    """Bind the preview server on 127.0.0.1; None when no port can be bound."""
    session = Session(root, writable=writable, verbose=verbose)
    handler = type("BoundReviewHandler", (ReviewHandler,), {"session": session})

    def build(*args: object, **kwargs: object) -> ReviewHandler:
        return handler(*args, directory=str(session.root), **kwargs)  # type: ignore[arg-type]

    for candidate in ((port, 0) if fallback and port else (port,)):
        try:
            server = LocalServer(("127.0.0.1", candidate), build)  # type: ignore[arg-type]
        except OSError:
            continue
        server.daemon_threads = True
        session.port = server.server_address[1]
        return server, session
    return None
