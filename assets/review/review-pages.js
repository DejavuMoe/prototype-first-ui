/*
 * Review workbench, part 2 of 3: the list of projects, one project in full, and
 * the pieces the review view borrows (comments, changes between rounds, the
 * questions a decision asks).
 */
(function pagesModule(win, doc) {
  "use strict";

  const PF = win.PFUI;
  const h = PF.h;
  const t = PF.t;
  const tn = PF.tn;

  function topBar(items) {
    return h("header", { class: "bar", "data-bar": "top" }, [PF.crumbs(items), h("span", { class: "bar__gap" }), PF.liveNote(), PF.settingsButton()]);
  }

  function paragraphs(text, className) {
    return String(text || "").split(/\n\s*\n/).filter(function (part) { return part.trim(); }).map(function (part) {
      return h("p", { class: className || null, text: part.trim() });
    });
  }

  // ---- the four stops ------------------------------------------------------

  function stopNote(project, step) {
    if (step.state === "later") return "";
    if (step.state === "agent") return t("stop.agent");
    if (step.state === "you") return t(step.name === "brief" ? "stop.youConfirm" : step.name === "directions" ? "stop.youChoose" : "stop.youReview");
    if (step.name === "brief") return t("stop.confirmed");
    if (step.name === "directions") return project.stops && project.stops.chosen ? t("stop.chose", { name: project.stops.chosen }) : t("stop.chosen");
    return t("stop.approved");
  }

  function track(project, mini) {
    const steps = PF.stopStates(project);
    if (!steps) return null;
    return h("ol", { class: "track" + (mini ? " track--mini" : ""), "aria-label": t("stop.label") }, steps.map(function (step, index) {
      const name = t("stop." + step.name);
      const note = stopNote(project, step);
      return h("li", { class: "track__step", "data-state": step.state, "aria-current": step.state === "you" || step.state === "agent" ? "step" : null, title: mini ? name + (note ? ": " + note : "") : null }, [
        h("span", { class: "track__node" }, step.state === "done" ? PF.icon("check") : String(index + 1)),
        mini ? h("span", { class: "visually-hidden", text: name + (note ? ", " + note : "") }) : h("span", { class: "track__text" }, [
          h("span", { class: "track__name", text: name }),
          h("span", { class: "track__what", text: t("stop." + step.name + ".what") }),
          note ? h("span", { class: "track__note", text: note }) : null
        ])
      ]);
    }));
  }

  // ---- home ----------------------------------------------------------------

  function projectRow(project) {
    const turn = PF.turnOf(project);
    const current = PF.stopStates(project);
    const at = current ? current.find(function (step) { return step.state === "you" || step.state === "agent"; }) : null;
    return h("article", { class: "proj", "data-who": turn.who }, [
      h("div", { class: "proj__body" }, [
        h("h3", { class: "proj__name" }, h("a", { href: PF.href("project", project.path), text: project.name })),
        h("p", { class: "proj__turn", text: turn.text }),
        h("div", { class: "proj__meta" }, [
          track(project, true),
          at ? h("span", { class: "proj__stop", text: t("stop." + at.name) }) : null,
          PF.tag("plain", t("rigor." + project.rigor), t("rigor." + project.rigor + ".what")),
          project.comments && project.comments.open ? PF.tag("you", tn("count.openComments", project.comments.open)) : null,
          project.lastActivity ? h("span", { class: "proj__when", text: t("home.updated", { when: PF.ago(project.lastActivity) }) }) : null
        ])
      ]),
      PF.button({ label: turn.action, kind: turn.who === "you" ? "primary" : null, href: turn.href })
    ]);
  }

  function projectGroup(title, list) {
    if (!list.length) return null;
    return h("section", { class: "group" }, [h("h2", { class: "group__title", text: title }), h("div", { class: "group__rows" }, list.map(projectRow))]);
  }

  PF.views.home = {
    mount: function (root) {
      this.root = root;
      this.draw();
    },
    update: function () { this.draw(); },
    refresh: function () { this.draw(); },
    draw: function () {
      const projects = PF.projects();
      const turns = projects.map(function (project) { return PF.turnOf(project).who; });
      const pick = function (who) { return projects.filter(function (_, index) { return turns[index] === who; }); };
      const loose = PF.pages().filter(function (page) { return page.project === null; });
      const body = [h("h1", { class: "page__title", text: t("home.title") })];
      if (!projects.length && !loose.length) {
        body.push(h("div", { class: "blank" }, [h("p", { class: "blank__title", text: t("home.empty") }), h("p", { class: "blank__text", text: t("home.emptyHow") })]));
      }
      body.push(projectGroup(t("home.yours"), pick("you")), projectGroup(t("home.agents"), pick("agent")), projectGroup(t("home.settled"), pick("none")));
      if (loose.length) {
        body.push(h("section", { class: "group" }, [
          h("h2", { class: "group__title", text: t("home.loose") }),
          h("ul", { class: "loose" }, loose.map(function (page) {
            return h("li", {}, [h("a", { href: PF.href("review", page.path), text: page.title || page.path }), h("span", { class: "loose__path", text: page.path })]);
          }))
        ]));
      }
      body.push(h("p", { class: "page__foot", text: t("home.foot", { root: PF.data.manifest.root, version: PF.data.manifest.skill }) }));
      const scroll = this.root.querySelector(".page") ? this.root.querySelector(".page").scrollTop : 0;
      this.root.replaceChildren(topBar([]), h("main", { class: "page", id: "main" }, h("div", { class: "page__in" }, body)));
      this.root.querySelector(".page").scrollTop = scroll;
    }
  };

  // ---- what a screenshot shows --------------------------------------------

  function shotInfo(entry) {
    const query = new URLSearchParams(String(entry.url || "").split("?")[1] || "");
    return { page: entry.page, width: entry.width, state: query.get("state") || "", variant: query.get("variant") || "", data: query.get("data") || "", theme: query.get("theme") || "" };
  }

  function shotLabel(project, info) {
    const screen = PF.screenFor(project, info.page);
    const parts = [PF.screenTitle(project, info.page)];
    if (info.variant) parts.push(info.variant);
    if (info.state) parts.push(PF.stateLabel(screen, info.state));
    if (info.data) parts.push(PF.named("data", info.data));
    if (info.theme) parts.push(t("theme." + info.theme));
    parts.push(t("shot.width", { width: info.width }));
    return parts;
  }

  /*
   * What changed since the round before: the files, then each state whose
   * screenshot differs, old beside new. `only` narrows it to one page.
   */
  function changesBlock(project, round, only) {
    const changes = round && round.changes;
    if (!round) return [h("p", { class: "quiet", text: t("round.none") })];
    if (!changes) return [h("p", { class: "quiet", text: t("changes.first") })];
    const out = [];
    const files = changes.files || {};
    const touched = (files.changed || []).concat(files.added || [], files.removed || []);
    out.push(h("p", { class: "changes__files" }, touched.length
      ? [tn("changes.files", touched.length, { round: changes.since }), " ", h("span", { class: "filelist", text: touched.join(", ") })]
      : t("changes.noFiles", { round: changes.since })));
    const shots = round.shots;
    if (!shots) {
      out.push(h("p", { class: "quiet", text: t("changes.noShots") }));
      return out;
    }
    const byFile = {};
    (shots.files || []).forEach(function (entry) { byFile[entry.file] = entry; });
    const differing = (changes.shots || []).filter(function (item) {
      if (item.change === "same" || item.change === "unmeasured") return false;
      const entry = byFile[item.file];
      return !only || !entry || entry.page === only;
    });
    const compared = (changes.shots || []).filter(function (item) { const entry = byFile[item.file]; return !only || !entry || entry.page === only; }).length;
    if (!differing.length) {
      out.push(h("p", { class: "quiet", text: compared ? tn("changes.same", compared) : t("changes.noneHere") }));
      return out;
    }
    out.push(h("p", { class: "changes__count", text: t("changes.count", { n: differing.length, total: compared }) }));
    const base = project.prefix;
    out.push(h("div", { class: "pairs" }, differing.map(function (item) {
      const entry = byFile[item.file];
      const info = entry ? shotInfo(entry) : null;
      const before = PF.api.url(base + "screenshots/rounds/" + changes.since + "/" + item.file);
      const after = PF.api.url(base + shots.dir + "/" + item.file);
      const label = info ? shotLabel(project, info) : [item.file];
      const measure = item.change === "added" ? t("changes.added") : item.change === "removed" ? t("changes.removed") : t("changes.share", { share: item.share && item.share >= 0.1 ? item.share.toFixed(1) : "< 0.1" });
      const image = function (source, caption) {
        return h("figure", { class: "pair__side" }, [h("figcaption", { text: caption }), source ? h("img", { src: source, alt: caption + ": " + label.join(", "), loading: "lazy" }) : h("div", { class: "pair__none", text: t("changes.nothing") })]);
      };
      const open = info ? PF.reviewHref(project, info.page, { state: info.state, variant: info.variant, data: info.data, width: info.width }) : null;
      return h("section", { class: "pair" }, [
        h("header", { class: "pair__head" }, [
          h("span", { class: "pair__name" }, label.map(function (part) { return h("span", { text: part }); })),
          h("span", { class: "pair__measure", text: measure }),
          open ? h("a", { class: "pair__open", href: open, text: t("action.openLive") }) : null
        ]),
        h("div", { class: "pair__images" }, [image(item.change === "added" ? null : before, t("changes.before", { round: changes.since })), image(item.change === "removed" ? null : after, t("changes.after", { round: round.n }))])
      ]);
    })));
    return out;
  }

  // ---- comments ------------------------------------------------------------

  function pinNumber(item) { return String(item.id || "").replace(/^c/, ""); }

  function whereParts(project, item) {
    if (!item.page) return [t("note.wholeRound")];
    const screen = PF.screenFor(project, item.page);
    const parts = [PF.screenTitle(project, item.page)];
    if (item.variant) parts.push(item.variant);
    if (item.state) parts.push(PF.stateLabel(screen, item.state));
    if (item.data) parts.push(PF.named("data", item.data));
    if (item.width) parts.push(t("shot.width", { width: item.width }));
    return parts;
  }

  function noteHref(project, item) {
    if (!item.page) return null;
    return PF.reviewHref(project, item.page, { state: item.state, variant: item.variant, data: item.data, width: item.width, note: item.id, panel: 1 });
  }

  function editNote(project, item) {
    const field = h("textarea", { class: "field", rows: "4", "data-autofocus": true, "aria-label": t("note.text") });
    field.value = item.text;
    const box = PF.dialog({
      title: t("note.editTitle"),
      body: field,
      submit: function () { save(); },
      actions: function (close) {
        return [PF.button({ label: t("action.cancel"), onClick: close }), PF.button({ label: t("action.save"), kind: "primary", onClick: save })];
      }
    });
    function save() {
      if (!field.value.trim()) { field.focus(); return; }
      PF.send("item", { project: project.path, id: item.id, action: "edit", text: field.value.trim() }).then(function (done) { if (done) box.close(); });
    }
  }

  function noteCard(project, item, options) {
    const own = item.source === "reviewer";
    const answered = item.status === "addressed" || item.status === "declined";
    const writable = PF.api.writable();
    const act = function (action, done) {
      return function () { PF.send("item", { project: project.path, id: item.id, action: action }).then(function (ok) { if (ok && done) PF.toast(done); }); };
    };
    const actions = [];
    if (writable && item.status === "closed") actions.push(PF.button({ label: t("note.reopen"), kind: "quiet", onClick: act("reopen") }));
    if (writable && answered) {
      actions.push(PF.button({ label: t("note.reopen"), kind: "quiet", title: t("note.reopenTitle"), onClick: act("reopen") }));
      actions.push(PF.button({ label: t("note.close"), kind: "quiet", title: t("note.closeTitle"), onClick: act("close") }));
    }
    if (writable && item.status === "open") {
      if (own && !item.reply) {
        actions.push(PF.button({ label: t("action.edit"), kind: "quiet", onClick: function () { editNote(project, item); } }));
        actions.push(PF.button({ label: t("action.delete"), kind: "quiet", onClick: act("delete", t("note.deleted")) }));
      } else {
        actions.push(PF.button({ label: t("note.close"), kind: "quiet", onClick: act("close") }));
      }
    }
    const link = options && options.onOpen ? null : noteHref(project, item);
    const where = whereParts(project, item).map(function (part) { return h("span", { text: part }); });
    const status = item.status === "open" ? (own ? PF.tag("agent", t("note.waiting")) : PF.tag("plain", t("note.finding")))
      : item.status === "addressed" ? PF.tag("you", t("note.addressed"))
        : item.status === "declined" ? PF.tag("you", t("note.declined")) : PF.tag("plain", t("note.closed"));
    return h("article", { class: "note", "data-status": item.status, "data-source": item.source, "data-id": item.id, id: options && options.idPrefix ? options.idPrefix + item.id : null }, [
      h("header", { class: "note__head" }, [
        h("span", { class: "pin pin--inline", "data-status": item.status, "data-source": item.source, text: pinNumber(item) }),
        options && options.onOpen
          ? h("button", { type: "button", class: "note__where", onclick: function () { options.onOpen(item); } }, where)
          : link ? h("a", { class: "note__where", href: link }, where) : h("span", { class: "note__where" }, where),
        item.severity ? PF.tag("plain", item.severity.toUpperCase(), t("note.severity")) : null,
        h("span", { class: "note__when", text: PF.ago(item.at), title: PF.clock(item.at) })
      ]),
      h("div", { class: "note__text" }, paragraphs(item.text)),
      item.anchor && item.anchor.label ? h("p", { class: "note__anchor", text: t("note.on", { label: item.anchor.label }) }) : null,
      item.reply ? h("div", { class: "note__reply" }, [
        h("span", { class: "note__who", text: item.status === "declined" ? t("note.replyDeclined") : t("note.reply") }),
        paragraphs(item.reply)
      ]) : null,
      h("footer", { class: "note__foot" }, [status, h("span", { class: "note__gap" }), actions])
    ]);
  }

  function noteCounts(items) {
    const yours = items.filter(function (item) { return item.source === "reviewer"; });
    return {
      open: yours.filter(function (item) { return item.status === "open"; }).length,
      answered: yours.filter(function (item) { return item.status === "addressed" || item.status === "declined"; }).length,
      closed: yours.filter(function (item) { return item.status === "closed"; }).length,
      findings: items.filter(function (item) { return item.source !== "reviewer" && item.status !== "closed"; }).length
    };
  }

  function filterNotes(items, filter) {
    return items.filter(function (item) {
      if (filter === "findings") return item.source !== "reviewer" && item.status !== "closed";
      if (item.source !== "reviewer") return false;
      if (filter === "open") return item.status === "open";
      if (filter === "answered") return item.status === "addressed" || item.status === "declined";
      if (filter === "closed") return item.status === "closed";
      return true;
    });
  }

  function noteFilter(items, value, onChange) {
    const counts = noteCounts(items);
    const options = [
      { value: "answered", label: t("notes.answered"), count: counts.answered || null },
      { value: "open", label: t("notes.open"), count: counts.open || null },
      { value: "closed", label: t("notes.closed"), count: counts.closed || null }
    ];
    if (counts.findings) options.push({ value: "findings", label: t("notes.findings"), count: counts.findings });
    return PF.segmented({ label: t("notes.filter"), value: value, options: options, onChange: onChange });
  }

  /* The filter a reader most likely wants first: what needs them, then what is still open. */
  function firstFilter(items) {
    const counts = noteCounts(items);
    return counts.answered ? "answered" : counts.open ? "open" : counts.findings ? "findings" : counts.closed ? "closed" : "open";
  }

  // ---- the user's decisions -------------------------------------------------

  function wordsField(label, placeholder) {
    const field = h("textarea", { class: "field", rows: "3", placeholder: placeholder || "", id: PF.nextId("words") });
    return { node: h("div", { class: "form__row" }, [h("label", { class: "form__label", for: field.id, text: label }), field]), field: field };
  }

  function languagePending(project) {
    const language = PF.assetFor(project, "system.html");
    return !!(project.stops && language && language.status !== "approved");
  }

  function assetChecklist(project, preselected, reasonFor) {
    const waiting = project.assets.filter(function (asset) { return asset.waitingOn === "user"; });
    const boxes = [];
    const node = h("fieldset", { class: "checks" }, [h("legend", { class: "form__label", text: t("decide.which") })].concat(waiting.map(function (asset) {
      const reason = reasonFor ? reasonFor(asset) : null;
      const id = PF.nextId("asset");
      const box = h("input", { type: "checkbox", id: id, value: asset.path, disabled: reason ? true : null });
      box.checked = !reason && (preselected.indexOf(asset.path) !== -1 || waiting.length === 1);
      boxes.push(box);
      return h("div", { class: "check" }, [
        box,
        h("label", { for: id }, [h("span", { class: "check__name", text: PF.screenTitle(project, asset.path) }), h("span", { class: "check__file", text: asset.path })]),
        reason ? h("span", { class: "check__why", text: reason }) : null
      ]);
    })));
    return { node: node, chosen: function () { return boxes.filter(function (box) { return box.checked; }).map(function (box) { return box.value; }); }, boxes: boxes };
  }

  function approve(project, preselected) {
    const pending = languagePending(project);
    const list = assetChecklist(project, preselected || [], function (asset) {
      if (asset.comments && asset.comments.open) return tn("approve.blockOpen", asset.comments.open);
      if (pending && asset.path !== "system.html") return t("approve.blockLanguage");
      return null;
    });
    const words = wordsField(t("approve.words"), t("approve.wordsHint"));
    let go = null;
    const count = function () { go.querySelector(".ctl__text").textContent = tn("approve.go", list.chosen().length); go.disabled = !list.chosen().length; };
    const box = PF.dialog({
      title: t("approve.title"),
      body: [h("p", { class: "prose", text: t("approve.lead") }), list.node, words.node],
      submit: function () { submit(); },
      actions: function (close) {
        go = PF.button({ label: "", kind: "primary", onClick: submit });
        return [PF.button({ label: t("action.cancel"), onClick: close }), go];
      }
    });
    list.boxes.forEach(function (item) { item.addEventListener("change", count); });
    count();
    function submit() {
      const assets = list.chosen();
      if (!assets.length) return;
      go.disabled = true;
      PF.send("decision", { project: project.path, decision: "approved", assets: assets, words: words.field.value.trim() }).then(function (result) {
        if (!result) { go.disabled = false; return; }
        box.close();
        const refused = Object.keys(result.refused || {});
        if (refused.length) {
          PF.dialog({
            title: t("approve.partTitle"),
            body: h("ul", { class: "reasons" }, refused.map(function (asset) { return h("li", { text: asset + ": " + result.refused[asset].join(" ") }); })),
            actions: function (close) { return PF.button({ label: t("action.close"), onClick: close }); }
          });
        }
        PF.toast(tn("approve.done", (result.approved || []).length), "ok");
      });
    }
  }

  function requestChanges(project, preselected, openNotes) {
    const list = assetChecklist(project, preselected || []);
    const words = wordsField(t("revise.words"), t("revise.wordsHint"));
    const box = PF.dialog({
      title: t("revise.title"),
      body: [
        h("p", { class: "prose", text: t("revise.lead") }),
        openNotes ? h("p", { class: "prose prose--you", text: tn("revise.notes", openNotes) }) : null,
        list.node,
        words.node
      ],
      submit: function () { submit(); },
      actions: function (close) {
        return [PF.button({ label: t("action.cancel"), onClick: close }), PF.button({ label: t("revise.go"), kind: "primary", onClick: submit })];
      }
    });
    function submit() {
      const assets = list.chosen();
      const said = words.field.value.trim();
      if (!assets.length) return;
      if (!said && !openNotes) { words.field.focus(); words.field.setAttribute("aria-invalid", "true"); return; }
      PF.send("decision", { project: project.path, decision: "changes-requested", assets: assets, words: said }).then(function (result) {
        if (!result) return;
        box.close();
        PF.toast(t("revise.done"), "ok");
      });
    }
    win.setTimeout(function () { words.field.focus(); }, 0);
  }

  function confirmStop(project, stop, chosen) {
    const words = wordsField(t("stop.words"), t("stop.wordsHint"));
    const box = PF.dialog({
      title: stop === "brief" ? t("brief.confirmTitle") : t("direction.title", { name: chosen }),
      body: [h("p", { class: "prose", text: stop === "brief" ? t("brief.confirmLead") : t("direction.lead", { name: chosen }) }), words.node],
      submit: function () { submit(); },
      actions: function (close) {
        return [PF.button({ label: t("action.cancel"), onClick: close }), PF.button({ label: stop === "brief" ? t("brief.confirm") : t("direction.go", { name: chosen }), kind: "primary", onClick: submit })];
      }
    });
    function submit() {
      PF.send("stop", { project: project.path, stop: stop, chosen: chosen || null, words: words.field.value.trim() }).then(function (result) {
        if (!result) return;
        box.close();
        PF.toast(stop === "brief" ? t("brief.confirmed") : t("direction.done", { name: chosen }), "ok");
      });
    }
  }

  // ---- brief.md, read as a page ---------------------------------------------

  function inline(text) {
    const out = [];
    const pattern = /(\*\*([^*]+)\*\*)|(`([^`]+)`)|(\[([^\]]+)\]\((https?:\/\/[^\s)]+)\))|(\*([^*\s][^*]*)\*)|(\b_([^_\s][^_]*)_\b)/g;
    let last = 0;
    let match = pattern.exec(text);
    while (match) {
      if (match.index > last) out.push(text.slice(last, match.index));
      if (match[1]) out.push(h("strong", { text: match[2] }));
      else if (match[3]) out.push(h("code", { text: match[4] }));
      else if (match[5]) out.push(h("a", { href: match[7], target: "_blank", rel: "noopener noreferrer", text: match[6] }));
      else out.push(h("em", { text: match[9] || match[11] }));
      last = pattern.lastIndex;
      match = pattern.exec(text);
    }
    if (last < text.length) out.push(text.slice(last));
    return out;
  }

  function markdown(text) {
    const out = [];
    // Comments in brief.md are notes to whoever writes it, not part of what the reader confirms.
    const lines = String(text || "").replace(/\r\n?/g, "\n").replace(/<!--[\s\S]*?-->/g, "").split("\n");
    let paragraph = [];
    let list = null;
    let quote = [];
    let fence = null;
    const flush = function () {
      if (paragraph.length) out.push(h("p", {}, inline(paragraph.join(" "))));
      if (quote.length) out.push(h("blockquote", {}, h("p", {}, inline(quote.join(" ")))));
      paragraph = [];
      quote = [];
      list = null;
    };
    lines.forEach(function (line) {
      if (fence !== null) {
        if (/^\s*```/.test(line)) { out.push(h("pre", {}, h("code", { text: fence.join("\n") }))); fence = null; }
        else fence.push(line);
        return;
      }
      const heading = /^(#{1,6})\s+(.*)$/.exec(line);
      const item = /^\s*(?:[-*+]|\d+[.)])\s+(.*)$/.exec(line);
      if (/^\s*```/.test(line)) { flush(); fence = []; }
      else if (!line.trim()) flush();
      else if (line.trim() === "_Not written yet._") { flush(); out.push(h("p", { class: "unwritten", text: t("brief.unwritten") })); }
      else if (heading) { flush(); out.push(h("h" + Math.min(6, heading[1].length + 2), {}, inline(heading[2]))); }
      else if (item) {
        if (paragraph.length || quote.length) flush();
        if (!list) { list = h(/^\s*\d/.test(line) ? "ol" : "ul", {}); out.push(list); }
        list.appendChild(h("li", {}, inline(item[1])));
      } else if (/^\s*>/.test(line)) { if (paragraph.length || list) flush(); quote.push(line.replace(/^\s*>\s?/, "")); }
      else { if (quote.length || list) flush(); paragraph.push(line.trim()); }
    });
    if (fence !== null) out.push(h("pre", {}, h("code", { text: fence.join("\n") })));
    flush();
    return out;
  }

  // ---- history ---------------------------------------------------------------

  function eventLine(project, event) {
    const how = event.via === "workbench" ? t("event.viaWorkbench") : "";
    const text = String(event.text || "");
    if (event.type === "stop") {
      const direction = /^direction(?: \(([^)]+)\))?:\s*(.*)$/.exec(text);
      if (direction) return [t("event.direction", { name: direction[1] || "" }) + how, direction[2]];
      return [t("event.brief") + how, text.replace(/^brief:\s*/, "")];
    }
    if (event.type === "submitted") return [t("event.submitted", { round: event.round }), text];
    if (event.type === "approved") return [t("event.approved", { name: PF.screenTitle(project, event.asset || "") }) + how, text];
    if (event.type === "changes-requested") return [t("event.changes") + how, text];
    return [PF.has("event." + event.type) ? t("event." + event.type) : PF.humanize(event.type), text];
  }

  // ---- one project -----------------------------------------------------------

  function section(id, title, count, body) {
    return h("section", { class: "block", id: "sec-" + id, "data-section": id, "aria-labelledby": "sec-" + id + "-title" }, [
      h("h2", { class: "block__title", id: "sec-" + id + "-title" }, [title, count ? h("span", { class: "block__count", text: String(count) }) : null]),
      h("div", { class: "block__body" }, body)
    ]);
  }

  function roundSection(project, detail) {
    const round = detail.latestRound;
    if (!round) return section("round", t("round.title"), null, h("p", { class: "quiet", text: t("round.none") }));
    const decisions = Object.keys(round.decisions || {}).map(function (asset) {
      const decision = round.decisions[asset];
      return h("li", {}, [
        PF.tag(decision.status === "approved" ? "ok" : "agent", decision.status === "approved" ? t("status.approved") : t("status.changesRequested")),
        h("span", { class: "decided__name", text: PF.screenTitle(project, asset) }),
        decision.words ? h("span", { class: "decided__words", text: decision.words }) : null
      ]);
    });
    return section("round", t("round.number", { n: round.n }), null, [
      h("p", { class: "round__when", text: t("round.when", { when: PF.ago(round.submittedAt), files: (round.assets || []).map(function (asset) { return PF.screenTitle(project, asset); }).join(t("list.comma")) }), title: PF.clock(round.submittedAt) }),
      h("div", { class: "round__note" }, [h("h3", { class: "label", text: t("round.note") }), paragraphs(round.note, "prose")]),
      (round.questions || []).length ? h("div", { class: "round__ask" }, [
        h("h3", { class: "label", text: t("round.questions") }),
        h("ul", { class: "asks" }, round.questions.map(function (question) { return h("li", { text: question }); }))
      ]) : null,
      decisions.length ? h("ul", { class: "decided" }, decisions) : null,
      h("div", { class: "round__changes" }, [h("h3", { class: "label", text: t("changes.title") }), changesBlock(project, round, null)])
    ]);
  }

  function screenTile(project, relative, title, states, retired) {
    const asset = PF.assetFor(project, relative);
    const standing = PF.assetStanding(asset);
    const open = asset && asset.comments ? asset.comments.open : 0;
    return h("article", { class: "tile" + (retired ? " tile--retired" : "") }, [
      h("a", { class: "tile__link", href: PF.reviewHref(project, relative), "aria-label": title }, [
        h("span", { class: "thumb" }, h("iframe", { src: PF.api.url(project.prefix + relative), loading: "lazy", tabindex: "-1", "aria-hidden": "true", title: "" }))
      ]),
      h("div", { class: "tile__body" }, [
        h("h3", { class: "tile__name", text: title }),
        h("div", { class: "tile__meta" }, [
          standing ? PF.tag(standing.kind, standing.text) : null,
          retired ? PF.tag("plain", t("screen.retired")) : null,
          states ? h("span", { class: "tile__states", text: tn("count.states", states) }) : null,
          open ? PF.tag("you", tn("count.openComments", open)) : null
        ])
      ])
    ]);
  }

  function screensSection(project) {
    const listed = project.screens.slice().sort(function (a, b) { return Number(a.retired) - Number(b.retired); });
    const pages = listed.map(function (screen) { return screen.page; });
    const tiles = project.assets.filter(function (asset) { return pages.indexOf(asset.path) === -1; }).map(function (asset) {
      return screenTile(project, asset.path, PF.screenTitle(project, asset.path), 0, false);
    }).concat(listed.filter(function (screen) { return screen.exists; }).map(function (screen) {
      return screenTile(project, screen.page, screen.title || screen.id, screen.states.filter(function (state) { return !state.missing; }).length, screen.retired);
    }));
    if (!tiles.length) return null;
    return section("screens", t("screens.title"), tiles.length, h("div", { class: "tiles" }, tiles));
  }

  function flowsSection(project) {
    if (!project.flows.length) return null;
    return section("flows", t("flows.title"), project.flows.length, project.flows.map(function (flow) {
      const first = flow.steps[0];
      const firstScreen = first ? project.screens.find(function (screen) { return screen.id === first.screen; }) : null;
      return h("article", { class: "flow" }, [
        h("header", { class: "flow__head" }, [
          h("h3", { class: "flow__name", text: flow.title }),
          firstScreen ? PF.button({ label: t("flows.walk"), icon: "flow", href: PF.reviewHref(project, firstScreen.page, { flow: flow.id, step: 1, state: first.state }) }) : null
        ]),
        h("ol", { class: "flow__steps" }, flow.steps.map(function (step, index) {
          const screen = project.screens.find(function (item) { return item.id === step.screen; });
          const label = [h("span", { class: "flow__screen", text: screen ? (screen.title || screen.id) : step.screen }), step.state ? h("span", { class: "flow__state", text: PF.stateLabel(screen, step.state) }) : null];
          return h("li", { class: "flow__step" }, [
            h("span", { class: "flow__n", text: String(index + 1) }),
            screen ? h("a", { class: "flow__what", href: PF.reviewHref(project, screen.page, { flow: flow.id, step: index + 1, state: step.state }) }, label) : h("span", { class: "flow__what" }, label),
            step.note ? h("span", { class: "flow__note", text: step.note }) : null
          ]);
        }))
      ]);
    }));
  }

  function composer(project, context, onDone) {
    const field = h("textarea", { class: "field", rows: "3", placeholder: t("note.placeholder"), "aria-label": t("note.text") });
    const add = PF.button({ label: t("note.add"), onClick: submit });
    function submit() {
      const text = field.value.trim();
      if (!text) { field.focus(); return; }
      add.disabled = true;
      PF.send("comment", Object.assign({ project: project.path, text: text }, typeof context === "function" ? context() : context)).then(function (result) {
        add.disabled = false;
        if (!result) return;
        // The view may have been redrawn while the comment was on its way, so clear whichever box is on the page now.
        const shown = doc.contains(field) ? field : doc.querySelector(".composer .field");
        field.value = "";
        if (shown) shown.value = "";
        if (onDone) onDone(result);
      });
    }
    field.addEventListener("keydown", function (event) {
      if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) { event.preventDefault(); submit(); }
    });
    return { node: h("div", { class: "composer" }, [field, h("div", { class: "composer__foot" }, [h("span", { class: "composer__hint", text: t("note.sendHint") }), add])]), field: field };
  }

  function notesSection(view, project, detail) {
    const items = detail.items || [];
    if (view.filter === null) view.filter = firstFilter(items);
    const shown = filterNotes(items, view.filter).slice().reverse();
    const body = [];
    if (PF.api.writable()) body.push(composer(project, {}, function () { view.filter = "open"; view.draw(); }).node);
    if (items.length) {
      body.push(h("div", { class: "notes__bar" }, noteFilter(items, view.filter, function (value) { view.filter = value; view.draw(); })));
      body.push(shown.length ? h("div", { class: "notes" }, shown.map(function (item) { return noteCard(project, item); })) : h("p", { class: "quiet", text: t("notes.noneHere") }));
    } else {
      body.push(h("p", { class: "quiet", text: t("notes.none") }));
    }
    const counts = noteCounts(items);
    return section("notes", t("notes.title"), counts.open + counts.answered || null, body);
  }

  function briefSection(project, detail) {
    const brief = detail.brief || { state: "missing" };
    if (brief.state === "missing" && !project.stops) return null;
    const confirmed = project.stops && project.stops.brief;
    const body = [];
    if (confirmed) body.push(h("p", { class: "brief__said" }, [PF.tag("ok", t("stop.confirmed")), h("span", { text: confirmed })]));
    else if (brief.state === "written" && project.stop === "brief") {
      body.push(h("div", { class: "brief__ask" }, [
        h("p", { class: "prose", text: t("brief.ask") }),
        PF.api.writable() ? PF.button({ label: t("brief.confirm"), kind: "primary", onClick: function () { confirmStop(project, "brief"); } }) : null
      ]));
    } else if (brief.state === "unwritten") body.push(h("p", { class: "quiet", text: tn("brief.sectionsLeft", (brief.unwritten || []).length) }));
    body.push(brief.text ? h("div", { class: "doc" }, markdown(brief.text)) : h("p", { class: "quiet", text: t("brief.missing") }));
    return section("brief", t("brief.title"), null, body);
  }

  function historySection(view, project, detail) {
    const events = (detail.events || []).slice().reverse();
    if (!events.length) return null;
    const shown = view.allHistory ? events : events.slice(0, 12);
    return section("history", t("history.title"), null, [
      h("ol", { class: "history" }, shown.map(function (event) {
        const line = eventLine(project, event);
        return h("li", { class: "history__item" }, [
          h("time", { class: "history__when", datetime: event.at, text: PF.clock(event.at) }),
          h("span", { class: "history__what", text: line[0] }),
          line[1] ? h("span", { class: "history__text", text: line[1] }) : null
        ]);
      })),
      events.length > shown.length ? PF.button({ label: t("history.all", { n: events.length }), kind: "quiet", onClick: function () { view.allHistory = true; view.draw(); } }) : null
    ]);
  }

  PF.views.project = {
    mount: function (root, route) {
      this.root = root;
      this.route = route;
      this.filter = null;
      this.allHistory = false;
      this.signature = "";
      this.wanted = route.query.get("at");
      this.draw();
    },
    update: function (route) {
      if (route.path !== this.route.path) { this.filter = null; this.allHistory = false; this.signature = ""; this.wanted = route.query.get("at"); }
      this.route = route;
      this.draw();
    },
    refresh: function () {
      const detail = PF.data.details[this.route.path];
      if (JSON.stringify([detail, PF.projectAt(this.route.path), PF.data.live]) === this.signature) return;
      this.draw();
    },
    // A redraw replaces the comment box; what was being typed in it is carried over.
    typed: function () {
      const field = this.root.querySelector(".composer .field");
      return field ? { text: field.value, focused: doc.activeElement === field, at: field.selectionStart } : null;
    },
    unmount: function () {},
    draw: function () {
      const view = this;
      const project = PF.projectAt(this.route.path);
      if (!project) {
        this.root.replaceChildren(topBar([{ label: this.route.path }]), h("main", { class: "page", id: "main" }, h("div", { class: "page__in" }, h("div", { class: "blank" }, [
          h("p", { class: "blank__title", text: t("project.gone") }), PF.button({ label: t("action.home"), href: "#/" })
        ]))));
        return;
      }
      const detail = PF.data.details[project.path];
      if (!detail) {
        PF.loadProject(project.path).then(function () { view.draw(); }, function () {});
        this.root.replaceChildren(topBar([{ label: project.name }]), h("main", { class: "page", id: "main" }, h("div", { class: "page__in" }, h("p", { class: "quiet", text: t("loading") }))));
        return;
      }
      this.signature = JSON.stringify([detail, project, PF.data.live]);
      const typed = this.typed();
      const turn = PF.turnOf(project);
      const problems = (project.problems || []).concat(project.stopErrors || []);
      const parts = [
        roundSection(project, detail), screensSection(project), flowsSection(project),
        notesSection(this, project, detail), briefSection(project, detail), historySection(this, project, detail)
      ].filter(Boolean);
      const jump = function (id) {
        const target = view.root.querySelector("#sec-" + id);
        if (target) target.scrollIntoView({ block: "start" });
      };
      const toc = h("nav", { class: "toc", "aria-label": t("project.sections") }, parts.map(function (part) {
        const id = part.getAttribute("data-section");
        const heading = part.querySelector(".block__title");
        return h("button", { type: "button", class: "toc__item", onclick: function () { jump(id); } }, Array.prototype.map.call(heading.childNodes, function (node) { return node.cloneNode(true); }));
      }));
      const what = [t("kind." + (project.kind || "app")), project.platform ? PF.named("platform", project.platform) : null, t("rigor." + project.rigor + ".long")].filter(Boolean).join(t("list.comma"));
      const scroller = this.root.querySelector(".page");
      const scroll = scroller ? scroller.scrollTop : 0;
      this.root.replaceChildren(
        topBar([{ label: project.name }]),
        h("main", { class: "page", id: "main" }, h("div", { class: "page__in page__in--wide" }, [
          h("div", { class: "hero" }, [
            h("div", { class: "hero__text" }, [
              h("h1", { class: "hero__name", text: project.name }),
              h("p", { class: "hero__what", text: what }),
              h("p", { class: "hero__turn", "data-who": turn.who, text: turn.text })
            ]),
            turn.who === "you" ? PF.button({ label: turn.action, kind: "primary", href: turn.href.indexOf("?at=") !== -1 ? null : turn.href, onClick: function () { jump("brief"); } }) : null
          ]),
          track(project, false),
          problems.length ? h("div", { class: "alert", role: "note" }, [
            h("p", { class: "alert__title", text: t("project.problems") }),
            h("ul", {}, problems.map(function (message) { return h("li", { text: message }); }))
          ]) : null,
          h("div", { class: "cols" }, [toc, h("div", { class: "cols__main" }, parts)])
        ]))
      );
      const page = this.root.querySelector(".page");
      const field = this.root.querySelector(".composer .field");
      if (typed && field && typed.text) {
        field.value = typed.text;
        if (typed.focused) { field.focus({ preventScroll: true }); field.setSelectionRange(typed.at, typed.at); }
      }
      if (this.wanted) {
        jump(this.wanted);
        this.wanted = null;
      } else {
        page.scrollTop = scroll;
      }
    }
  };

  Object.assign(PF, {
    topBar: topBar, track: track, changesBlock: changesBlock, noteCard: noteCard, noteCounts: noteCounts, filterNotes: filterNotes,
    noteFilter: noteFilter, firstFilter: firstFilter, composer: composer, pinNumber: pinNumber, paragraphs: paragraphs,
    decide: { approve: approve, requestChanges: requestChanges, confirmStop: confirmStop, languagePending: languagePending }
  });
})(window, document);
