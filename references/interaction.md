# Interaction

Read when designing or reviewing how an interface responds: press and hover,
keyboard paths, focus, overlays, drag and swipe, touch behaviour on phones, and
whenever something "works but feels wrong". Timing and curves are in
[motion](motion.md); visual states and accessibility minimums are in
[design quality](design-quality.md); native elements that already implement
much of this are in [web platform](web-platform.md), and working code is in
[recipes](recipes.md).

Platform conventions and the project's component library win over these
defaults.

## Response: the interface answers at once

| Delay | What the user needs |
|---|---|
| Under 100ms | Nothing; it feels instant |
| 100ms to 1s | The pressed or busy state on the control itself |
| Over about 1s | Progress, and for long work a way to cancel or leave |

- Feedback lands on pointer-down, not on release: style `:active`, and in script
  listen for `pointerdown`. A control that only reacts on `click` feels late
  even at 0ms.
- Feedback continues during an interaction. A slider, drag or sheet updates with
  the pointer the whole way, never only when it ends.
- Remove latency nobody asked for: debounces on taps, timers before navigation,
  waiting for an animation to finish before accepting input.
- No spinner or skeleton for work that finishes in about 300ms; the flash reads
  as a glitch. Reversible actions update optimistically and offer undo.
- Never lock input during a transition. The user can act on what they see.

## Every input at once

Touch, mouse, keyboard, pen and assistive technology are not exclusive: tablets
have trackpads, laptops have touchscreens. Detect capability, never the device.

- Hover is an enhancement. Anything revealed on hover also appears on focus and
  has a touch path [hover-only]; hover styles that move or scale are gated with
  `@media (hover: hover) and (pointer: fine)` [hover-motion].
- Every action is reachable from the keyboard in a logical order, with a visible
  focus ring. Shortcuts are shown where the action lives (menu, tooltip).
- Keyboard-triggered changes are instant: no open, close or travel animation.
- Arrow keys move inside composite widgets (menus, tabs, lists, grids); Tab
  moves between them. Escape closes the top layer and returns focus to what
  opened it.
- Targets meet the platform minimum; enlarge a small visual with an invisible
  hit area rather than growing the layout.

## Overlays and component behaviour

- **Menus and popovers** open from their trigger, close on outside press, Escape
  and selection, and return focus. Opened by pointer they may animate; opened by
  keyboard they do not.
- **Tooltips** wait before the first appearance and never hold essential
  content. With one open, the next in the group opens immediately.
- **Dialogs** are for a decision that blocks the task: focus moves in, is
  trapped, and returns on close; the page behind is inert and dimmed. Parallel,
  non-blocking work belongs in a panel with no scrim.
- **Sheets and drawers** on touch are draggable, dismiss by distance or flick,
  and can be caught mid-close. Use the project's drawer component: momentum,
  scroll locking, focus trapping and snap points are weeks of edge cases.
- **Toasts** confirm; they never carry an error that needs action, and the
  information is available somewhere else too. Ask first whether an inline
  message would do. They never take focus. Timers pause on hover, on focus and
  while the tab is hidden; a stack stays hoverable across the gaps between
  items; anything with an action in it does not auto-dismiss.
- **Destructive actions** name the object, then either offer undo or require a
  deliberate gesture (a confirmation whose button repeats the verb, or
  hold-to-confirm). Pick one, not both.
- **Forms** validate on blur or submit, keep input on error, put the message at
  the field, and choose the keyboard: `inputmode`, `type`, `autocomplete`,
  `enterkeyhint`, `autocapitalize`.
