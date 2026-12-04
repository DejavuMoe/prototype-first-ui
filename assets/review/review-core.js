/*
 * Review workbench, part 1 of 3: language, data, routing and the controls every view shares.
 *
 * Plain scripts in one namespace (window.PFUI). No build step and nothing loaded
 * from the network, so the page works wherever `pfui.py serve` runs.
 */
(function core(win, doc) {
  "use strict";

  const PF = (win.PFUI = {});
  const STRINGS = win.PFUI_STRINGS || { en: {}, zh: {} };
  const SVG = "http://www.w3.org/2000/svg";
  const launch = new URLSearchParams(win.location.search);

  // ---- preferences -----------------------------------------------------

  function stored(key, fallback) {
    try { return win.localStorage.getItem("pfui." + key) || fallback; } catch (error) { return fallback; }
  }

  function store(key, value) {
    try { win.localStorage.setItem("pfui." + key, value); } catch (error) { /* storage is off; the choice lasts for this page */ }
  }

  const prefs = {
    lang: launch.get("lang") || stored("lang", /^zh\b/i.test(win.navigator.language || "") ? "zh" : "en"),
    theme: launch.get("theme") || stored("theme", "system")
  };
  if (!STRINGS[prefs.lang]) prefs.lang = "en";
  if (["system", "light", "dark"].indexOf(prefs.theme) === -1) prefs.theme = "system";
  const darkScheme = win.matchMedia ? win.matchMedia("(prefers-color-scheme: dark)") : null;

  function applyAppearance() {
    const scheme = prefs.theme === "system" ? (darkScheme && darkScheme.matches ? "dark" : "light") : prefs.theme;
    doc.documentElement.setAttribute("data-scheme", scheme);
    doc.documentElement.lang = prefs.lang === "zh" ? "zh-CN" : "en";
  }

  function setLang(lang) {
    if (!STRINGS[lang] || lang === prefs.lang) return;
    prefs.lang = lang;
    store("lang", lang);
    applyAppearance();
    render(true);
  }

  function setTheme(theme) {
    if (theme === prefs.theme) return;
    prefs.theme = theme;
    store("theme", theme);
    applyAppearance();
    render(false);
  }

  // ---- language ----------------------------------------------------------

  function t(key, vars) {
    let text = (STRINGS[prefs.lang] || {})[key];
    if (text === undefined) text = STRINGS.en[key];
    if (text === undefined) return key;
    return text.replace(/\{(\w+)\}/g, function fill(_, name) { return vars && vars[name] !== undefined && vars[name] !== null ? String(vars[name]) : ""; });
  }

  // English tells one from many; a language without that form has only `.other`.
  function tn(key, count, vars) {
    const table = STRINGS[prefs.lang] || {};
    const form = count === 1 && table[key + ".one"] !== undefined ? ".one" : ".other";
    return t(key + form, Object.assign({ n: count }, vars || {}));
  }

  function has(key) {
    return (STRINGS[prefs.lang] || {})[key] !== undefined || STRINGS.en[key] !== undefined;
  }

  function humanize(id) {
    const words = String(id || "").replace(/[-_]+/g, " ").trim();
    return words ? words.charAt(0).toUpperCase() + words.slice(1) : "";
  }

  function named(prefix, id) {
    return has(prefix + "." + id) ? t(prefix + "." + id) : humanize(id);
  }

  function locale() { return prefs.lang === "zh" ? "zh-CN" : "en"; }

  function ago(iso) {
    const then = Date.parse(iso || "");
    if (!then) return "";
    const seconds = Math.round((Date.now() - then) / 1000);
    if (seconds < 45) return t("time.now");
    const steps = [[60, "minute"], [3600, "hour"], [86400, "day"]];
    if (seconds < 7 * 86400 && win.Intl && win.Intl.RelativeTimeFormat) {
      const format = new win.Intl.RelativeTimeFormat(locale(), { numeric: "auto" });
      for (let index = steps.length - 1; index >= 0; index -= 1) {
        if (seconds >= steps[index][0]) return format.format(-Math.round(seconds / steps[index][0]), steps[index][1]);
      }
      return format.format(-1, "minute");
    }
    return new Date(then).toLocaleDateString(locale(), { year: "numeric", month: "short", day: "numeric" });
  }

  function clock(iso) {
    const then = Date.parse(iso || "");
    if (!then) return "";
    return new Date(then).toLocaleString(locale(), { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
  }

  // ---- DOM ---------------------------------------------------------------

  function append(node, children) {
    (Array.isArray(children) ? children : [children]).forEach(function add(child) {
      if (child === null || child === undefined || child === false) return;
      if (Array.isArray(child)) append(node, child);
      else node.appendChild(typeof child === "object" ? child : doc.createTextNode(String(child)));
    });
    return node;
  }

  function h(tag, props, children) {
    const node = doc.createElement(tag);
    Object.keys(props || {}).forEach(function set(key) {
      const value = props[key];
      if (value === null || value === undefined || value === false) return;
      if (key === "class") node.className = value;
      else if (key === "text") node.textContent = value;
      else if (key === "data") Object.keys(value).forEach(function (name) { if (value[name] !== null && value[name] !== undefined) node.dataset[name] = value[name]; });
      else if (key.slice(0, 2) === "on") node.addEventListener(key.slice(2), value);
      else node.setAttribute(key, value === true ? "" : String(value));
    });
    return append(node, children === undefined ? [] : children);
  }

  const ICONS = {
    chevronDown: ["M4 6l4 4 4-4"],
    chevronLeft: ["M10 4L6 8l4 4"],
    chevronRight: ["M6 4l4 4-4 4"],
    check: ["M3.5 8.5l3 3 6-7"],
    close: ["M4 4l8 8M12 4l-8 8"],
    note: ["M3 3h10v6.5L9.5 13H3z", "M13 9.5H9.5V13"],
    grid: ["M2.5 2.5H7V7H2.5zM9 2.5h4.5V7H9zM2.5 9H7v4.5H2.5zM9 9h4.5v4.5H9z"],
    changes: ["M2.5 5.5h7v8h-7z", "M6.5 5.5v-3h7v8h-4"],
    replay: ["M13 8a5 5 0 1 1-1.5-3.5", "M13 2.5v3h-3"],
    sun: ["M8 1.5V3M8 13v1.5M1.5 8H3M13 8h1.5M3.4 3.4l1.1 1.1M11.5 11.5l1.1 1.1M3.4 12.6l1.1-1.1M11.5 4.5l1.1-1.1", { c: [8, 8, 2.5] }],
    moon: ["M13 9.5A5.5 5.5 0 0 1 6.5 3a5.5 5.5 0 1 0 6.5 6.5z"],
    system: ["M2.5 3.5h11v7h-11z", "M6 13.5h4M8 10.5v3"],
    external: ["M9 3h4v4", "M13 3L7.5 8.5", "M11 9.5V13H3V5h3.5"],
    more: [{ c: [3.5, 8, 1.1], fill: true }, { c: [8, 8, 1.1], fill: true }, { c: [12.5, 8, 1.1], fill: true }],
    flow: ["M2.5 4h3.5v3.5H2.5zM10 8.5h3.5V12H10z", "M6 5.75h2v4.5h2"],
    target: ["M8 1.5v3M8 11.5v3M1.5 8h3M11.5 8h3", { c: [8, 8, 3] }],
    trash: ["M3 4.5h10M6.5 4.5v-2h3v2M4.5 4.5l.5 9h6l.5-9"],
    edit: ["M3 13l.6-2.6 7-7 2 2-7 7z"],
    reply: ["M6 4L3 7l3 3", "M3 7h6a4 4 0 0 1 4 4v1"],
    panel: ["M2.5 3h11v10h-11z", "M10 3v10"]
  };

  function icon(name, className) {
    const svg = doc.createElementNS(SVG, "svg");
    svg.setAttribute("viewBox", "0 0 16 16");
    svg.setAttribute("aria-hidden", "true");
    svg.setAttribute("class", "icon" + (className ? " " + className : ""));
    (ICONS[name] || []).forEach(function draw(part) {
      const shape = doc.createElementNS(SVG, typeof part === "string" ? "path" : "circle");
      if (typeof part === "string") {
        shape.setAttribute("d", part);
      } else {
        shape.setAttribute("cx", part.c[0]);
        shape.setAttribute("cy", part.c[1]);
        shape.setAttribute("r", part.c[2]);
        if (part.fill) shape.setAttribute("class", "icon__solid");
      }
      svg.appendChild(shape);
    });
    return svg;
  }

  // ---- data --------------------------------------------------------------

  function serverApi() {
    let session = { token: "", writable: false };

    function read(url) {
      return win.fetch(url, { cache: "no-store" }).then(function (response) {
        if (!response.ok) throw new Error("HTTP " + response.status);
        return response.json();
      });
    }

    return {
      offline: false,
      writable: function () { return !!session.writable; },
      manifest: function () {
        return read("/__pfui/manifest.json").then(function (found) {
          session = found.session || session;
          return found;
        });
      },
      project: function (path) { return read("/__pfui/api/project?path=" + encodeURIComponent(path)); },
      post: function (route, body) {
        const request = { method: "POST", headers: { "Content-Type": "application/json", "X-PFUI-Token": session.token }, body: JSON.stringify(body) };
        return win.fetch("/__pfui/api/" + route, request).then(
          function (response) {
            return response.json().then(function (answer) { return answer; }, function () { return { ok: false, errors: ["HTTP " + response.status] }; });
          },
          function () { return { ok: false, errors: [t("error.unreachable")] }; }
        );
      },
      url: function (path) { return "/" + String(path).split("/").map(encodeURIComponent).join("/"); },
      listen: function (handler, status) {
        if (!win.EventSource || launch.get("static") === "1") return;
        const source = new win.EventSource("/__pfui/events");
        source.onopen = function () { status(true); };
        source.onerror = function () { status(false); };
        source.onmessage = function (message) {
          try { handler(JSON.parse(message.data)); } catch (error) { /* a malformed event carries nothing to act on */ }
        };
      }
    };
  }

  // An exported review carries its data in the page, and nothing can be written back.
  function bundleApi(bundle) {
    return {
      offline: true,
      writable: function () { return false; },
      manifest: function () { return Promise.resolve(bundle.manifest); },
      project: function (path) {
        return bundle.projects && bundle.projects[path] ? Promise.resolve(bundle.projects[path]) : Promise.reject(new Error("missing"));
      },
      post: function () { return Promise.resolve({ ok: false, errors: [t("error.readOnly")] }); },
      url: function (path) { return (bundle.base || "") + String(path).split("/").map(encodeURIComponent).join("/"); },
      listen: function () {}
    };
  }

  const api = win.PFUI_BUNDLE ? bundleApi(win.PFUI_BUNDLE) : serverApi();
  const data = { manifest: null, details: {}, live: null, failed: false };

  function loadManifest() {
    return api.manifest().then(function (found) {
      data.manifest = found;
      data.failed = false;
      return found;
    });
  }

  function loadProject(path) {
    return api.project(path).then(function (detail) {
      data.details[path] = detail;
      return detail;
    });
  }

  function projects() { return data.manifest ? data.manifest.projects : []; }
  function pages() { return data.manifest ? data.manifest.pages : []; }
  function projectAt(path) { return projects().find(function (project) { return project.path === path; }) || null; }
  function pageAt(path) { return pages().find(function (page) { return page.path === path; }) || null; }

  // ---- what a project is waiting for --------------------------------------

  function relativeTo(project, page) {
    return project && project.prefix && page.indexOf(project.prefix) === 0 ? page.slice(project.prefix.length) : page;
  }

  function screenFor(project, relative) {
    return project ? project.screens.find(function (screen) { return screen.page === relative; }) || null : null;
  }

  function assetFor(project, relative) {
    return project ? project.assets.find(function (asset) { return asset.path === relative; }) || null : null;
  }

  function screenTitle(project, relative) {
    const screen = screenFor(project, relative);
    if (relative === "system.html" && !screen) return t("screen.language");
    if (screen && screen.title) return screen.title;
    const page = pageAt((project ? project.prefix : "") + relative);
    return (page && page.title) || relative;
  }

  function stateLabel(screen, id) {
    if (!id) return t("state.default");
    const declared = screen ? screen.states.find(function (state) { return state.id === id; }) : null;
    return (declared && declared.title) || named("state", id);
  }

  function reviewHref(project, relative, query) {
    return href("review", (project ? project.prefix : "") + relative, query);
  }

  /* Whose move it is, as one sentence and the one action that follows from it. */
  function turnOf(project) {
    const assets = project.assets || [];
    const waiting = assets.filter(function (asset) { return asset.waitingOn === "user"; });
    const here = href("project", project.path);
    const you = function (text, action, to) { return { who: "you", text: text, action: action, href: to }; };
    const agent = function (text) { return { who: "agent", text: text, action: t("action.open"), href: here }; };
    if (project.rigor === "sketch") return { who: "none", text: t("turn.sketch"), action: t("action.open"), href: here };
    if (project.stop === "brief") {
      return project.briefState === "written" ? you(t("turn.brief"), t("action.readBrief"), here + "?at=brief") : agent(t("turn.briefWriting"));
    }
    if (project.stop === "directions") {
      const shown = project.screens.find(function (screen) { return screen.variants.length > 1; });
      return shown ? you(tn("turn.directions", shown.variants.length), t("action.seeDirections"), reviewHref(project, shown.page)) : agent(t("turn.directionsBuilding"));
    }
    if (waiting.length) {
      return you(tn("turn.review", waiting.length, { round: project.round || 1 }), t("action.review"), reviewHref(project, waiting[0].path));
    }
    if (assets.some(function (asset) { return asset.status === "needs-review" && asset.presented === "changed"; })) return agent(t("turn.resubmit"));
    if (assets.some(function (asset) { return asset.status === "changes-requested"; })) {
      const open = project.comments ? project.comments.open : 0;
      return agent(open ? tn("turn.revisingOpen", open) : t("turn.revising"));
    }
    if (assets.length && assets.every(function (asset) { return asset.status === "approved"; })) {
      if (assets.some(function (asset) { return asset.approval && asset.approval !== "current"; })) return agent(t("turn.changedAfterApproval"));
      return { who: "none", text: t("turn.allApproved"), action: t("action.open"), href: here };
    }
    return agent(t("turn.drafting"));
  }

  /* How one reviewed file stands, in the reviewer's words. */
  function assetStanding(asset) {
    if (!asset) return null;
    if (asset.status === "approved") return asset.approval && asset.approval !== "current" ? { kind: "bad", text: t("status.approvedChanged") } : { kind: "ok", text: t("status.approved") };
    if (asset.status === "needs-review") return asset.presented === "changed" ? { kind: "agent", text: t("status.changedSinceShown") } : { kind: "you", text: t("status.needsReview") };
    if (asset.status === "changes-requested") return { kind: "agent", text: t("status.changesRequested") };
    return { kind: "agent", text: t("status.draft") };
  }

  const STOPS = ["brief", "directions", "language", "screens"];

  function stopStates(project) {
    if (!project.stop) return null;
    const at = project.stop === "approved" ? STOPS.length : STOPS.indexOf(project.stop);
    const turn = turnOf(project);
    return STOPS.map(function (name, index) {
      return { name: name, state: index < at ? "done" : index === at ? (turn.who === "you" ? "you" : "agent") : "later" };
    });
  }

  // ---- routes ------------------------------------------------------------

  function encodePath(path) {
    return String(path).split("/").map(encodeURIComponent).join("/");
  }

  function href(name, path, query) {
    let base = "#/";
    if (name === "project") base = "#/p/" + encodePath(path);
    else if (name === "review") base = "#/r/" + encodePath(path);
    const params = new URLSearchParams();
    Object.keys(query || {}).forEach(function (key) {
      const value = query[key];
      if (value !== null && value !== undefined && value !== "" && value !== false) params.set(key, value === true ? "1" : String(value));
    });
    const text = params.toString();
    return base + (text ? "?" + text : "");
  }

  function parseRoute() {
    const hash = win.location.hash.replace(/^#/, "");
    const cut = hash.indexOf("?");
    const query = new URLSearchParams(cut === -1 ? "" : hash.slice(cut + 1));
    const parts = (cut === -1 ? hash : hash.slice(0, cut)).split("/").filter(Boolean).map(function (part) {
      try { return decodeURIComponent(part); } catch (error) { return part; }
    });
    if (parts[0] === "p") return { name: "project", path: parts.slice(1).join("/") || ".", query: query };
    if (parts[0] === "r") return { name: "review", path: parts.slice(1).join("/"), query: query };
    return { name: "home", path: "", query: query };
  }

  function go(target, replace) {
    if (replace) {
      win.history.replaceState(null, "", target);
      render(false);
    } else {
      win.location.hash = target.replace(/^#/, "");
    }
  }

  const views = {};
  let mounted = null;

  function render(rebuild) {
    const root = doc.getElementById("app");
    if (!root || !data.manifest) return;
    const route = parseRoute();
    const view = views[route.name];
    if (!view) return;
    if (mounted && (mounted.name !== route.name || rebuild)) {
      closePopover(false);
      if (mounted.view.unmount) mounted.view.unmount();
      mounted = null;
    }
    if (!mounted) {
      root.replaceChildren();
      root.setAttribute("data-view", route.name);
      mounted = { name: route.name, view: view };
      view.mount(root, route);
    } else {
      view.update(route);
    }
  }

  // ---- files changing under the page ------------------------------------

  let pendingPaths = [];
  let pendingRecords = false;
  let refreshTimer = null;

  /* The project whose rounds and comments the current view shows, if any. */
  function wantedProject() {
    const route = parseRoute();
    if (route.name === "project") return route.path;
    const page = route.name === "review" ? pageAt(route.path) : null;
    return page && page.project !== null && page.project !== undefined ? page.project : null;
  }

  function refresh(info) {
    return loadManifest()
      .then(function () {
        const wanted = wantedProject();
        return wanted !== null && projectAt(wanted) ? loadProject(wanted) : null;
      })
      .then(function () {
        if (mounted && mounted.view.refresh) mounted.view.refresh(info || { paths: [], records: true });
        else render(false);
      })
      .catch(function () { data.failed = true; });
  }

  function onServerEvent(event) {
    if (event.type === "change") pendingPaths = pendingPaths.concat(event.paths || []);
    else if (event.type === "records") pendingRecords = true;
    else return;
    win.clearTimeout(refreshTimer);
    refreshTimer = win.setTimeout(function () {
      const info = { paths: pendingPaths, records: pendingRecords };
      pendingPaths = [];
      pendingRecords = false;
      refresh(info);
    }, 140);
  }

  // ---- popovers ----------------------------------------------------------

  let popover = null;

  function closePopover(restoreFocus) {
    if (!popover) return;
    const closing = popover;
    popover = null;
    closing.node.remove();
    closing.anchor.setAttribute("aria-expanded", "false");
    closing.anchor.removeAttribute("aria-activedescendant");
    if (restoreFocus) closing.anchor.focus();
    if (closing.onClose) closing.onClose();
  }

  function placePopover() {
    if (!popover) return;
    const box = popover.anchor.getBoundingClientRect();
    const node = popover.node;
    node.style.minWidth = Math.round(box.width) + "px";
    node.style.maxHeight = "";
    const width = node.offsetWidth;
    let height = node.offsetHeight;
    let left = popover.align === "end" ? box.right - width : box.left;
    left = Math.max(8, Math.min(left, win.innerWidth - width - 8));
    let top = box.bottom + 4;
    const below = win.innerHeight - top - 8;
    const above = box.top - 12;
    if (height > below && above > below) {
      height = Math.min(height, above);
      top = box.top - 4 - height;
    } else {
      height = Math.min(height, below);
    }
    node.style.left = Math.round(left) + "px";
    node.style.top = Math.round(top) + "px";
    node.style.maxHeight = Math.max(96, Math.round(height)) + "px";
  }

  /* One popover at a time, anchored to the control that opened it. */
  function openPopover(anchor, node, options) {
    closePopover(false);
    popover = { anchor: anchor, node: node, align: (options && options.align) || "start", onClose: options && options.onClose };
    node.classList.add("pop");
    doc.body.appendChild(node);
    anchor.setAttribute("aria-expanded", "true");
    placePopover();
    return popover;
  }

  doc.addEventListener("mousedown", function (event) {
    if (popover && !popover.node.contains(event.target) && !popover.anchor.contains(event.target)) closePopover(false);
  });
  win.addEventListener("blur", function () { closePopover(false); });
  win.addEventListener("resize", function () { closePopover(false); });

  let uid = 0;
  function nextId(prefix) { uid += 1; return prefix + "-" + uid; }

  // ---- controls ----------------------------------------------------------

  /*
   * A choice among a few named values. The button states the setting and its
   * value in one box, so a row of them shares one height and one centre line.
   */
  function menu(options) {
    const current = options.options.find(function (item) { return item.value === options.value; });
    const shown = current ? current.label : (options.placeholder || "");
    const button = h("button", {
      type: "button",
      class: "ctl ctl--menu" + (options.className ? " " + options.className : ""),
      id: options.id,
      title: options.title,
      disabled: options.disabled,
      "aria-haspopup": "listbox",
      "aria-expanded": "false",
      "aria-label": (options.label ? options.label + ": " : "") + shown
    }, [
      options.icon ? icon(options.icon) : null,
      options.label ? h("span", { class: "ctl__key", text: options.label }) : null,
      h("span", { class: "ctl__val", text: shown }),
      icon("chevronDown", "ctl__chev")
    ]);
    let active = -1;
    let list = null;
    let typed = "";
    let typedAt = 0;

    function isOpen() { return !!popover && popover.anchor === button; }

    function setActive(index) {
      const items = list ? list.querySelectorAll("[role=option]") : [];
      if (!items.length) return;
      active = (index + items.length) % items.length;
      items.forEach(function (item, position) { item.classList.toggle("is-active", position === active); });
      items[active].scrollIntoView({ block: "nearest" });
      button.setAttribute("aria-activedescendant", items[active].id);
    }

    function choose(index) {
      const item = options.options[index];
      closePopover(true);
      if (item && !item.disabled && item.value !== options.value) options.onChange(item.value);
    }

    function open() {
      list = h("div", { role: "listbox", "aria-label": options.label || options.title || "" }, options.options.map(function (item, index) {
        return h("div", {
          class: "pop__opt",
          role: "option",
          id: nextId("opt"),
          "aria-selected": String(item.value === options.value),
          "aria-disabled": item.disabled ? "true" : null,
          onmousedown: function (event) { event.preventDefault(); },
          onmousemove: function () { if (active !== index) setActive(index); },
          onclick: function () { choose(index); }
        }, [
          h("span", { class: "pop__check" }, item.value === options.value ? icon("check") : null),
          h("span", { class: "pop__label", text: item.label }),
          item.note ? h("span", { class: "pop__note", text: item.note }) : null
        ]);
      }));
      openPopover(button, list, { align: options.align, onClose: function () { list = null; active = -1; } });
      setActive(Math.max(0, options.options.findIndex(function (item) { return item.value === options.value; })));
    }

    button.addEventListener("click", function () { if (isOpen()) closePopover(false); else open(); });
    button.addEventListener("keydown", function (event) {
      if (!isOpen()) {
        if (event.key === "ArrowDown" || event.key === "ArrowUp") { event.preventDefault(); open(); }
        return;
      }
      if (event.key === "Escape") { event.preventDefault(); event.stopPropagation(); closePopover(true); }
      else if (event.key === "ArrowDown") { event.preventDefault(); setActive(active + 1); }
      else if (event.key === "ArrowUp") { event.preventDefault(); setActive(active - 1); }
      else if (event.key === "Home") { event.preventDefault(); setActive(0); }
      else if (event.key === "End") { event.preventDefault(); setActive(options.options.length - 1); }
      else if (event.key === "Enter" || event.key === " ") { event.preventDefault(); choose(active); }
      else if (event.key === "Tab") closePopover(false);
      else if (event.key.length === 1 && !event.ctrlKey && !event.metaKey && !event.altKey) {
        const now = Date.now();
        typed = (now - typedAt > 600 ? "" : typed) + event.key.toLowerCase();
        typedAt = now;
        const found = options.options.findIndex(function (item) { return item.label.toLowerCase().indexOf(typed) === 0; });
        if (found !== -1) setActive(found);
        event.stopPropagation();
      }
    });
    return button;
  }

  /* Two to four values that are all worth seeing at once. */
  function segmented(options) {
    const group = options.id || options.label || "seg";
    return h("div", { class: "seg", role: "group", "aria-label": options.label, title: options.title, id: options.id }, options.options.map(function (item) {
      return h("button", {
        type: "button",
        class: "ctl seg__item",
        "data-focus": group + ":" + item.value,
        "aria-pressed": String(item.value === options.value),
        "aria-label": item.icon ? item.label : null,
        title: item.title || (item.icon ? item.label : null),
        disabled: options.disabled || item.disabled,
        onclick: function () { if (item.value !== options.value) options.onChange(item.value); }
      }, [item.icon ? icon(item.icon) : h("span", { text: item.label }), item.count !== undefined && item.count !== null ? h("span", { class: "ctl__count", text: String(item.count) }) : null]);
    }));
  }

  function button(options) {
    const attributes = {
      class: "ctl" + (options.kind ? " ctl--" + options.kind : "") + (options.iconOnly ? " ctl--icon" : "") + (options.className ? " " + options.className : ""),
      id: options.id,
      title: options.title,
      "aria-label": options.iconOnly ? options.label : null,
      "aria-pressed": options.pressed === undefined ? null : String(!!options.pressed)
    };
    const content = [
      options.icon ? icon(options.icon) : null,
      options.iconOnly ? null : h("span", { class: "ctl__text", text: options.label }),
      options.count !== undefined && options.count !== null && options.count !== 0 ? h("span", { class: "ctl__count" + (options.countKind ? " ctl__count--" + options.countKind : ""), text: String(options.count) }) : null
    ];
    if (options.href) return h("a", Object.assign(attributes, { href: options.href, target: options.target, rel: options.target ? "noopener" : null }), content);
    return h("button", Object.assign(attributes, { type: "button", disabled: options.disabled, onclick: options.onClick }), content);
  }

  function tag(kind, text, title) {
    return h("span", { class: "tag tag--" + kind, title: title, text: text });
  }

  function focusable(node) {
    return Array.prototype.slice.call(node.querySelectorAll("a[href], button:not([disabled]), textarea:not([disabled]), input:not([disabled]), [tabindex]:not([tabindex='-1'])"))
      .filter(function (item) { return item.offsetParent !== null; });
  }

  /* A modal question. Returns { close }; Escape and the backdrop cancel it. */
  function dialog(options) {
    const previous = doc.activeElement;
    const titleId = nextId("dialog-title");
    let closed = false;

    function close() {
      if (closed) return;
      closed = true;
      doc.removeEventListener("keydown", keys, true);
      backdrop.remove();
      if (previous && previous.focus && doc.contains(previous)) previous.focus();
      if (options.onClose) options.onClose();
    }

    function keys(event) {
      if (event.key === "Escape") {
        if (popover) return;
        event.preventDefault();
        event.stopPropagation();
        close();
      } else if (event.key === "Tab") {
        const items = focusable(panel);
        if (!items.length) return;
        const first = items[0];
        const last = items[items.length - 1];
        if (event.shiftKey && doc.activeElement === first) { event.preventDefault(); last.focus(); }
        else if (!event.shiftKey && doc.activeElement === last) { event.preventDefault(); first.focus(); }
      } else if (event.key === "Enter" && (event.ctrlKey || event.metaKey) && options.submit) {
        event.preventDefault();
        options.submit();
      }
    }

    const footer = h("div", { class: "dialog__foot" });
    const panel = h("div", { class: "dialog" + (options.wide ? " dialog--wide" : ""), role: "dialog", "aria-modal": "true", "aria-labelledby": titleId }, [
      h("div", { class: "dialog__head" }, [
        h("h2", { class: "dialog__title", id: titleId, text: options.title }),
        button({ icon: "close", iconOnly: true, kind: "quiet", label: t("action.close"), onClick: close })
      ]),
      h("div", { class: "dialog__body" }, options.body),
      footer
    ]);
    const backdrop = h("div", { class: "backdrop", onmousedown: function (event) { if (event.target === backdrop) close(); } }, panel);
    append(footer, typeof options.actions === "function" ? options.actions(close) : options.actions);
    doc.body.appendChild(backdrop);
    doc.addEventListener("keydown", keys, true);
    const first = panel.querySelector("[data-autofocus]") || focusable(panel.querySelector(".dialog__body"))[0] || focusable(footer).pop();
    if (first) first.focus();
    return { close: close, node: panel };
  }

  let toastTimer = null;

  function toast(message, kind) {
    let region = doc.getElementById("toasts");
    if (!region) {
      region = h("div", { id: "toasts", class: "toasts", role: "status", "aria-live": "polite" });
      doc.body.appendChild(region);
    }
    region.replaceChildren(h("div", { class: "toast" + (kind ? " toast--" + kind : ""), text: message }));
    win.clearTimeout(toastTimer);
    toastTimer = win.setTimeout(function () { region.replaceChildren(); }, kind === "bad" ? 6000 : 3200);
  }

  /* Why the server said no, shown as it gave it: the reasons name files and commands. */
  function refusal(answer) {
    const reasons = (answer && answer.errors) || [];
    dialog({
      title: t("error.refusedTitle"),
      body: [
        h("p", { class: "prose", text: t("error.refusedLead") }),
        h("ul", { class: "reasons" }, reasons.map(function (reason) { return h("li", { text: reason }); }))
      ],
      actions: function (close) { return button({ label: t("action.close"), onClick: close }); }
    });
  }

  function send(route, body) {
    return api.post(route, body).then(function (answer) {
      if (!answer || !answer.ok) {
        refusal(answer);
        return null;
      }
      return refresh({ paths: [], records: true }).then(function () { return answer.result || {}; });
    });
  }

  // ---- the bar every view starts with -------------------------------------

  const SHORTCUTS = [
    ["[  ]", "keys.step"], ["/", "keys.pick"], ["c", "keys.comment"], ["s", "keys.sheet"], ["t", "keys.theme"],
    ["d", "keys.data"], ["m", "keys.motion"], ["r", "keys.replay"], ["1 - 9", "keys.variant"], ["Esc", "keys.escape"], ["?", "keys.help"]
  ];

  function showShortcuts() {
    dialog({
      title: t("keys.title"),
      body: h("dl", { class: "keys" }, SHORTCUTS.map(function (row) {
        return [h("dt", {}, h("kbd", { text: row[0] })), h("dd", { text: t(row[1]) })];
      })),
      actions: function (close) { return button({ label: t("action.close"), onClick: close }); }
    });
  }

  function settingsButton() {
    const control = button({ icon: "more", iconOnly: true, kind: "quiet", label: t("settings.title"), title: t("settings.title") });
    control.setAttribute("aria-haspopup", "dialog");
    control.setAttribute("aria-expanded", "false");
    control.addEventListener("click", function () {
      if (popover && popover.anchor === control) { closePopover(false); return; }
      const panel = h("div", { class: "settings", role: "dialog", "aria-label": t("settings.title") }, [
        h("div", { class: "settings__row" }, [
          h("span", { class: "settings__key", text: t("settings.language") }),
          segmented({ label: t("settings.language"), value: prefs.lang, options: [{ value: "zh", label: "中文" }, { value: "en", label: "English" }], onChange: function (value) { closePopover(false); setLang(value); } })
        ]),
        h("div", { class: "settings__row" }, [
          h("span", { class: "settings__key", text: t("control.theme") }),
          themeControl(function () { closePopover(false); })
        ]),
        h("div", { class: "settings__row" }, [
          h("span", { class: "settings__key", text: t("keys.title") }),
          button({ label: t("settings.showKeys"), onClick: function () { closePopover(false); showShortcuts(); } })
        ]),
        h("p", { class: "settings__about", text: t("settings.about", { version: (data.manifest && data.manifest.skill) || "" }) })
      ]);
      panel.addEventListener("keydown", function (event) {
        if (event.key === "Escape") { event.preventDefault(); event.stopPropagation(); closePopover(true); }
      });
      openPopover(control, panel, { align: "end" });
      const first = focusable(panel)[0];
      if (first) first.focus();
    });
    return control;
  }

  function themeControl(after) {
    return segmented({
      label: t("control.theme"),
      title: t("control.themeTitle"),
      value: prefs.theme,
      options: [
        { value: "system", label: t("theme.system"), icon: "system" },
        { value: "light", label: t("theme.light"), icon: "sun" },
        { value: "dark", label: t("theme.dark"), icon: "moon" }
      ],
      onChange: function (value) { if (after) after(); setTheme(value); }
    });
  }

  function brand() {
    return h("a", { class: "brand", href: "#/", title: t("brand.home") }, [h("span", { class: "brand__mark", "aria-hidden": "true" }), h("span", { class: "brand__name", text: t("brand.name") })]);
  }

  function crumbs(items) {
    const parts = [brand()];
    items.forEach(function (item) {
      parts.push(h("span", { class: "crumbs__sep", "aria-hidden": "true", text: "/" }));
      parts.push(item.node || (item.href ? h("a", { class: "crumbs__link", href: item.href, text: item.label }) : h("span", { class: "crumbs__here", "aria-current": "page", text: item.label })));
    });
    return h("nav", { class: "crumbs", "aria-label": t("brand.path") }, parts);
  }

  function liveNote() {
    if (api.offline) return tag("agent", t("live.export"), t("live.exportTitle"));
    if (!api.writable()) return tag("agent", t("live.readOnly"), t("live.readOnlyTitle"));
    if (data.live === false) return tag("bad", t("live.lost"), t("live.lostTitle"));
    return null;
  }

  // ---- checking the page against its own rules ------------------------------

  /*
   * Every control in a bar has the one control height and sits on the bar's
   * centre line, and no bar wraps or clips. Returns what breaks that.
   */
  function selfCheck() {
    const problems = [];
    const expected = parseFloat(win.getComputedStyle(doc.documentElement).getPropertyValue("--control-h")) || 32;
    doc.querySelectorAll("[data-bar]").forEach(function (bar) {
      const name = bar.getAttribute("data-bar");
      const box = bar.getBoundingClientRect();
      if (!box.width || !box.height) return;
      const centre = box.top + box.height / 2;
      if (bar.scrollHeight - bar.clientHeight > 1) problems.push(name + ": content is taller than the bar");
      bar.querySelectorAll(".ctl, .tag, .readout, .crumbs__link, .crumbs__here, .brand").forEach(function (item) {
        const rect = item.getBoundingClientRect();
        if (!rect.width || !rect.height) return;
        const label = name + " " + (item.id || item.getAttribute("aria-label") || item.textContent.trim().slice(0, 24) || item.className);
        if (item.classList.contains("ctl") && Math.abs(rect.height - expected) > 0.5) problems.push(label + ": height " + rect.height.toFixed(1) + ", expected " + expected);
        if (Math.abs(rect.top + rect.height / 2 - centre) > 0.75) problems.push(label + ": centre is off by " + (rect.top + rect.height / 2 - centre).toFixed(1) + "px");
      });
    });
    doc.querySelectorAll(".ctl").forEach(function (item) {
      if (item.scrollWidth - item.clientWidth > 1 && !item.classList.contains("ctl--clip")) problems.push("control text is clipped: " + item.textContent.trim().slice(0, 24));
    });
    // A key shown as text looks like "note.add"; a file name looks the same, so only known namespaces count.
    const spaces = {};
    Object.keys(STRINGS.en).forEach(function (key) { spaces[key.split(".")[0]] = true; });
    const missing = Array.prototype.slice.call(doc.querySelectorAll("#app *")).filter(function (node) {
      const text = node.textContent.trim();
      return node.children.length === 0 && /^[a-z]+(\.[a-zA-Z0-9]+)+$/.test(text) && spaces[text.split(".")[0]] && !/\.(html?|json|md|css|js|png|svg)$/.test(text);
    }).map(function (node) { return node.textContent.trim(); });
    if (missing.length) problems.push("text without a translation: " + missing.slice(0, 8).join(", "));
    return { ok: problems.length === 0, problems: problems, view: mounted ? mounted.name : null, lang: prefs.lang, scheme: doc.documentElement.getAttribute("data-scheme") };
  }

  // ---- start -------------------------------------------------------------

  function legacyRoute() {
    // 5.x links were /__pfui/review.html?page=...&state=...&sheet=1
    if (win.location.hash || !launch.get("page")) return;
    const query = {};
    ["state", "variant", "data", "theme", "platform", "width", "motion"].forEach(function (key) { if (launch.get(key)) query[key] = launch.get(key); });
    if (launch.get("sheet") === "1") query.view = "sheet";
    win.history.replaceState(null, "", win.location.pathname + href("review", launch.get("page"), query));
  }

  function start() {
    applyAppearance();
    legacyRoute();
    if (darkScheme && darkScheme.addEventListener) darkScheme.addEventListener("change", function () { applyAppearance(); render(false); });
    win.addEventListener("hashchange", function () {
      const wanted = wantedProject();
      if (wanted !== null && projectAt(wanted) && !data.details[wanted]) loadProject(wanted).then(function () { render(false); }, function () { render(false); });
      render(false);
    });
    const root = doc.getElementById("app");
    refresh({ paths: [], records: true }).then(function () {
      if (data.failed || !data.manifest) {
        root.replaceChildren(h("p", { class: "fatal", text: t("error.unreachable") }));
        return;
      }
      render(false);
      api.listen(onServerEvent, function (alive) {
        if (data.live === alive) return;
        const before = data.live;
        data.live = alive;
        if (alive && before === false) refresh({ paths: [], records: true });
        else render(false);
      });
      if (launch.get("selfcheck") === "1") {
        win.setTimeout(function () {
          doc.body.appendChild(h("pre", { id: "selfcheck", hidden: true, text: JSON.stringify(selfCheck()) }));
        }, 600);
      }
    });
  }

  Object.assign(PF, {
    prefs: prefs, api: api, data: data, views: views, t: t, tn: tn, has: has, named: named, humanize: humanize, ago: ago, clock: clock,
    h: h, append: append, icon: icon, menu: menu, segmented: segmented, button: button, tag: tag, dialog: dialog, toast: toast, send: send,
    openPopover: openPopover, closePopover: closePopover, popoverOpen: function () { return !!popover; }, nextId: nextId,
    crumbs: crumbs, settingsButton: settingsButton, themeControl: themeControl, liveNote: liveNote, showShortcuts: showShortcuts,
    projects: projects, pages: pages, projectAt: projectAt, pageAt: pageAt, loadProject: loadProject, refresh: refresh,
    relativeTo: relativeTo, screenFor: screenFor, assetFor: assetFor, screenTitle: screenTitle, stateLabel: stateLabel,
    turnOf: turnOf, assetStanding: assetStanding, stopStates: stopStates, STOPS: STOPS,
    href: href, reviewHref: reviewHref, parseRoute: parseRoute, go: go, render: render, setTheme: setTheme, setLang: setLang,
    selfCheck: selfCheck, start: start
  });
  win.__pfuiSelfCheck = selfCheck;
})(window, document);
