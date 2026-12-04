/*
 * Interaction kit for prototypes: the behaviours a reviewer expects to work
 * when they press something, wired from attributes so a screen needs no script
 * of its own to feel real.
 *
 *   data-kit-open="dialog-id"        open that <dialog> as a modal
 *   data-kit-close                   close the <dialog> it sits in
 *   data-kit-toggle="element-id"     show or hide that element (aria-expanded follows)
 *   data-kit-goto="state-id"         move to another state of this page
 *   data-kit-toast="Text"            say that something happened
 *   data-kit-pending="900"           look busy for that many ms before the above runs
 *   data-kit-tabs                    on the element that holds a [role=tablist] and its panels
 *
 * A control may combine them: a button with data-kit-pending, data-kit-close
 * and data-kit-toast waits, closes its dialog and confirms. Nothing here talks
 * to a server; what the kit simulates is listed in the change note of a round.
 * Copy slots that are still unfilled (a name in double braces) are drawn as
 * marked placeholders instead of raw braces. Prototype-only: production code must not import it.
 */
(function installKit(doc, win) {
  "use strict";

  var SLOT = /\{\{([^{}\s]+)\}\}/g;
  var reduce = win.matchMedia ? win.matchMedia("(prefers-reduced-motion: reduce)") : null;

  function byId(id) { return id ? doc.getElementById(id) : null; }

  // ---- toasts ----------------------------------------------------------------

  function region() {
    var found = doc.querySelector(".toast-region");
    if (found) return found;
    found = doc.createElement("div");
    found.className = "toast-region";
    found.setAttribute("role", "status");
    found.setAttribute("aria-live", "polite");
    doc.body.appendChild(found);
    return found;
  }

  function toast(text, options) {
    var settings = options || {};
    var note = doc.createElement("div");
    note.className = "toast";
    if (settings.tone) note.setAttribute("data-tone", settings.tone);
    note.textContent = String(text);
    region().appendChild(note);
    win.setTimeout(function dismiss() { note.remove(); }, settings.duration || 4000);
    return note;
  }

  // ---- dialogs ---------------------------------------------------------------

  function openDialog(dialog, opener) {
    if (!dialog || typeof dialog.showModal !== "function" || dialog.open) return;
    dialog.showModal();
    dialog.addEventListener("close", function restore() { if (opener && opener.focus) opener.focus(); }, { once: true });
  }

  doc.addEventListener("click", function lightDismiss(event) {
    var dialog = event.target;
    if (!dialog || dialog.nodeName !== "DIALOG" || !dialog.open || dialog.getAttribute("data-kit-dismiss") === "none") return;
    var box = dialog.getBoundingClientRect();
    var inside = event.clientX >= box.left && event.clientX <= box.right && event.clientY >= box.top && event.clientY <= box.bottom;
    if (!inside) dialog.close();
  });

  // ---- one press, in order: wait, then close, move, toggle, open, confirm -------

  function run(control) {
    var target;
    if (control.hasAttribute("data-kit-close")) {
      target = control.closest("dialog");
      if (target && target.open) target.close();
    }
    if (control.hasAttribute("data-kit-goto") && win.pfuiParams) win.pfuiParams.apply({ state: control.getAttribute("data-kit-goto") }, { updateUrl: true });
    if (control.hasAttribute("data-kit-toggle")) {
      target = byId(control.getAttribute("data-kit-toggle"));
      if (target) {
        target.hidden = !target.hidden;
        control.setAttribute("aria-expanded", String(!target.hidden));
      }
    }
    if (control.hasAttribute("data-kit-open")) openDialog(byId(control.getAttribute("data-kit-open")), control);
    if (control.hasAttribute("data-kit-toast")) toast(control.getAttribute("data-kit-toast"), { tone: control.getAttribute("data-kit-tone") });
    control.dispatchEvent(new CustomEvent("kit:done", { bubbles: true }));
  }

  function press(control) {
    var wait = Number(control.getAttribute("data-kit-pending"));
    if (!wait || control.getAttribute("aria-busy") === "true") {
      if (!wait) run(control);
      return;
    }
    control.setAttribute("aria-busy", "true");
    win.setTimeout(function settle() {
      control.removeAttribute("aria-busy");
      run(control);
    }, wait);
  }

  var TRIGGERS = "[data-kit-open], [data-kit-close], [data-kit-toggle], [data-kit-goto], [data-kit-toast], [data-kit-pending]";

  doc.addEventListener("click", function onPress(event) {
    var control = event.target && event.target.closest ? event.target.closest(TRIGGERS) : null;
    if (!control || control.disabled || control.getAttribute("aria-disabled") === "true") return;
    if (control.nodeName === "A" || control.type === "submit") event.preventDefault();
    press(control);
  });

  // ---- tabs --------------------------------------------------------------------

  function selectTab(tab, focus) {
    var list = tab.closest("[role=tablist]");
    if (!list) return;
    Array.prototype.forEach.call(list.querySelectorAll("[role=tab]"), function each(item) {
      var chosen = item === tab;
      var panel = byId(item.getAttribute("aria-controls"));
      item.setAttribute("aria-selected", String(chosen));
      item.tabIndex = chosen ? 0 : -1;
      if (panel) panel.hidden = !chosen;
    });
    if (focus) tab.focus();
  }

  doc.addEventListener("click", function onTab(event) {
    var tab = event.target && event.target.closest ? event.target.closest("[data-kit-tabs] [role=tab]") : null;
    if (tab) selectTab(tab, false);
  });

  doc.addEventListener("keydown", function onTabKey(event) {
    var tab = event.target && event.target.closest ? event.target.closest("[data-kit-tabs] [role=tab]") : null;
    if (!tab) return;
    var tabs = Array.prototype.slice.call(tab.closest("[role=tablist]").querySelectorAll("[role=tab]"));
    var index = tabs.indexOf(tab);
    var next = { ArrowRight: index + 1, ArrowLeft: index - 1, Home: 0, End: tabs.length - 1 }[event.key];
    if (next === undefined) return;
    event.preventDefault();
    selectTab(tabs[(next + tabs.length) % tabs.length], true);
  });

  // ---- unfilled copy --------------------------------------------------------------

  function markSlots(scope) {
    var walker = doc.createTreeWalker(scope, win.NodeFilter.SHOW_TEXT, null);
    var found = [];
    var node = walker.nextNode();
    while (node) {
      var parent = node.parentNode;
      if (node.nodeValue.indexOf("{{") !== -1 && parent && !/^(SCRIPT|STYLE|TEXTAREA|TITLE)$/.test(parent.nodeName) && !(parent.classList && parent.classList.contains("slot"))) found.push(node);
      node = walker.nextNode();
    }
    found.forEach(function mark(text) {
      var parts = text.nodeValue.split(SLOT);
      if (parts.length < 2) return;
      var fragment = doc.createDocumentFragment();
      parts.forEach(function build(part, index) {
        if (index % 2 === 0) {
          if (part) fragment.appendChild(doc.createTextNode(part));
          return;
        }
        var mark = doc.createElement("span");
        mark.className = "slot";
        mark.setAttribute("data-slot", part);
        mark.title = "Copy not decided yet: " + part;
        mark.textContent = part;
        fragment.appendChild(mark);
      });
      text.parentNode.replaceChild(fragment, text);
    });
  }

  function start() {
    markSlots(doc.body);
    Array.prototype.forEach.call(doc.querySelectorAll("[data-kit-tabs] [role=tablist]"), function prepare(list) {
      var current = list.querySelector('[role=tab][aria-selected="true"]') || list.querySelector("[role=tab]");
      if (current) selectTab(current, false);
    });
    Array.prototype.forEach.call(doc.querySelectorAll("[data-kit-toggle]"), function prepare(control) {
      var target = byId(control.getAttribute("data-kit-toggle"));
      if (target) control.setAttribute("aria-expanded", String(!target.hidden));
    });
  }

  win.pfuiKit = { toast: toast, open: function open(id) { openDialog(byId(id), doc.activeElement); }, reducedMotion: function reducedMotion() { return !!(reduce && reduce.matches) || doc.documentElement.getAttribute("data-motion") === "reduce"; } };
  if (doc.readyState === "loading") doc.addEventListener("DOMContentLoaded", start);
  else start();
})(document, window);