- Take anything with non-trivial focus or dismissal logic (select, combobox,
  dialog, toast, drawer, command menu) from the project's own components, then
  the platform's native elements, then a maintained headless component, in that
  order ([web platform](web-platform.md#where-a-component-comes-from)). Do not
  write one for the prototype and inherit it in production.
- "A modal" as the first idea is usually the lazy one. Prefer inline editing, a
  panel or a page when the task is not a blocking decision.

## Direct manipulation: drag, swipe, sheets

Before building a gesture from pointer events, check whether a native scroller
does it: a drawer, a carousel and swipe-to-remove are scroll-snap containers
with the browser's own momentum, resistance and interruption, plus a visible
button for the same action. Pointer events are for free dragging and
reordering.

A gesture has two phases. Mixing them up is why gestures feel wrong.

```text
Pointer down  ->  TRACK    position follows the pointer 1:1
                           no easing, no duration, no spring
Pointer up    ->  RELEASE  physics finishes the motion
                           a spring seeded with release velocity,
                           or a transition for CSS-only components
```

**Track**

- One-to-one means exactly that, measured from where the element was grabbed,
  not snapped to its centre.
- Capture the pointer so tracking survives leaving the element; ignore further
  touches once a drag has begun.
- Wait for about 10px of movement before committing to a direction, then track.
- Write `transform` directly on the dragged element. No component state per move
  event, no CSS variable on a parent, no transition while the pointer is down.
- At a boundary, resist instead of stopping: the element moves a shrinking
  fraction of the overshoot.

```js
function rubberband(overshoot, dimension, constant = 0.55) {
  return (overshoot * dimension * constant) / (dimension + constant * Math.abs(overshoot));
}
```

**Release**

- Leave the finger at the speed it was moving: pass release velocity to the
  spring. A fixed-duration ease makes every fling land the same and reads fake.
- Decide the destination from where the gesture is heading, not where it was let
  go. Project the resting point from velocity, then snap to the nearest target.

```js
function project(velocityPxPerSecond, decelerationRate = 0.998) {
  return (velocityPxPerSecond / 1000) * decelerationRate / (1 - decelerationRate);
}
// target = nearestSnapPoint(position + project(releaseVelocity))
```

- Dismiss on distance **or** velocity: past roughly half the travel, or a quick
  flick over a short distance.
- Bounce only after a gesture that carried force, and keep it small.
- A gesture that does not pass the threshold returns quickly.

**Always**

- Interruptible: a sheet can be caught while closing and dragged back. Use
  springs or transitions, never keyframes, on anything a finger can reach, and
  start every new animation from the value currently on screen.
- Linked values share one source of truth. Scrim opacity and background scale
  are derived from drag progress, not animated beside it, so they agree
  mid-gesture and on reversal.
- An element is dismissed along the axis it entered on. A direction the element
  never moved in has to be taught.
- Hold gestures fill linearly and cancel fast ([motion](motion.md)).
- Set `touch-action` for the axis the page keeps: `pan-y` on a horizontal
  carousel, `pan-x` on a vertical drag handle, `none` only on a surface that
  owns both. A native scroller with `scroll-snap` beats a hand-built carousel.
- Reduced motion keeps tracking and removes fling momentum and bounce.
- A gesture can be interrupted by the system: handle `pointercancel`, lost
  pointer capture, release outside the window and loss of window focus, then
  confirm the next drag still works.
- Every gesture has a non-gesture path: a button, a menu item or keys.

## Touch and phone browsers

Most "it feels like a website" reports are one declaration each, and none
reproduce in desktop device emulation.

| Symptom | Fix |
|---|---|
| Hover state stays after a tap | Put hover styles inside `@media (hover: hover) and (pointer: fine)`; give touch an `:active` state |
| Grey or blue flash on tap | `-webkit-tap-highlight-color: transparent` once on `html`, plus real pressed states |
| Page is taller than the screen; bottom bar hidden | `100dvh` for an app shell, `100svh` for a first-screen hero; not `100vh` |
| Page zooms into a field and stays zoomed | Field text at least 16px on touch; never disable zoom [viewport-zoom] |
| Taps feel late | `touch-action: manipulation` on controls and feedback on pointer-down |
| Pulling down refreshes or drags the whole page | `overscroll-behavior: none` on the root of an app, `contain` on inner scrollers |
| Content stops at the notch or home indicator | `viewport-fit=cover` plus `env(safe-area-inset-*)` padding on fixed bars and sheets |
| Long press selects a button label | `user-select: none` on controls only, never on content |
| Carousel scrolls the page instead | `touch-action: pan-y` on the track, or native scroll snapping |
| Browser bar colour clashes | One `theme-color` per colour scheme, matching the top of the page |
| Keyboard covers the field | `interactive-widget=resizes-content`, dynamic viewport units, scroll the field into view |

The starter's `base.css` sets the tap highlight, `touch-action`, 16px fields on
coarse pointers, dynamic viewport height and safe-area padding; the app scaffold
sets `viewport-fit=cover`.

Never ship: `user-scalable=no` or `maximum-scale=1`; `user-select: none` on the
body; `touch-action: none` on something the user must scroll past; a `touchmove`
handler that prevents default to stop overscroll; user-agent sniffing to detect
touch; "fixed" declared from emulation alone.

## Depth and layering

- Elevation states hierarchy: the layer that asks for attention sits above and
  the rest recedes. Dim to focus; do not dim for a parallel task.
- Translucent bars and sheets need legible content over anything: enough blur
  and tint, stronger text contrast, and an opaque fallback for reduced
  transparency and increased contrast.
- A soft fade where content meets floating chrome reads better than a hard
  divider; apply it only where the two actually overlap.
- Larger surfaces read as thicker: more blur and a deeper shadow than a chip.

## Sound and haptics

Fire them on the event that causes them (the toggle flipping, the item snapping
home), on the same frame as the visual change, and only for moments that matter:
success, error, commit, snap. Feedback on everything teaches people to ignore
all of it. An HTML prototype cannot demonstrate haptics; note them in the
handoff.

## What a prototype can prove

| Question | Evidence that answers it |
|---|---|
| Structure, states, copy, keyboard flow, focus order | HTML prototype or component preview |
| Timing, easing, choreography | The same, played at quarter speed and under reduced motion |
| Hover, press and focus feedback | Desktop browser plus a touch device for sticky hover |
| Gesture feel, velocity, rubber-banding, scroll interplay | A real phone opened against the dev server by LAN address, with authorization to bind beyond localhost |
| System sheets, pickers, haptics, text scaling, keyboard avoidance | The native runtime or simulator |

State in the handoff which rows were exercised, and what produced the gesture
evidence: an emulated viewport, synthesized touch in which browser engine, or a
physical device. A gesture reviewed only in a desktop browser is unverified.

## Interaction review

Walk the surface once per input, then the edges.

1. **Keyboard only**: reach and operate everything; focus is visible and returns
   after every overlay closes; nothing animates.
2. **Pointer**: every control has hover, pressed and disabled states; nothing
   essential lives only on hover.
3. **Touch**: targets, pressed feedback, no sticky hover, no accidental zoom,
   safe areas, the software keyboard open.
4. **Interrupt**: press again mid-transition, reverse a drag, close while
   opening, double-submit.
5. **Slow and failing**: throttle the simulated request; check busy, error,
   retry and that input survives.
6. **Assistive technology** when available: names, roles, state changes
   announced. Otherwise list it as unverified.

Report findings as a table so each can be accepted or declined on its own:

| # | Where | Before | After | Why |
|---|---|---|---|---|
