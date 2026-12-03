# Component recipes

Starting points for the components that come up most, written against the web
platform with no framework or library. Read the one you need; do not read the
file top to bottom. Decide whether the thing should animate at all in
[motion](motion.md) first, and how it should behave in
[interaction](interaction.md); these recipes only supply the mechanics.

## How to use a recipe

1. **The project's own component wins.** If the project has a dialog, drawer,
   toast or menu, use it and apply only the values here (curve, duration,
   origin, reduced form). Never add a second implementation beside it.
2. **Then the platform.** `<dialog>`, `popover`, `<details>` and scroll snapping
   already handle focus, dismissal and the top layer. A recipe that uses one is
   shorter and more correct than a hand-built `<div>`.
3. **Then a maintained headless component**, when the project's stack has one
   and the platform element cannot do the job.
4. **Hand-build only what nothing covers**, and say so in the handoff.

Tokens are the starter's: `--easing-out`, `--easing-in-out`,
`--easing-standard`, `--easing-sheet`, `--duration-fast|base|slow|sheet`. Use
the project's own motion tokens when it has them; never define a parallel set.

Newer platform features below are marked **enhancement**: the component must
work, without the animation if need be, where they are missing. Check the
project's browser support before depending on one.

### The same recipe in a framework

The recipes key styles off attributes, so they port directly.

| Recipe mechanism | In a component framework |
|---|---|
| A state attribute (`[data-open]`, `[open]`, `:popover-open`) | The component's state attribute or class |
| `@starting-style` entrance | The same CSS, or the library's enter state |
| Exit before removal | The framework's presence or transition primitive; keep the element until `transitionend` |
| Writing `style.transform` during a drag | A ref and direct style write, or the motion library's value type; never component state per move event |
| FLIP for siblings that reflow | The library's layout animation |
| `element.animate()` | The same call, or the library's imperative API |
| A keyed re-mount to replay | A changed `key` |

Use a motion library only when the project already has one or the recipe needs
what the platform lacks (velocity-carrying springs across many elements, shared
element transitions). The values stay the same.

## Press

```css
.pressable { transition: transform var(--duration-fast) var(--easing-out); }
.pressable:active { transform: scale(0.97); }
```

`scale()` takes the label and icon with it, which is what reads as a physical
press. `:active` is a real press on touch, so it needs no hover gate. Keep the
scale between 0.95 and 0.98; disabled and busy controls do not scale.

## Menu, dropdown, popover

```html
<button popovertarget="actions" id="actions-trigger">Actions</button>
<div id="actions" popover class="popover" role="menu">…</div>
```

```css
.popover {
  transform-origin: var(--origin, top center);
  opacity: 0;
  transform: scale(0.96);
  transition:
    opacity var(--duration-base) var(--easing-out),
    transform var(--duration-base) var(--easing-out),
    display var(--duration-base),
    overlay var(--duration-base);
  transition-behavior: allow-discrete;   /* separate line: an unknown keyword would void the whole shorthand */
}
.popover:popover-open {
  opacity: 1;
  transform: scale(1);
  @starting-style { opacity: 0; transform: scale(0.96); }
}
.popover[data-instant] { transition: none; }
```

```js
// Keyboard and assistive activation report detail 0: open instantly for them.
trigger.addEventListener("click", (event) => popover.toggleAttribute("data-instant", event.detail === 0));
```

Set `--origin` to the side of the panel that faces the trigger (`top left` for
a menu hanging under the start of its button, `bottom center` for one above),
from the placement your positioning code already knows.
The origin is the point: the panel should look like it came out of the thing
that was pressed. `popover` gives light dismiss, Escape and the top layer;
arrow-key movement inside a menu is still yours to add. Position it with the
project's positioning utility, or with CSS anchor positioning as an
**enhancement**. `@starting-style` and `allow-discrete` are **enhancements**:
without them the panel simply appears.

## Select

Use when the open list must be drawn by the design and `appearance:
base-select` is outside the support policy. A button opens a popover that
holds a listbox; a hidden input carries the value into the form. On a phone,
prefer the native `<select>` and its system picker.

