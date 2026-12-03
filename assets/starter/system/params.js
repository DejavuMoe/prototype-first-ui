/*
 * Review parameters for prototypes and previews.
 *
 *   ?theme=light|dark|system   ?density=compact|default|comfortable
 *   ?platform=web|desktop|ios|android
 *   ?state=<id of a [data-state-view]>       one state of a surface
 *   ?variant=<id of a [data-variant-view]>   one direction of an exploration
 *   ?data=<name listed in <html data-fixtures="demo worst empty ...">>
 *   ?motion=full|slow|reduce                 slow plays CSS and Web Animations
 *                                            at quarter speed; reduce applies
 *                                            the reduced-motion styles
 *
 * Applies them as attributes on <html> and shows the matching views, so every
 * state, variant and data set has a stable URL for screenshots and DOM capture.
 * Switching is instant on purpose: review chrome never animates the thing under
 * review. Attributes the page declares itself (for example data-platform="ios")
 * stay in effect until a parameter overrides them. Prototype-only: production
 * code must not import it.
 */
(function installReviewParameters(doc, win) {
  "use strict";

  var ID = /^[a-z0-9][a-z0-9-]{0,39}$/;
  var RULES = {
    theme: /^(light|dark|system)$/,
    density: /^(compact|default|comfortable)$/,
    platform: /^(web|desktop|ios|android)$/,
    motion: /^(full|slow|reduce)$/,
    state: ID,
    variant: ID,
    data: ID
  };
  var NEUTRAL = { theme: "system", density: "default", platform: "web", motion: "full" };
  var ATTRIBUTES = ["theme", "density", "platform", "motion"];
  var VIEWS = { state: "data-state-view", variant: "data-variant-view" };
  var SLOW_RATE = 0.25;
  var root = doc.documentElement;
  var declared = {};
  var current = {};
  var slowTimer = null;

  ATTRIBUTES.forEach(function remember(key) {
    var value = root.getAttribute("data-" + key);
    if (value && RULES[key].test(value)) declared[key] = value;
  });

  function readUrl() {
    var params = new URLSearchParams(win.location.search);
    Object.keys(RULES).forEach(function readKey(key) {
      var value = params.get(key);
      if (value && RULES[key].test(value)) current[key] = value;
    });
  }

  function effective(key) {
    return current[key] || declared[key] || NEUTRAL[key];
  }

  function setAttribute(key) {
    var value = effective(key);
    if (value === NEUTRAL[key]) root.removeAttribute("data-" + key);
    else root.setAttribute("data-" + key, value);
  }

  function viewsOf(key) {
    return Array.prototype.slice.call(doc.querySelectorAll("[" + VIEWS[key] + "]"));
  }

  function namesOf(key) {
    var names = [];
    viewsOf(key).forEach(function collect(view) {
      var name = view.getAttribute(VIEWS[key]);
      if (names.indexOf(name) === -1) names.push(name);
    });
    return names;
  }

  // State views may repeat inside each variant, so the fallback to the first
  // view is decided per enclosing variant rather than once per document.
  function showViews(key) {
    var attribute = VIEWS[key];
    var groups = [];
    viewsOf(key).forEach(function assign(view) {
      var scope = key === "state" && view.parentElement ? view.parentElement.closest("[data-variant-view]") : null;
      var group = null;
      groups.forEach(function find(item) { if (item.scope === scope) group = item; });
      if (!group) { group = { scope: scope, views: [] }; groups.push(group); }
      group.views.push(view);
    });
    groups.forEach(function apply(group) {
      var wanted = current[key] || group.views[0].getAttribute(attribute);
      var found = group.views.some(function matches(view) { return view.getAttribute(attribute) === wanted; });
      group.views.forEach(function toggle(view, index) {
        view.hidden = found ? view.getAttribute(attribute) !== wanted : index !== 0;
      });
    });
  }

  function fixtureSets() {
    return (root.getAttribute("data-fixtures") || "").split(/\s+/).filter(function valid(name) { return ID.test(name); });
  }

  function effectiveData() {
    var sets = fixtureSets();
    if (!sets.length) return null;
    return sets.indexOf(current.data) !== -1 ? current.data : sets[0];
  }

  function setRate(rate) {
    if (typeof doc.getAnimations !== "function") return;
    doc.getAnimations().forEach(function pace(animation) {
      if (animation.playbackRate !== rate) animation.playbackRate = rate;
    });
  }

  // Animations start at any time, so slow motion keeps re-applying the rate
  // while it is on. Motion driven frame by frame from script is not affected.
  function paceMotion() {
    var slow = effective("motion") === "slow";
    if (slow && slowTimer === null) {
      slowTimer = win.setInterval(function tick() { setRate(SLOW_RATE); }, 16);
    } else if (!slow && slowTimer !== null) {
      win.clearInterval(slowTimer);
      slowTimer = null;
      setRate(1);
    }
  }

  function writeUrl() {
    var url = new URL(win.location.href);
    Object.keys(RULES).forEach(function writeKey(key) {
      var value = current[key];
      var fallback = ATTRIBUTES.indexOf(key) === -1 ? undefined : (declared[key] || NEUTRAL[key]);
      if (value && value !== fallback) url.searchParams.set(key, value);
      else url.searchParams.delete(key);
    });
    win.history.replaceState(null, "", url.toString());
  }

  function values() {
    var detail = {};
    ATTRIBUTES.forEach(function report(key) { detail[key] = effective(key); });
    detail.state = current.state || null;
    detail.variant = current.variant || null;
    detail.data = effectiveData();
    return detail;
  }

  function apply(next, options) {
    Object.keys(next || {}).forEach(function merge(key) {
      if (!RULES[key]) return;
      if (next[key] === null || next[key] === undefined) delete current[key];
      else if (RULES[key].test(next[key])) current[key] = next[key];
    });
    ATTRIBUTES.forEach(setAttribute);
    var data = effectiveData();
    if (data) root.setAttribute("data-fixture", data);
    else root.removeAttribute("data-fixture");
    showViews("variant");
    showViews("state");
    paceMotion();
    if (options && options.updateUrl) writeUrl();
    doc.dispatchEvent(new CustomEvent("pfui:params", { detail: values() }));
  }

  readUrl();
  ATTRIBUTES.forEach(setAttribute);
  win.pfuiParams = {
    get: values,
    apply: apply,
    states: function states() { return namesOf("state"); },
    variants: function variants() { return namesOf("variant"); },
    fixtures: fixtureSets
  };
  if (doc.readyState === "loading") doc.addEventListener("DOMContentLoaded", function ready() { apply(); });
  else apply();
})(document, window);
