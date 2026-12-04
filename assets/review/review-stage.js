/*
 * Review workbench, part 3 of 3: one page of a prototype under review.
 *
 * The first bar says where you are and what you decide; the second says how
 * you are looking at it. The page itself runs untouched in a frame, and comments
 * are pinned to its elements from outside.
 */
(function stageModule(win, doc) {
  "use strict";

  const PF = win.PFUI;
  const h = PF.h;
  const t = PF.t;

  const HEIGHTS = { 360: 780, 390: 844, 768: 1024, 1024: 768, 1280: 800, 1440: 900, 1920: 1080 };
  const WIDTHS = ["fit", "360", "390", "768", "1024", "1280", "1440", "1920"];
  const SHEET_WIDTHS = [390, 1280];
  const MOTIONS = ["full", "slow", "reduce"];
  const PLATFORMS = ["", "web", "desktop", "ios", "android"];
  const MODES = ["", "sheet", "changes"];
  const RECORDS = /(^|\/)(review-log\.json|design-review\.json|pfui\.json|ui-contract\.json|content-inventory\.json|design-sources\.json|[^/]+\.md)$/;

  function clamp(value) { return Math.max(0, Math.min(1, value)); }

  /* A selector that finds this element again, as short as its ancestors allow. */
  function selectorFor(element) {
    const owner = element.ownerDocument;
    const parts = [];
    let node = element;
    while (node && node.nodeType === 1 && node !== owner.body && node !== owner.documentElement && parts.length < 14) {
      if (node.id && /^[A-Za-z][\w-]*$/.test(node.id) && owner.querySelectorAll("#" + node.id).length === 1) {
        parts.unshift("#" + node.id);
        return parts.join(" > ");
      }
      const view = node.getAttribute("data-state-view");
      if (view && /^[a-z0-9-]+$/.test(view) && owner.querySelectorAll('[data-state-view="' + view + '"]').length === 1) {
        parts.unshift('[data-state-view="' + view + '"]');
        return parts.join(" > ");
      }
      const tag = node.tagName.toLowerCase();
      const parent = node.parentElement;
      let position = 1;
      let alike = 0;
      Array.prototype.forEach.call(parent ? parent.children : [], function (child) {
        if (child.tagName !== node.tagName) return;
        alike += 1;
        if (child === node) position = alike;
      });
      parts.unshift(alike > 1 ? tag + ":nth-of-type(" + position + ")" : tag);
      node = parent;
    }
    return parts.length ? "body > " + parts.join(" > ") : "body";
  }

  function labelFor(element) {
    const named = element.getAttribute("aria-label") || element.getAttribute("alt") || element.getAttribute("placeholder") || element.getAttribute("title");
    const text = (named || element.textContent || "").replace(/\s+/g, " ").trim();
    return text ? text.slice(0, 80) : element.tagName.toLowerCase();
  }

  const view = {
    // ---- life cycle ------------------------------------------------------

    mount: function (root, route) {
      const iframe = h("iframe", { id: "view", title: t("stage.frameTitle") });
      const box = h("div", { class: "pick-box", hidden: true });
      const marks = h("div", { class: "marks" }, box);
      const frame = h("div", { class: "frame", id: "frame" }, [iframe, marks]);
      this.root = root;
      this.pending = null;
      this.shown = "";
      this.picking = false;
      this.draft = null;
      this.lazy = null;
      this.panelFilter = null;
      this.barSignature = "";
      this.modeSignature = "";
      this.scale = 1;
      this.size = { width: 0, height: 0 };
      this.scrolledTo = "";
      this.els = {
        where: h("header", { class: "bar", "data-bar": "where" }),
        how: h("div", { class: "bar bar--sub", "data-bar": "how", role: "toolbar", "aria-label": t("stage.viewing") }),
        caption: h("div", { class: "caption", "data-bar": "flow", hidden: true }),
        hint: h("div", { class: "hint", role: "status", hidden: true }),
        stage: h("div", { class: "stage", id: "single" }, frame),
        sheet: h("div", { class: "sheet", hidden: true }),
        changes: h("div", { class: "changes", hidden: true }),
        missing: h("div", { class: "blank", hidden: true }),
        panel: h("aside", { class: "panel", hidden: true, "aria-label": t("notes.title") }),
        frame: frame, iframe: iframe, marks: marks, box: box, readout: null, current: null
      };
      root.append(
        this.els.where, this.els.how, this.els.caption,
        h("div", { class: "work" }, [h("main", { class: "work__main", id: "main" }, [this.els.hint, this.els.stage, this.els.sheet, this.els.changes, this.els.missing]), this.els.panel])
      );
      iframe.addEventListener("load", this.onFrameLoad.bind(this));
      marks.addEventListener("mousemove", this.pickMove.bind(this));
      marks.addEventListener("mouseleave", function () { box.hidden = true; });
      marks.addEventListener("click", this.pickClick.bind(this));
      marks.addEventListener("wheel", this.pickWheel.bind(this), { passive: true });
      this.onKey = this.keys.bind(this);
      this.onResize = this.layout.bind(this);
      doc.addEventListener("keydown", this.onKey);
      win.addEventListener("resize", this.onResize);
      if (win.ResizeObserver) {
        this.observer = new win.ResizeObserver(this.onResize);
        this.observer.observe(this.els.stage);
      }
      this.timer = win.setInterval(this.placePins.bind(this), 500);
      this.buildPanel();
      this.update(route, false);
    },

    unmount: function () {
      doc.removeEventListener("keydown", this.onKey);
      win.removeEventListener("resize", this.onResize);
      if (this.observer) this.observer.disconnect();
      if (this.lazy) this.lazy.disconnect();
      win.clearInterval(this.timer);
    },

    update: function (route, fromRefresh) {
      const self = this;
      const els = this.els;
      this.route = route;
      this.page = PF.pageAt(route.path);
      if (!this.page) {
        this.barSignature = "";
        els.where.replaceChildren(PF.crumbs([{ label: route.path }]), h("span", { class: "bar__gap" }), PF.settingsButton());
        els.how.hidden = els.caption.hidden = els.stage.hidden = els.sheet.hidden = els.changes.hidden = els.panel.hidden = els.hint.hidden = true;
        els.missing.hidden = false;
        els.missing.replaceChildren(h("p", { class: "blank__title", text: t("stage.gone", { path: route.path }) }), PF.button({ label: t("action.home"), href: "#/" }));
        return;
      }
      els.how.hidden = false;
      els.missing.hidden = true;
      this.project = this.page.project !== null ? PF.projectAt(this.page.project) : null;
      this.relative = PF.relativeTo(this.project, this.page.path);
      this.screen = PF.screenFor(this.project, this.relative);
      this.asset = PF.assetFor(this.project, this.relative);
      this.detail = this.project ? PF.data.details[this.project.path] || null : null;
      if (this.project && !this.detail && !this.loading) {
        this.loading = true;
        PF.loadProject(this.project.path).then(function () { self.loading = false; self.update(self.route, true); }, function () { self.loading = false; });
      }
      this.readSettings();
      this.drawBars(fromRefresh);
      this.drawCaption();
      const mode = this.settings.view;
      els.stage.hidden = mode !== "";
      els.sheet.hidden = mode !== "sheet";
      els.changes.hidden = mode !== "changes";
      if (mode !== "" && this.picking) this.setPicking(false);
      if (mode === "sheet") this.drawSheet();
      else if (mode === "changes") this.drawChanges();
      else this.drawSingle();
      this.drawPanel();
    },

    refresh: function (info) {
      const page = this.page;
      const base = page ? (this.project ? this.project.prefix : page.path.split("/").slice(0, -1).join("/")) : "";
      const touched = (info.paths || []).some(function (path) { return path.indexOf(base) === 0 && !RECORDS.test(path); });
      this.update(PF.parseRoute(), true);
      if (!touched || !this.page) return;
      if (this.settings.view === "sheet") { this.modeSignature = ""; this.drawSheet(); }
      else if (this.settings.view === "") this.replay();
    },

    // ---- settings, kept in the address ------------------------------------

    states: function () {
      const page = this.page;
      const declared = this.screen ? this.screen.states.filter(function (state) { return !state.missing; }).map(function (state) { return state.id; }) : [];
      const found = declared.length ? declared : (page.states || []);
      return found.length ? found : [""];
    },

    // Grouped by the prefix before the first hyphen once the list is long; the
    // picker, the stepper and the counter all follow this order.
    stateGroups: function () {
      const states = this.states();
      if (states.length <= 8) return [{ name: "", states: states }];
      const counts = {};
      states.forEach(function (state) { const key = state.split("-")[0]; counts[key] = (counts[key] || 0) + 1; });
      const groups = [];
      const byName = {};
      const other = { name: t("picker.other"), states: [] };
      states.forEach(function (state) {
        const key = state.split("-")[0];
        if (counts[key] < 2) { other.states.push(state); return; }
        if (!byName[key]) { byName[key] = { name: PF.humanize(key), states: [] }; groups.push(byName[key]); }
        byName[key].states.push(state);
      });
      if (other.states.length) groups.push(other);
      return groups.length > 1 ? groups : [{ name: "", states: states }];
    },

    orderedStates: function () {
      return this.stateGroups().reduce(function (all, group) { return all.concat(group.states); }, []);
    },

    readSettings: function () {
      const query = this.route.query;
      const page = this.page;
      const pick = function (key, allowed, fallback) { const value = query.get(key) || fallback; return allowed.indexOf(value) === -1 ? fallback : value; };
      const settings = {
        state: query.get("state") || "",
        variant: query.get("variant") || "",
        data: query.get("data") || "",
        platform: pick("platform", PLATFORMS, ""),
        width: pick("width", WIDTHS, "fit"),
        motion: pick("motion", MOTIONS, "full"),
        view: pick("view", MODES, ""),
        flow: query.get("flow") || "",
        step: Number(query.get("step")) || 1,
        note: query.get("note") || "",
        panel: query.get("panel") === "1"
      };
      const states = this.orderedStates();
      if (states.indexOf(settings.state) === -1) settings.state = states[0] || "";
      if (page.variants.indexOf(settings.variant) === -1) settings.variant = page.variants[0] || "";
      if (page.fixtures.indexOf(settings.data) === -1) settings.data = page.fixtures[0] || "";
      this.flow = this.project ? this.project.flows.find(function (flow) { return flow.id === settings.flow; }) || null : null;
      if (!this.flow) settings.flow = "";
      this.settings = settings;
    },

    hrefFor: function (path, settings) {
      return PF.href("review", path, {
        state: settings.state, variant: settings.variant, data: settings.data, platform: settings.platform,
        width: settings.width === "fit" ? "" : settings.width, motion: settings.motion === "full" ? "" : settings.motion,
        view: settings.view, flow: settings.flow, step: settings.flow ? settings.step : "", note: settings.note, panel: settings.panel
      });
    },

    set: function (changes) {
      PF.go(this.hrefFor(this.route.path, Object.assign({}, this.settings, changes)), true);
    },

    goPage: function (path, changes, keep) {
      PF.go(this.hrefFor(path, Object.assign({}, this.settings, { state: "", note: "", view: "" }, changes || {})), !!keep);
    },

    look: function () {
      const settings = this.settings;
      return [PF.prefs.theme, settings.platform, settings.variant, settings.data, settings.motion].join("|");
    },

    pageUrl: function (page, state) {
      const settings = this.settings;
      const query = new URLSearchParams();
      if (state) query.set("state", state);
      if (settings.variant && page.variants.indexOf(settings.variant) !== -1) query.set("variant", settings.variant);
      if (settings.data && page.fixtures.indexOf(settings.data) !== -1) query.set("data", settings.data);
      if (settings.motion !== "full") query.set("motion", settings.motion);
      if (PF.prefs.theme !== "system") query.set("theme", PF.prefs.theme);
      if (settings.platform) query.set("platform", settings.platform);
      const text = query.toString();
      return PF.api.url(page.path) + (text ? "?" + text : "");
    },

    // ---- steps: the states of a page, or the steps of a flow ----------------

    steps: function () {
      const self = this;
      const project = this.project;
      if (this.flow) {
        return this.flow.steps.map(function (step, index) {
          const screen = project.screens.find(function (item) { return item.id === step.screen; });
          if (!screen || !screen.exists) return null;
          const first = screen.states.find(function (state) { return !state.missing; });
          const state = step.state || (first ? first.id : "");
          return { index: index, path: project.prefix + screen.page, state: state, note: step.note, group: "", label: (screen.title || screen.id) + (state ? t("list.comma") + PF.stateLabel(screen, state) : "") };
        }).filter(Boolean);
      }
      const out = [];
      this.stateGroups().forEach(function (group) {
        group.states.forEach(function (state) { out.push({ path: self.page.path, state: state, group: group.name, label: PF.stateLabel(self.screen, state) }); });
      });
      return out;
    },

    stepIndex: function (steps) {
      const settings = this.settings;
      if (this.flow) {
        const wanted = steps.findIndex(function (step) { return step.index === settings.step - 1; });
        return wanted === -1 ? 0 : wanted;
      }
      return Math.max(0, steps.findIndex(function (step) { return step.state === settings.state; }));
    },

    goStep: function (step) {
      if (!step) return;
      if (this.flow) this.goPage(step.path, { state: step.state, step: step.index + 1, flow: this.settings.flow, view: "" }, true);
      else this.set({ state: step.state, view: "", note: "" });
    },

    step: function (offset) {
      const steps = this.steps();
      if (steps.length < 2) return;
      this.goStep(steps[(this.stepIndex(steps) + offset + steps.length) % steps.length]);
    },

    // ---- the two bars -------------------------------------------------------

    pageNotes: function () {
      const relative = this.relative;
      return this.detail ? (this.detail.items || []).filter(function (item) { return item.page === relative || item.page === null || item.page === undefined; }) : [];
    },

    pageRound: function () {
      const relative = this.relative;
      const rounds = this.detail ? (this.detail.rounds || []).slice().reverse() : [];
      return rounds.find(function (round) { return (round.assets || []).indexOf(relative) !== -1; }) || null;
    },

    changeCount: function () {
      const round = this.pageRound();
      const relative = this.relative;
      if (!round || !round.changes || !round.shots) return null;
      const byFile = {};
      (round.shots.files || []).forEach(function (entry) { byFile[entry.file] = entry.page; });
      return (round.changes.shots || []).filter(function (item) { return item.change !== "same" && item.change !== "unmeasured" && (byFile[item.file] === undefined || byFile[item.file] === relative); }).length;
    },

    pageMenu: function () {
      const self = this;
      const project = this.project;
      const page = this.page;
      const siblings = PF.pages().filter(function (item) { return item.project === page.project; });
      const order = project ? project.assets.map(function (asset) { return asset.path; }).concat(project.screens.map(function (screen) { return screen.page; })) : [];
      const rank = function (item) { const index = order.indexOf(PF.relativeTo(project, item.path)); return index === -1 ? order.length : index; };
      siblings.sort(function (a, b) { return rank(a) - rank(b); });
      return PF.menu({
        id: "ctl-page",
        className: "ctl--crumb",
        title: t("tool.page"),
        value: page.path,
        options: siblings.map(function (item) {
          const relative = PF.relativeTo(project, item.path);
          const label = project ? PF.screenTitle(project, relative) : (item.title || item.path);
          return { value: item.path, label: label, note: label === relative ? null : relative };
        }),
        onChange: function (path) { self.goPage(path, { flow: "", step: 1 }); }
      });
    },

    stepper: function () {
      const self = this;
      const steps = this.steps();
      const index = this.stepIndex(steps);
      const many = steps.length > 1;
      const current = h("button", {
        type: "button", class: "ctl ctl--menu ctl--current seg__item", id: "current", title: t("tool.pick"),
        "aria-haspopup": "dialog", "aria-expanded": "false", disabled: many ? null : true,
        onclick: function () { self.openPicker(); }
      }, [
        h("span", { class: "ctl__val", text: steps[index] ? steps[index].label : t("state.default") }),
        many ? h("span", { class: "ctl__count ctl__count--plain", text: (index + 1) + "/" + steps.length }) : null,
        many ? PF.icon("chevronDown", "ctl__chev") : null
      ]);
      this.els.current = current;
      return h("div", { class: "seg seg--stepper", role: "group", "aria-label": this.flow ? t("tool.flowSteps") : t("tool.states") }, [
        PF.button({ id: "ctl-prev", className: "seg__item", icon: "chevronLeft", iconOnly: true, label: t("tool.prev"), title: t("tool.prevTitle"), disabled: !many, onClick: function () { self.step(-1); } }),
        current,
        PF.button({ id: "ctl-next", className: "seg__item", icon: "chevronRight", iconOnly: true, label: t("tool.next"), title: t("tool.nextTitle"), disabled: !many, onClick: function () { self.step(1); } })
      ]);
    },

    decisions: function () {
      const project = this.project;
      const asset = this.asset;
      const settings = this.settings;
      if (!project) return [];
      const writable = PF.api.writable();
      if (project.stop === "directions" && this.page.variants.length > 1) {
        if (!writable) return [];
        return [h("span", { class: "sep" }), PF.button({
          id: "ctl-choose", kind: "primary", label: t("direction.choose", { name: settings.variant }),
          onClick: function () { PF.decide.confirmStop(project, "direction", settings.variant); }
        })];
      }
      if (!asset) return [];
      if (asset.waitingOn === "user" && writable) {
        const open = (asset.comments && asset.comments.open) || 0;
        return [
          h("span", { class: "sep" }),
          PF.button({ id: "ctl-revise", label: t("decide.revise"), title: t("decide.reviseTitle"), onClick: function () { PF.decide.requestChanges(project, [asset.path], open); } }),
          PF.button({ id: "ctl-approve", kind: "primary", label: t("decide.approve"), title: t("decide.approveTitle"), onClick: function () { PF.decide.approve(project, [asset.path]); } })
        ];
      }
      const standing = PF.assetStanding(asset);
      return [h("span", { class: "sep" }), PF.tag(standing.kind, standing.text)];
    },

    drawBars: function (fromRefresh) {
      const self = this;
      const settings = this.settings;
      const page = this.page;
      const project = this.project;
      const notes = PF.noteCounts(this.pageNotes());
      const changed = this.changeCount();
      const signature = JSON.stringify([
        this.route.path, this.route.query.toString(), page, this.asset, project && [project.name, project.stop, project.round, project.flows, project.screens],
        PF.prefs, PF.api.writable(), PF.data.live, notes, changed, !!this.detail
      ]);
      if (signature === this.barSignature || (fromRefresh && PF.popoverOpen())) return;
      this.barSignature = signature;
      const focused = doc.activeElement;
      let again = null;
      if (focused && this.root.contains(focused)) again = focused.id ? "#" + focused.id : focused.dataset.focus ? '[data-focus="' + focused.dataset.focus + '"]' : null;

      const trail = [];
      if (project) trail.push({ label: project.name, href: PF.href("project", project.path) });
      trail.push({ node: this.pageMenu() });
      const single = settings.view === "";
      this.els.where.replaceChildren.apply(this.els.where, [
        PF.crumbs(trail),
        h("span", { class: "sep" }),
        this.stepper(),
        h("span", { class: "bar__gap" }),
        project ? PF.button({
          id: "ctl-notes", icon: "note", label: t("tool.notes"), title: t("tool.notesTitle"), pressed: settings.panel,
          count: notes.open + notes.answered, countKind: notes.answered ? "you" : null,
          onClick: function () { self.set({ panel: !settings.panel, note: "" }); }
        }) : null,
        PF.button({
          id: "ctl-sheet", icon: "grid", label: t("tool.sheet"), title: t("tool.sheetTitle"), pressed: settings.view === "sheet",
          onClick: function () { self.set({ view: settings.view === "sheet" ? "" : "sheet" }); }
        }),
        project && project.round ? PF.button({
          id: "ctl-changes", icon: "changes", label: t("tool.changes"), title: t("tool.changesTitle"), pressed: settings.view === "changes", count: changed,
          onClick: function () { self.set({ view: settings.view === "changes" ? "" : "changes" }); }
        }) : null
      ].concat(this.decisions(), [h("span", { class: "sep" }), PF.liveNote(), PF.settingsButton()]).filter(Boolean));

      const variants = page.variants;
      const variantControl = variants.length < 2 ? null : variants.length <= 4
        ? [h("span", { class: "bar__label", text: t("control.variant") }), PF.segmented({
          id: "ctl-variant", label: t("control.variant"), value: settings.variant,
          options: variants.map(function (name, index) { return { value: name, label: name, title: t("control.variantTitle", { name: name, n: index + 1 }) }; }),
          onChange: function (value) { self.set({ variant: value }); }
        })]
        : PF.menu({ id: "ctl-variant", label: t("control.variant"), value: settings.variant, options: variants.map(function (name) { return { value: name, label: name }; }), onChange: function (value) { self.set({ variant: value }); } });
      this.els.readout = h("span", { class: "readout", id: "readout" });
      this.els.how.replaceChildren.apply(this.els.how, [
        PF.menu({
          id: "ctl-width", label: t("control.width"), value: settings.width, disabled: single ? null : true,
          options: WIDTHS.map(function (width) { return { value: width, label: width === "fit" ? t("width.fit") : width, note: PF.has("width." + width) && width !== "fit" ? t("width." + width) : null }; }),
          onChange: function (value) { self.set({ width: value }); }
        }),
        PF.themeControl(),
        page.fixtures.length > 1 ? PF.menu({
          id: "ctl-data", label: t("control.data"), title: t("control.dataTitle"), value: settings.data,
          options: page.fixtures.map(function (name) { return { value: name, label: PF.named("data", name) }; }),
          onChange: function (value) { self.set({ data: value }); }
        }) : null,
        variantControl,
        PF.menu({
          id: "ctl-platform", label: t("control.platform"), value: settings.platform,
          options: PLATFORMS.map(function (name) { return { value: name, label: name ? PF.named("platform", name) : t("platform.default") }; }),
          onChange: function (value) { self.set({ platform: value }); }
        }),
        PF.menu({
          id: "ctl-motion", label: t("control.motion"), title: t("control.motionTitle"), value: settings.motion,
          options: MOTIONS.map(function (name) { return { value: name, label: t("motion." + name) }; }),
          onChange: function (value) { self.set({ motion: value }); }
        }),
        PF.button({ id: "ctl-replay", icon: "replay", label: t("control.replay"), title: t("control.replayTitle"), onClick: function () { self.replay(); } }),
        h("span", { class: "bar__gap" }),
        this.els.readout,
        PF.button({ id: "ctl-open", icon: "external", iconOnly: true, kind: "quiet", label: t("control.open"), title: t("control.open"), href: this.pageUrl(page, settings.state), target: "_blank" })
      ].reduce(function (all, item) { return all.concat(item); }, []).filter(Boolean));
      this.writeReadout();
      if (again) {
        const target = this.root.querySelector(again);
        if (target) target.focus({ preventScroll: true });
      }
    },

    drawCaption: function () {
      const self = this;
      const caption = this.els.caption;
      caption.hidden = !this.flow;
      if (!this.flow) return;
      const steps = this.steps();
      const index = this.stepIndex(steps);
      const step = steps[index] || {};
      caption.replaceChildren.apply(caption, [
        PF.icon("flow"),
        h("span", { class: "caption__name", text: this.flow.title }),
        h("span", { class: "caption__step", text: t("flow.step", { n: index + 1, total: steps.length }) }),
        step.note ? h("span", { class: "caption__note", text: step.note }) : null,
        h("span", { class: "bar__gap" }),
        PF.button({ id: "ctl-flow-exit", icon: "close", kind: "quiet", label: t("flow.exit"), onClick: function () { self.set({ flow: "", step: 1 }); } })
      ].filter(Boolean));
    },

    // ---- the state picker ---------------------------------------------------

    openPicker: function () {
      const self = this;
      const anchor = this.els.current;
      const steps = this.steps();
      if (!anchor || anchor.disabled || steps.length < 2) return;
      if (PF.popoverOpen()) { PF.closePopover(false); return; }
      const selected = this.stepIndex(steps);
      const list = h("div", { class: "picker__list", role: "listbox", id: PF.nextId("picker"), "aria-label": this.flow ? t("tool.flowSteps") : t("tool.states") });
      const filter = h("input", {
        class: "field field--line", type: "search", placeholder: t("picker.filter"), "aria-label": t("picker.filter"), autocomplete: "off", spellcheck: "false",
        role: "combobox", "aria-expanded": "true", "aria-autocomplete": "list", "aria-controls": list.id
      });
      const node = h("div", { class: "picker", role: "dialog", "aria-label": t("tool.pick") }, [filter, list, h("p", { class: "picker__hint", text: t("picker.hint") })]);
      let matches = [];
      let active = 0;

      function setActive(index) {
        const options = list.querySelectorAll("[role=option]");
        if (!options.length) { filter.removeAttribute("aria-activedescendant"); return; }
        active = (index + options.length) % options.length;
        options.forEach(function (option, position) { option.classList.toggle("is-active", position === active); });
        options[active].scrollIntoView({ block: "nearest" });
        filter.setAttribute("aria-activedescendant", options[active].id);
      }

      function choose(step) {
        PF.closePopover(true);
        self.goStep(step);
      }

      function draw() {
        const words = filter.value.toLowerCase().split(/\s+/).filter(Boolean);
        matches = steps.filter(function (step) {
          const text = (step.label + " " + step.state).toLowerCase();
          return words.every(function (word) { return text.indexOf(word) !== -1; });
        });
        list.replaceChildren();
        let heading = null;
        let box = null;
        matches.forEach(function (step, position) {
          if (!box || step.group !== heading) {
            heading = step.group;
            box = h("div", { class: "picker__group", role: "group", "aria-label": step.group || null }, step.group ? h("div", { class: "picker__heading", text: step.group }) : null);
            list.appendChild(box);
          }
          box.appendChild(h("div", {
            class: "pop__opt", role: "option", id: PF.nextId("step"), "aria-selected": String(steps.indexOf(step) === selected),
            onmousedown: function (event) { event.preventDefault(); },
            onmousemove: function () { if (active !== position) setActive(position); },
            onclick: function () { choose(step); }
          }, [h("span", { class: "pop__check" }, steps.indexOf(step) === selected ? PF.icon("check") : null), h("span", { class: "pop__label", text: step.label })]));
        });
        if (!matches.length) list.appendChild(h("p", { class: "picker__none", text: t("picker.none") }));
        setActive(Math.max(0, matches.indexOf(steps[selected])));
      }

      filter.addEventListener("input", draw);
      filter.addEventListener("keydown", function (event) {
        if (event.key === "Escape") { event.preventDefault(); event.stopPropagation(); PF.closePopover(true); }
        else if (event.key === "Enter" && matches.length) { event.preventDefault(); choose(matches[active]); }
        else if (event.key === "ArrowDown") { event.preventDefault(); setActive(active + 1); }
        else if (event.key === "ArrowUp") { event.preventDefault(); setActive(active - 1); }
        else if (event.key === "Tab") PF.closePopover(false);
      });
      // Filled before it is placed: the popover takes its height from what it holds.
      draw();
      PF.openPopover(anchor, node, {});
      setActive(active);
      filter.focus();
    },

    // ---- one state in the frame ----------------------------------------------

    frameDocument: function () {
      try { return this.els.iframe.contentDocument || null; } catch (error) { return null; }
    },

    // Where the preview really is, so that using the prototype moves the
    // workbench as well as the other way round.
    frameTarget: function () {
      try {
        const where = this.els.iframe.contentWindow.location;
        let path = decodeURIComponent(where.pathname).replace(/^\//, "");
        if (path === "" || /\/$/.test(path)) path += "index.html";
        const page = PF.pageAt(path);
        if (!page) return null;
        const query = new URLSearchParams(where.search);
        const screen = page.project !== null ? PF.screenFor(PF.projectAt(page.project), PF.relativeTo(PF.projectAt(page.project), page.path)) : null;
        const declared = screen ? screen.states.filter(function (state) { return !state.missing; }).map(function (state) { return state.id; }) : [];
        const states = declared.length ? declared : (page.states.length ? page.states : [""]);
        let state = query.get("state");
        if (state === null || states.indexOf(state) === -1) state = states[0] || "";
        return {
          page: page.path,
          state: state,
          look: [query.get("theme") || "system", query.get("platform") || "", query.get("variant") || page.variants[0] || "", query.get("data") || page.fixtures[0] || "", query.get("motion") || "full"].join("|")
        };
      } catch (error) {
        return null;
      }
    },

    drawSingle: function () {
      const page = this.page;
      const settings = this.settings;
      const url = this.pageUrl(page, settings.state);
      const now = this.frameTarget();
      const same = now && now.page === page.path && now.state === settings.state && this.shown === this.look();
      if (this.pending ? this.pending.url !== url : !same) {
        this.pending = { url: url, look: this.look() };
        this.els.iframe.setAttribute("src", url);
      }
      this.layout();
    },

    layout: function () {
      if (!this.page || !this.settings || this.settings.view !== "") return;
      const stage = this.els.stage;
      const fit = this.settings.width === "fit";
      const room = stage.getBoundingClientRect();
      const pad = fit ? 0 : 48;
      const availableW = Math.max(240, room.width - pad);
      const availableH = Math.max(240, room.height - pad);
      const width = fit ? availableW : Number(this.settings.width);
      const height = fit ? availableH : (HEIGHTS[width] || 900);
      const scale = Math.min(1, availableW / width, availableH / height);
      const iframe = this.els.iframe;
      stage.dataset.fit = String(fit);
      iframe.style.width = width + "px";
      iframe.style.height = height + "px";
      iframe.style.transform = "scale(" + scale + ")";
      this.els.frame.style.width = Math.round(width * scale) + "px";
      this.els.frame.style.height = Math.round(height * scale) + "px";
      this.scale = scale;
      this.size = { width: Math.round(width), height: Math.round(height) };
      this.writeReadout();
      this.placePins();
    },

    writeReadout: function () {
      const readout = this.els.readout;
      if (!readout) return;
      if (this.settings.view !== "" || !this.size.width) { readout.textContent = ""; return; }
      readout.textContent = t("stage.size", { w: this.size.width, h: this.size.height }) + (this.scale < 0.995 ? t("stage.scale", { pct: Math.round(this.scale * 100) }) : "");
    },

    // Entrances only play on mount, so replaying means loading the preview again.
    replay: function () {
      if (this.settings.view === "sheet") { this.modeSignature = ""; this.drawSheet(); return; }
      if (this.settings.view !== "") return;
      try { this.els.iframe.contentWindow.location.reload(); } catch (error) { this.els.iframe.setAttribute("src", this.els.iframe.getAttribute("src")); }
    },

    onFrameLoad: function () {
      const self = this;
      const now = this.frameTarget();
      if (this.pending) this.shown = this.pending.look;
      else if (now) this.shown = now.look;
      this.pending = null;
      try {
        const inner = this.els.iframe.contentWindow;
        const follow = function () { self.followFrame(); };
        ["pushState", "replaceState"].forEach(function (name) {
          const original = inner.history[name];
          inner.history[name] = function () {
            const result = original.apply(inner.history, arguments);
            follow();
            return result;
          };
        });
        inner.addEventListener("popstate", follow);
        inner.addEventListener("scroll", function () { self.placePins(); }, true);
        inner.document.addEventListener("pfui:params", function () { self.placePins(); });
        inner.document.addEventListener("keydown", function (event) {
          const target = event.target;
          if (event.defaultPrevented || (target && target.closest && target.closest("input, textarea, select, [contenteditable]"))) return;
          self.keys(event);
        });
      } catch (error) { /* a page outside this origin cannot be followed */ }
      this.placePins();
      if (now) this.followTo(now);
    },

    followFrame: function () {
      if (this.pending || !this.page || this.settings.view !== "") return;
      const now = this.frameTarget();
      if (now) this.followTo(now);
    },

    followTo: function (now) {
      if (!this.page || this.settings.view !== "") return;
      if (now.page !== this.page.path) this.goPage(now.page, { state: now.state, flow: "", step: 1 }, true);
      else if (now.state !== this.settings.state) this.set({ state: now.state, note: "" });
    },

    // ---- every state side by side ----------------------------------------------

    drawSheet: function () {
      const self = this;
      const page = this.page;
      const container = this.els.sheet;
      const signature = JSON.stringify([page.path, this.look(), this.orderedStates(), container.clientWidth, PF.prefs.lang]);
      if (signature === this.modeSignature) return;
      this.modeSignature = signature;
      this.writeReadout();
      if (this.lazy) this.lazy.disconnect();
      this.lazy = "IntersectionObserver" in win ? new win.IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (!entry.isIntersecting) return;
          entry.target.src = entry.target.dataset.src;
          self.lazy.unobserve(entry.target);
        });
      }, { root: container, rootMargin: "600px" }) : null;
      const gap = 24;
      const room = Math.max(320, container.clientWidth - 48 - 24);
      const scale = Math.min(0.5, (room - gap * (SHEET_WIDTHS.length - 1)) / SHEET_WIDTHS.reduce(function (sum, width) { return sum + width; }, 0));
      const grid = h("div", { class: "sheet__grid" }, this.orderedStates().map(function (state) {
        const label = PF.stateLabel(self.screen, state);
        return h("div", { class: "sheet__row" }, SHEET_WIDTHS.map(function (width) {
          const height = HEIGHTS[width] || 900;
          const iframe = h("iframe", { title: t("sheet.cell", { state: label, width: width }), tabindex: "-1", data: { src: self.pageUrl(page, state) } });
          iframe.style.width = width + "px";
          iframe.style.height = height + "px";
          iframe.style.transform = "scale(" + scale + ")";
          if (self.lazy) self.lazy.observe(iframe);
          else iframe.src = iframe.dataset.src;
          const frame = h("div", { class: "cell__frame" }, [
            iframe,
            h("button", { type: "button", class: "cell__open", "aria-label": t("sheet.open", { state: label, width: width }), onclick: function () { self.set({ state: state, view: "", width: String(width) }); } })
          ]);
          frame.style.height = Math.round(height * scale) + "px";
          const cell = h("figure", { class: "cell" }, [frame, h("figcaption", { class: "cell__meta" }, [h("strong", { text: label }), h("span", { text: t("stage.size", { w: width, h: height }) })])]);
          cell.style.width = Math.round(width * scale) + "px";
          return cell;
        }));
      }));
      container.replaceChildren(grid);
    },

    // ---- what changed since the round before ------------------------------------

    drawChanges: function () {
      const project = this.project;
      const container = this.els.changes;
      const round = this.pageRound();
      const signature = JSON.stringify([this.relative, round, !!this.detail, PF.prefs.lang]);
      if (signature === this.modeSignature) return;
      this.modeSignature = signature;
      this.writeReadout();
      let body;
      if (!project) body = [h("p", { class: "quiet", text: t("changes.noProject") })];
      else if (!this.detail) body = [h("p", { class: "quiet", text: t("loading") })];
      else if (!round) body = [h("p", { class: "quiet", text: t("changes.notShown") })];
      else {
        body = [
          h("h2", { class: "block__title", text: t("changes.titleRound", { n: round.n }) }),
          h("div", { class: "round__note" }, PF.paragraphs(round.note, "prose"))
        ].concat(PF.changesBlock(project, round, this.relative));
      }
      container.replaceChildren(h("div", { class: "changes__in" }, body));
    },

    // ---- comments pinned to the page ----------------------------------------------

    buildPanel: function () {
      const self = this;
      const panel = this.els.panel;
      this.els.draft = h("p", { class: "panel__draft", hidden: true });
      this.els.pick = PF.button({ id: "ctl-pick", icon: "target", label: t("note.pick"), title: t("note.pickTitle"), onClick: function () { self.setPicking(!self.picking); } });
      this.composer = null;
      this.els.compose = h("div", { class: "panel__compose" }, [this.els.pick, this.els.draft]);
      this.els.filter = h("div", { class: "panel__filter" });
      this.els.list = h("div", { class: "panel__list" });
      panel.append(
        h("header", { class: "panel__head" }, [
          h("h2", { class: "panel__title", text: t("notes.title") }),
          PF.button({ id: "ctl-panel-close", icon: "close", iconOnly: true, kind: "quiet", label: t("action.close"), onClick: function () { self.set({ panel: false, note: "" }); } })
        ]),
        this.els.compose, this.els.filter, this.els.list
      );
    },

    noteContext: function () {
      const settings = this.settings;
      return {
        page: this.relative,
        state: settings.state || null,
        variant: settings.variant || null,
        data: settings.data || null,
        theme: PF.prefs.theme === "system" ? null : PF.prefs.theme,
        width: this.size.width || null,
        anchor: this.draft
      };
    },

    drawPanel: function () {
      const self = this;
      const els = this.els;
      const settings = this.settings;
      const project = this.project;
      els.panel.hidden = !settings.panel;
      if (!settings.panel) { this.placePins(); return; }
      if (this.composerFor !== (project ? project.path : null)) {
        // The composer is built once per project and never redrawn, so text being typed survives updates.
        this.composerFor = project ? project.path : null;
        const old = els.compose.querySelector(".composer");
        if (old) old.remove();
        if (project && PF.api.writable()) {
          this.composer = PF.composer(project, function () { return self.noteContext(); }, function (result) {
            self.draft = null;
            self.panelFilter = "open";
            self.set({ note: result.id || "", panel: true });
          });
          els.compose.appendChild(this.composer.node);
        }
      }
      els.compose.hidden = !(project && PF.api.writable());
      els.pick.setAttribute("aria-pressed", String(this.picking));
      els.pick.disabled = settings.view !== "";
      els.draft.hidden = !this.draft;
      if (this.draft) {
        els.draft.replaceChildren(
          h("span", { class: "pin pin--inline", text: "+" }),
          h("span", { class: "panel__where", text: t("note.at", { label: this.draft.label }) }),
          PF.button({ icon: "close", iconOnly: true, kind: "quiet", label: t("note.clearSpot"), title: t("note.clearSpot"), onClick: function () { self.draft = null; self.drawPanel(); } })
        );
      }
      const items = this.pageNotes();
      if (!project) {
        els.filter.replaceChildren();
        els.list.replaceChildren(h("p", { class: "quiet", text: t("notes.noProject") }));
        return;
      }
      if (this.panelFilter === null) this.panelFilter = PF.firstFilter(items);
      const selected = items.find(function (item) { return item.id === settings.note; });
      if (selected && PF.filterNotes([selected], this.panelFilter).length === 0) {
        this.panelFilter = selected.source !== "reviewer" ? "findings" : selected.status === "open" ? "open" : selected.status === "closed" ? "closed" : "answered";
      }
      const shown = PF.filterNotes(items, this.panelFilter).slice().reverse();
      els.filter.replaceChildren(items.length ? PF.noteFilter(items, this.panelFilter, function (value) { self.panelFilter = value; self.drawPanel(); }) : "");
      els.list.replaceChildren.apply(els.list, shown.length
        ? shown.map(function (item) {
          const card = PF.noteCard(project, item, { idPrefix: "panel-", onOpen: function (note) { self.openNote(note); } });
          if (item.id === settings.note) card.classList.add("is-selected");
          return card;
        })
        : [h("p", { class: "quiet", text: items.length ? t("notes.noneHere") : (this.detail ? t("notes.nonePage") : t("loading")) })]);
      if (settings.note && this.scrolledTo !== settings.note) {
        const card = els.list.querySelector(".is-selected");
        if (card) { card.scrollIntoView({ block: "nearest" }); this.scrolledTo = settings.note; }
      }
      this.placePins();
    },

    openNote: function (item) {
      const settings = this.settings;
      this.set({
        state: item.state || settings.state,
        variant: item.variant || settings.variant,
        data: item.data || settings.data,
        width: item.width && WIDTHS.indexOf(String(item.width)) !== -1 ? String(item.width) : settings.width,
        view: "",
        note: item.id,
        panel: true
      });
    },

    setPicking: function (on) {
      this.picking = !!on && this.settings.view === "" && !!this.project && PF.api.writable();
      this.els.marks.classList.toggle("is-picking", this.picking);
      this.els.box.hidden = true;
      this.els.hint.hidden = !this.picking;
      if (this.picking) this.els.hint.textContent = t("note.pickHint");
      if (this.picking && !this.settings.panel) this.set({ panel: true });
      else this.drawPanel();
    },

    hit: function (event) {
      const inner = this.frameDocument();
      if (!inner) return null;
      const box = this.els.frame.getBoundingClientRect();
      const x = (event.clientX - box.left) / this.scale;
      const y = (event.clientY - box.top) / this.scale;
      let element = inner.elementFromPoint(x, y);
      if (!element || element === inner.documentElement) element = inner.body;
      return element ? { element: element, x: x, y: y } : null;
    },

    pickMove: function (event) {
      if (!this.picking) return;
      const found = this.hit(event);
      const box = this.els.box;
      if (!found) { box.hidden = true; return; }
      const rect = found.element.getBoundingClientRect();
      box.hidden = false;
      box.style.left = Math.round(rect.left * this.scale) + "px";
      box.style.top = Math.round(rect.top * this.scale) + "px";
      box.style.width = Math.round(rect.width * this.scale) + "px";
      box.style.height = Math.round(rect.height * this.scale) + "px";
    },

    pickWheel: function (event) {
      if (!this.picking) return;
      try { this.els.iframe.contentWindow.scrollBy(event.deltaX / this.scale, event.deltaY / this.scale); } catch (error) { /* nothing to scroll */ }
      this.els.box.hidden = true;
    },

    pickClick: function (event) {
      if (!this.picking) return;
      event.preventDefault();
      const found = this.hit(event);
      if (!found) return;
      const rect = found.element.getBoundingClientRect();
      const inner = this.els.iframe.contentWindow;
      this.draft = {
        selector: selectorFor(found.element),
        label: labelFor(found.element),
        rect: [rect.left, rect.top, rect.width, rect.height],
        point: [rect.width ? clamp((found.x - rect.left) / rect.width) : 0.5, rect.height ? clamp((found.y - rect.top) / rect.height) : 0.5],
        viewport: [inner.innerWidth, inner.innerHeight]
      };
      this.setPicking(false);
      if (this.composer && this.composer.field) this.composer.field.focus();
    },

    anchorPoint: function (inner, anchor) {
      if (!anchor || !anchor.selector) return null;
      let element = null;
      try { element = inner.querySelector(anchor.selector); } catch (error) { element = null; }
      if (!element) return null;
      const rect = element.getBoundingClientRect();
      if (!rect.width && !rect.height) return null;
      const point = anchor.point || [0.5, 0.5];
      const x = rect.left + point[0] * rect.width;
      const y = rect.top + point[1] * rect.height;
      const frame = this.els.iframe.contentWindow;
      if (x < 0 || y < 0 || x > frame.innerWidth || y > frame.innerHeight) return null;
      return { x: x * this.scale, y: y * this.scale };
    },

    placePins: function () {
      const self = this;
      const marks = this.els.marks;
      if (!marks || !this.settings) return;
      const inner = this.settings.view === "" && this.page ? this.frameDocument() : null;
      const settings = this.settings;
      const wanted = {};
      if (inner && inner.body && !this.pending) {
        this.pageNotes().forEach(function (item) {
          if (!item.anchor || item.page !== self.relative) return;
          if (item.status === "closed" && item.id !== settings.note) return;
          if (item.state && item.state !== settings.state) return;
          if (item.variant && item.variant !== settings.variant) return;
          const at = self.anchorPoint(inner, item.anchor);
          if (at) wanted[item.id] = { at: at, item: item };
        });
        if (this.draft) {
          const at = this.anchorPoint(inner, this.draft);
          if (at) wanted.draft = { at: at, item: null };
        }
      }
      Array.prototype.slice.call(marks.querySelectorAll(".pin")).forEach(function (pin) {
        if (!wanted[pin.dataset.id]) pin.remove();
      });
      Object.keys(wanted).forEach(function (id) {
        const entry = wanted[id];
        let pin = marks.querySelector('.pin[data-id="' + id + '"]');
        if (!pin) {
          pin = entry.item
            ? h("button", { type: "button", class: "pin", data: { id: id }, onclick: function (event) { event.stopPropagation(); self.scrolledTo = ""; self.set({ note: id, panel: true }); } })
            : h("span", { class: "pin pin--draft", data: { id: id }, text: "+" });
          marks.appendChild(pin);
        }
        if (entry.item) {
          pin.textContent = PF.pinNumber(entry.item);
          pin.dataset.status = entry.item.status;
          pin.dataset.source = entry.item.source;
          pin.setAttribute("aria-label", t("note.pin", { n: PF.pinNumber(entry.item) }));
          pin.classList.toggle("is-selected", id === settings.note);
        }
        pin.style.left = Math.round(entry.at.x) + "px";
        pin.style.top = Math.round(entry.at.y) + "px";
      });
    },

    // ---- keys ---------------------------------------------------------------

    cycle: function (key, values) {
      if (values.length < 2) return;
      const change = {};
      change[key] = values[(values.indexOf(this.settings[key]) + 1) % values.length];
      this.set(change);
    },

    keys: function (event) {
      if (!this.page || doc.querySelector(".backdrop")) return;
      const settings = this.settings;
      const target = event.target;
      const typing = !!(target && target.closest && target.closest("input, textarea, select, [contenteditable]"));
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") { event.preventDefault(); this.openPicker(); return; }
      if (event.key === "Escape") {
        if (PF.popoverOpen()) return;
        if (this.picking) { event.preventDefault(); this.setPicking(false); }
        else if (!typing && settings.panel) this.set({ panel: false, note: "" });
        return;
      }
      if (event.ctrlKey || event.metaKey || event.altKey || typing || PF.popoverOpen()) return;
      if (event.key === "]") this.step(1);
      else if (event.key === "[") this.step(-1);
      else if (event.key === "/") { event.preventDefault(); this.openPicker(); }
      else if (event.key === "?") PF.showShortcuts();
      else if (event.key === "t") PF.setTheme({ system: "light", light: "dark", dark: "system" }[PF.prefs.theme]);
      else if (event.key === "s") this.set({ view: settings.view === "sheet" ? "" : "sheet" });
      else if (event.key === "r") this.replay();
      else if (event.key === "m") this.cycle("motion", MOTIONS);
      else if (event.key === "d") this.cycle("data", this.page.fixtures);
      else if (event.key === "c") { if (this.project && PF.api.writable()) { event.preventDefault(); this.setPicking(!this.picking); } }
      else if (/^[1-9]$/.test(event.key)) {
        const variant = this.page.variants[Number(event.key) - 1];
        if (variant) this.set({ variant: variant });
      }
    }
  };

  PF.views.review = view;
  PF.start();
})(window, document);