```html
<span id="region-label">Region</span>
<button type="button" class="select" id="region" popovertarget="region-list"
        aria-haspopup="listbox" aria-expanded="false" aria-labelledby="region-label region">Europe</button>
<input type="hidden" name="region" value="eu">
<ul id="region-list" class="popover listbox" popover role="listbox" tabindex="-1" aria-labelledby="region-label">
  <li role="option" id="region-ap" data-value="ap">Asia Pacific</li>
  <li role="option" id="region-eu" data-value="eu" aria-selected="true">Europe</li>
  <li role="option" id="region-na" data-value="na">North America</li>
</ul>
```

```css
.listbox { margin: 0; padding: var(--space-1); list-style: none; min-width: anchor-size(width); }
.listbox [role="option"] { padding: var(--space-2) var(--space-3); border-radius: var(--radius-sm); cursor: default; }
.listbox [role="option"].is-active { background: var(--color-bg-subtle); }
.listbox [role="option"][aria-selected="true"] { font-weight: var(--font-weight-semibold); }
.listbox:focus-visible { outline: none; } /* the active option shows where focus is */
```

```js
const button = document.getElementById("region");
const list = document.getElementById("region-list");
const field = button.nextElementSibling;
const options = [...list.querySelectorAll('[role="option"]')];
let active = 0;
let typed = "";
let typedAt = 0;

function mark(index) {
  active = (index + options.length) % options.length;
  options.forEach((option, i) => option.classList.toggle("is-active", i === active));
  list.setAttribute("aria-activedescendant", options[active].id);
  options[active].scrollIntoView({ block: "nearest" });
}
function choose(option) {
  options.forEach((other) => other.setAttribute("aria-selected", String(other === option)));
  button.textContent = option.textContent;
  field.value = option.dataset.value;
  field.dispatchEvent(new Event("change", { bubbles: true }));
  list.hidePopover();
}
list.addEventListener("toggle", (event) => {
  const open = event.newState === "open";
  button.setAttribute("aria-expanded", String(open));
  if (open) { mark(Math.max(0, options.findIndex((o) => o.getAttribute("aria-selected") === "true"))); list.focus(); }
  else button.focus();
});
list.addEventListener("click", (event) => { const option = event.target.closest('[role="option"]'); if (option) choose(option); });
list.addEventListener("pointermove", (event) => { const option = event.target.closest('[role="option"]'); if (option) mark(options.indexOf(option)); });
list.addEventListener("keydown", (event) => {
  if (event.key === "ArrowDown") mark(active + 1);
  else if (event.key === "ArrowUp") mark(active - 1);
  else if (event.key === "Home") mark(0);
  else if (event.key === "End") mark(options.length - 1);
  else if (event.key === "Enter" || event.key === " ") choose(options[active]);
  else if (event.key === "Tab") { choose(options[active]); return; }
  else if (event.key.length === 1) {
    typed = event.timeStamp - typedAt > 600 ? event.key : typed + event.key;
    typedAt = event.timeStamp;
    const hit = options.findIndex((o) => o.textContent.trim().toLowerCase().startsWith(typed.toLowerCase()));
    if (hit >= 0) mark(hit);
    return;
  } else return;
  event.preventDefault();
});
button.addEventListener("keydown", (event) => {
  if (event.key === "ArrowDown" || event.key === "ArrowUp") { event.preventDefault(); list.showPopover(); }
});
```

Place and animate the popover as in [Menu](#menu-dropdown-popover): it opens
from the button, and opens instantly when the keyboard opened it. Escape and a
click outside already close a popover. Selection follows Enter, Space, Tab or a
click, not the arrow keys, so browsing never changes the value. A long list
gets a filter field above it; past a few hundred options use a combobox.

## Tooltip

Same shape as a popover, faster, with the detail most miss.

```css
.tooltip { transition: opacity 125ms var(--easing-out), transform 125ms var(--easing-out); transform-origin: var(--origin, bottom center); }
.tooltip:not([data-open]) { opacity: 0; transform: scale(0.97); }
.tooltip[data-instant] { transition-duration: 0ms; }
```

```js
// One shared clock for a group: after any tooltip was open, the next opens at once.
let lastClosed = -Infinity;
function show(tip) {
  const warm = performance.now() - lastClosed < 400;
  tip.toggleAttribute("data-instant", warm);
  clearTimeout(tip.timer);
  tip.timer = setTimeout(() => tip.setAttribute("data-open", ""), warm ? 0 : 500);
}
function hide(tip) {
  clearTimeout(tip.timer);
  if (tip.hasAttribute("data-open")) lastClosed = performance.now();
  tip.removeAttribute("data-open");
}
```

Show on focus as well as hover, hide on Escape, and never put content in a
tooltip that the user needs in order to proceed.

## Dialog

```html
<dialog class="dialog" aria-labelledby="t"><h2 id="t">…</h2>…</dialog>
```

```css
.dialog, .dialog::backdrop {
  opacity: 0;
  transition:
    opacity var(--duration-base) var(--easing-out),
    transform var(--duration-base) var(--easing-out),
    display var(--duration-base),
    overlay var(--duration-base);
  transition-behavior: allow-discrete;   /* separate line: an unknown keyword would void the whole shorthand */
}
.dialog { transform: scale(0.96); }           /* centred: not anchored to a trigger */
.dialog[open], .dialog[open]::backdrop {
  opacity: 1;
  @starting-style { opacity: 0; }
}
.dialog[open] {
  transform: scale(1);
  @starting-style { transform: scale(0.96); }
}
```

Open with `showModal()`: focus moves in, the page behind is inert, Escape
closes and focus returns to the opener. Panel and backdrop share one timing so
they read as one surface.

## Sheet and drawer

The resting animation is CSS; the gesture is the track and release split from
[interaction](interaction.md#direct-manipulation-drag-swipe-sheets).

```css
.sheet { transform: translateY(100%); transition: transform var(--duration-sheet) var(--easing-sheet); }
.sheet[data-open] { transform: translateY(0); }
.sheet[data-dragging] { transition: none; }   /* the sheet is the finger */
.scrim { opacity: calc(1 - var(--progress, 1)); }
.sheet__handle { touch-action: none; }
```

```js
function dragToDismiss(sheet, handle, scrim, onDismiss) {
  let startY = 0, offset = 0, samples = [];
  handle.addEventListener("pointerdown", (event) => {
    if (sheet.hasAttribute("data-dragging")) return;          // ignore a second finger
    handle.setPointerCapture(event.pointerId);                 // keep tracking outside the handle
    startY = event.clientY - currentOffset(sheet);             // respects a sheet caught mid-flight
    samples = [{ y: event.clientY, t: event.timeStamp }];
    sheet.setAttribute("data-dragging", "");
  });
  handle.addEventListener("pointermove", (event) => {
    if (!sheet.hasAttribute("data-dragging")) return;
    const raw = event.clientY - startY;
    offset = raw >= 0 ? raw : -rubberband(-raw, sheet.offsetHeight);   // resist past the top
    sheet.style.transform = `translateY(${offset}px)`;         // direct write: no state, no variable
    scrim.style.setProperty("--progress", String(Math.min(1, Math.max(0, offset / sheet.offsetHeight))));
    samples.push({ y: event.clientY, t: event.timeStamp });
    if (samples.length > 5) samples.shift();
  });
  const release = () => {
    if (!sheet.hasAttribute("data-dragging")) return;
    sheet.removeAttribute("data-dragging");
    const first = samples[0], last = samples[samples.length - 1];
    const velocity = last.t > first.t ? (last.y - first.y) / (last.t - first.t) : 0;   // px per ms
    const dismiss = offset > sheet.offsetHeight / 2 || velocity > 0.5;                 // distance or flick
    sheet.style.transform = "";
    scrim.style.removeProperty("--progress");
    if (dismiss) onDismiss(); // removes [data-open]; the CSS transition finishes the motion
  };
  handle.addEventListener("pointerup", release);
  handle.addEventListener("pointercancel", release);
}
function currentOffset(el) { return new DOMMatrixReadOnly(getComputedStyle(el).transform).m42; }
function rubberband(overshoot, dimension, constant = 0.55) {
  return (overshoot * dimension * constant) / (dimension + constant * overshoot);
}
```

This is the floor: it tracks 1:1, can be caught mid-close because it reads the
live transform, dismisses on distance or velocity and resists at the boundary.
It releases into a CSS transition, so the fling speed is not carried; when that
matters, release into the spring below. A small floating panel uses about
200ms, not the sheet timing. Scroll locking, nested scrolling, snap points and
focus trapping are why a maintained drawer component is the better choice
whenever the project has one.

A drawer that only needs to slide open and shut can be a native modal dialog
holding a two-stop scroll-snap scroller: the browser then supplies the tracking,
momentum and interruption, and the scrim's opacity follows scroll progress. See
[web platform](web-platform.md).

## Carousel

```html
<section aria-roledescription="carousel" aria-label="Featured">
  <ul class="track" tabindex="0">
    <li role="group" aria-label="1 of 4">…</li>
  </ul>
  <button type="button" data-step="-1">Previous</button>
  <button type="button" data-step="1">Next</button>
</section>
```

```css
.track { display: flex; overflow-x: auto; scroll-snap-type: x mandatory; overscroll-behavior-x: contain; }
.track > * { flex: none; scroll-snap-align: start; }
@media (prefers-reduced-motion: no-preference) { .track { scroll-behavior: smooth; } }
```

```js
track.parentElement.addEventListener("click", (event) => {
  const step = Number(event.target.closest("[data-step]")?.dataset.step);
  if (step) track.scrollBy({ left: step * track.clientWidth });
});
```

The browser's own scrolling beats a hand-built slider on every phone. Real
buttons, never auto-advance, and a control that disables while focused hands
focus to its opposite. Mark the current item with more than colour.

## Toast

```css
.toast {
  transition: opacity 400ms ease, transform 400ms ease;
  @starting-style { opacity: 0; transform: translateY(100%); }
}
.toast[data-leaving] { opacity: 0; transform: translateY(100%); }
```

- Transitions, never keyframes: toasts arrive in bursts and a keyframe restarts
  from zero when the stack shifts.
- It leaves through the edge it entered from; that is also the swipe direction.
- Slightly slower and on `ease`: a toast is ambient, not a response to a press.
- Pause the dismiss timer on hover, on focus and while the document is hidden
  (`visibilitychange`). Fill the gaps between stacked toasts so the pointer does
  not fall through and restart timers.
- Announce it in a live region that exists before the toast is inserted.
- Without `@starting-style`, add a `data-mounted` attribute on the frame after
  insertion and key the resting state off it.

## Accordion and collapse

```html
<details class="disclosure" name="faq"><summary>…</summary><div class="disclosure__body">…</div></details>
```

```css
/* No measuring: the row grows from 0fr to 1fr. */
.collapse { display: grid; grid-template-rows: 0fr; opacity: 0;
  transition: grid-template-rows var(--duration-base) var(--easing-out), opacity var(--duration-base) var(--easing-out); }
.collapse[data-open] { grid-template-rows: 1fr; opacity: 1; }
.collapse > * { overflow: hidden; min-height: 0; }
```

`<details>` gives the keyboard and semantics, and `name` makes a group
exclusive. Animating its content is an **enhancement** (`interpolate-size:
allow-keywords` with `::details-content`); the grid version above works for a
custom collapse today. This is the one layout animation the motion rules
tolerate, so keep it short: it costs layout on every frame. Height and opacity
share one timing; the content does not slide separately.

## Tabs and segmented control

```css
.tabs { position: relative; }
.tabs__indicator {
  position: absolute; inset-block: 0; inset-inline-start: 0;
  width: var(--w); transform: translateX(var(--x));
  transition: transform var(--duration-base) var(--easing-in-out), width var(--duration-base) var(--easing-in-out);
}
```

Set `--x` and `--w` from the active tab's `offsetLeft` and `offsetWidth`, and
add the transition only after first paint so the indicator does not slide in on
load. The panel content swaps instantly. The `width` transition is a deliberate
exception: one small absolutely positioned element with nothing depending on
its layout.

For text that changes colour as the indicator passes, clip instead of
interpolating colours: render the list twice, style the copy as active, and
reveal only the active tab with `clip-path: inset(0 <right> 0 <left>)`
transitioned on the same curve. Text and background then change as one element.
Hide the copy from assistive technology and from pointer events.

## Hold to confirm

```css
.hold { position: relative; }
.hold__fill { position: absolute; inset: 0; clip-path: inset(0 100% 0 0);
  transition: clip-path 200ms var(--easing-out); }              /* release: fast */
.hold:active .hold__fill { clip-path: inset(0 0 0 0); transition: clip-path 2s linear; }  /* press: honest time */
.hold:active { transform: scale(0.97); }
```

Commit on `transitionend` of the fill while still pressed. `linear` is correct:
the fill shows time passing. Give keyboard users an equivalent (hold Space or
Enter, or a confirm step) and announce the outcome.

## Group entrance

Only for a group seen occasionally, and one entrance per container.

```html
<section class="enter">
  <h1 style="--delay: 0ms">…</h1>
  <p style="--delay: 0ms">…</p>      <!-- same beat as the title -->
  <p style="--delay: 80ms">…</p>
  <div style="--delay: 140ms">…</div> <!-- gaps shrink: a wave, not a metronome -->
</section>
```

```css
.enter > * { animation: enter 500ms var(--easing-out) both; animation-delay: var(--delay, 0ms); }
@keyframes enter { from { opacity: 0; transform: translateY(10px); } }
@media (prefers-reduced-motion: reduce) {
  .enter > * { animation-name: fade; animation-delay: 0ms; }
  @keyframes fade { from { opacity: 0; } }
}
```

`both` matters: it holds the first keyframe during the delay so later items do
not flash their final state. Give the lead the largest distance and decoration
none. In product UI keep the whole group under about 300ms and stagger only the
first handful of a long list. Nothing here may delay a click.

## List: add and remove

A removed item stops taking space at once, so its siblings close the gap while
it fades instead of after.

```js
function removeItem(item) {
  const siblings = [...item.parentElement.children].filter((el) => el !== item);
  const before = new Map(siblings.map((el) => [el, el.getBoundingClientRect()]));
  const box = item.getBoundingClientRect(), parent = item.offsetParent.getBoundingClientRect();
  Object.assign(item.style, { position: "absolute", top: `${box.top - parent.top}px`, left: `${box.left - parent.left}px`, width: `${box.width}px` });
  item.animate([{ opacity: 1, transform: "scale(1)" }, { opacity: 0, transform: "scale(0.96)" }],
    { duration: 200, easing: "cubic-bezier(0.23, 1, 0.32, 1)" }).finished.then(() => item.remove());
  siblings.forEach((el) => {                                   // FLIP: first, last, invert, play
    const then = before.get(el), now = el.getBoundingClientRect();
    const dx = then.left - now.left, dy = then.top - now.top;
    if (dx || dy) el.animate([{ transform: `translate(${dx}px, ${dy}px)` }, { transform: "none" }],
      { duration: 200, easing: "cubic-bezier(0.23, 1, 0.32, 1)" });
  });
}
```

The parent needs `position: relative`. A new item fades in with
`@starting-style`. Not for a list that changes many times a minute, and not for
rows the user is reading.

## Swap views in one container

Two views in the same container are one object changing, so the old leaves
while the new arrives, and the container resizes on the same clock.

```js
function swap(container, next) {
  const from = container.offsetHeight;
  const old = container.firstElementChild;
  old.style.position = "absolute"; old.style.inset = "0";       // out of flow, still visible
  container.append(next);
  const to = container.offsetHeight;
  const time = Math.min(270, Math.max(150, Math.abs(to - from) * 2)); // ms: a small jump gets a short fade
  const ease = "cubic-bezier(0.23, 1, 0.32, 1)";
  container.animate([{ height: `${from}px` }, { height: `${to}px` }], { duration: 270, easing: ease });
  old.animate([{ opacity: 1 }, { opacity: 0 }], { duration: time, easing: "ease-out" }).finished.then(() => old.remove());
  next.animate([{ opacity: 0, transform: "scale(0.97)" }, { opacity: 1, transform: "none" }], { duration: time, easing: "ease-out" });
}
```

The container needs `position: relative; overflow: hidden`. If it sits inside a
larger component (a drawer), bring that component's own timing in line so the
whole thing moves as one. Between two dense views in a container that changes
both width and height, sequence instead: the old content leaves, then the new
arrives. Same-document view transitions do this natively as an **enhancement**.

## Steps with direction

Forward brings content in from the trailing side; back returns it.

```css
.step { transition: transform var(--duration-slow) var(--easing-out), opacity var(--duration-slow) var(--easing-out);
  @starting-style { opacity: 0; transform: translateX(calc(var(--dir, 1) * 24px)); } }
.step[data-leaving] { opacity: 0; transform: translateX(calc(var(--dir, 1) * -24px)); position: absolute; }
```

Set `--dir` to `1` or `-1` on the container before swapping, so the leaving
step reads the direction of this move, not the one it entered with. For small
containers or similar views, a crossfade with an 8px shift reads better than a
full slide. Next and Back sliding the same way contradicts the action.

## Sequence: one draw after another

```css
.box   { animation: draw 600ms cubic-bezier(0.645, 0.045, 0.355, 1) forwards; }
.check { animation: draw 400ms cubic-bezier(0.645, 0.045, 0.355, 1) 500ms forwards; } /* starts just before the box ends */
@keyframes draw { to { stroke-dashoffset: 0; } }
```

With `pathLength="100"` on both paths, `stroke-dasharray: 100;
stroke-dashoffset: 100` hides each with round numbers. The 100ms overlap is what
turns two animations into one gesture.

## Crossfade that will not settle

When two states visibly overlap whatever the timing, blur the seam.

```css
.swap { transition: filter 200ms ease, opacity 200ms ease; }
.swap[data-changing] { filter: blur(2px); opacity: 0.7; }
```

The eye then reads one transformation instead of two objects. Keep animated
blur to a few pixels.

## Scroll reveal

Marketing and first-run surfaces only, once per element, never on a tool
someone opens every day.

```html
<div class="reveal"><img src="…" alt="…" width="1200" height="800"></div>
```

```css
.reveal-ready .reveal > * { clip-path: inset(0 0 100% 0); transition: clip-path 600ms var(--easing-in-out); }
.reveal-ready .reveal[data-visible] > * { clip-path: inset(0 0 0 0); }
@media (prefers-reduced-motion: reduce) { .reveal-ready .reveal > * { clip-path: none; } }
```

```js
const seen = new IntersectionObserver((entries) => entries.forEach((entry) => {
  if (!entry.isIntersecting) return;
  entry.target.setAttribute("data-visible", "");
  seen.unobserve(entry.target);                 // once: re-animating on every pass fights the reader
}), { threshold: 0.15 });
document.querySelectorAll(".reveal").forEach((el) => seen.observe(el));
document.documentElement.classList.add("reveal-ready");   // hide only once the observer is running
```

Observe the wrapper and clip its child: an element clipped to nothing has no
visible area of its own, so observing it directly can leave it hidden for good.
Content is visible until the script is running, so it survives scripting being
off or late. Use a threshold rather than a negative root margin: with a margin,
an element at the very bottom of the page can never enter.

## A spring without a library

For a release that must carry the gesture's speed and stay catchable.

```js
// Critically damped by default; lower `damping` adds bounce. Call again mid-flight to retarget:
// it continues from the current value and velocity.
function spring(el, { to, from = currentOffset(el), velocity = 0, stiffness = 300, damping = 30 }) {
  cancelAnimationFrame(el.frame);
  let x = from, v = velocity * 1000, last = performance.now();   // velocity given in px per ms
  (function step(now) {
    const dt = Math.min(0.032, (now - last) / 1000); last = now;
    v += (-stiffness * (x - to) - damping * v) * dt;
    x += v * dt;
    const done = Math.abs(v) < 5 && Math.abs(x - to) < 0.5;
    el.style.transform = `translateY(${done ? to : x}px)`;
    if (!done) el.frame = requestAnimationFrame(step);
  })(last);
}
```

It runs on the main thread, so keep it to one or two elements and to gestures.
Under reduced motion, skip it and settle with a short opacity or position
change. A project with a motion library uses that library's spring with the
release velocity instead.

## Scripted motion with no dependency

```js
element.animate(
  [{ clipPath: "inset(0 0 100% 0)" }, { clipPath: "inset(0 0 0 0)" }],
  { duration: 600, fill: "forwards", easing: "cubic-bezier(0.77, 0, 0.175, 1)" }
);
```

The Web Animations API gives script control with compositor performance, can
be reversed, paused and cancelled, and is what `?motion=slow` in the review
harness slows down.
