# Motion

Read when a prototype or product animates anything, when motion is being
reviewed, added or removed, and whenever "it feels slow", "it feels cheap" or
"make it feel alive" is the brief. Gestures and touch live in
[interaction](interaction.md); this file covers what moves, when, how fast and
along which curve.

Rule ids in brackets are checked by `pfui.py lint`. Feel cannot be linted: it is
judged on the rendered result, slowed down, and for gestures on a real device.
Ready-made mechanics for common components are in [recipes](recipes.md); what
the browser already animates for you is in [web platform](web-platform.md).

Project tokens, a brand motion language and platform conventions win over
these defaults.

## The gate: decide before any curve

Answer in order. Stopping at step 1 or 2 with no animation is a correct result,
not a missing feature.

**1. How often will one person see it?**

| Frequency | Decision |
|---|---|
| 100+ times a day: keyboard shortcuts, command palette, core navigation, tab switches | No animation |
| Tens of times a day: hover, list rows, frequent toggles | Nothing, or a colour/opacity change under 150ms |
| Occasional: dialogs, drawers, toasts, settings | Standard motion from the tables below |
| Rare or first time: onboarding, success, empty state, celebration | The only place for a longer, more expressive beat |

Anything started from the keyboard is in the first row. At that frequency every
duration reads as delay.

The [surface mode](design-quality.md#surface-modes) sets the ceiling. An
Operate surface lives in the first two rows and gets press feedback and little
else. A Persuade or Experience surface may have one authored entrance of up to
about 800ms, seen once; everything else on it follows the tables below.

**2. What is it for?** Name exactly one, or do not build it.

- **Feedback**: the interface heard the input (press, hold-to-confirm fill).
- **Spatial consistency**: where something came from and where it went.
- **State indication**: a change of state stays legible while it happens.
- **Continuity**: content would otherwise teleport, appear or vanish.
- **Explanation**: shows how something works. Marketing and onboarding only.
- **Delight**: allowed only in the rare row above.

**3. Does it sit on something the user is reading or operating?** Charts,
tables, numbers and forms do not move for style. A value may animate from old to
new when the user caused the change; redrawing from zero on every load is
decoration.

## Ingredients

### Tool: the cheapest that works

| Need | Tool |
|---|---|
| Hover, press, colour, a state toggled by a class or attribute | CSS transition |
| Entrance on mount with no script | CSS `@starting-style` (fallback: a `data-mounted` attribute set after first paint) |
| Predetermined motion that must stay smooth while the page loads | CSS animation on `transform`/`opacity` |
| Scripted control with compositor performance, no dependency | Web Animations API (`element.animate()`) |
| Springs, layout and exit animation, gesture-driven values | A motion library the project already has |

Never add a motion library for a fade, and never hand-roll a toast stack,
drawer, command menu or dropdown to animate it: use the project's component
library, which already solved focus and dismissal.

### Properties

- `transform` and `opacity` by default; they skip layout and paint
  [layout-animation]. `clip-path` is the sanctioned third. Animated `height` is
  tolerated for accordions, where nothing else exists.
- Name each property; never `transition: all` [transition-all].
- Never enter from `scale(0)` [scale-zero]: start at `scale(0.9-0.97)` with
  `opacity: 0`. Nothing real appears from a point.
- Popovers, menus, dropdowns and tooltips grow from their trigger:
  `transform-origin` at the anchor. Dialogs are not anchored and stay centred.
- Percentages in `translate()` refer to the element itself, so
  `translateY(100%)` hides a sheet of any height. Prefer them to pixel offsets.
- Write `transform` on the moving element. Driving it from a CSS variable set on
  a parent recalculates style for every descendant on every frame.

### Easing

| Situation | Curve | Starter token |
|---|---|---|
| Entering or leaving | Strong ease-out `cubic-bezier(0.23, 1, 0.32, 1)` | `--easing-out` |
| Moving or morphing while staying on screen | Strong ease-in-out `cubic-bezier(0.77, 0, 0.175, 1)` | `--easing-in-out` |
| Colour, border, in-place state | A gentle standard curve | `--easing-standard` |
| Edge-attached sheet or drawer | `cubic-bezier(0.32, 0.72, 0, 1)` at 500ms | `--easing-sheet`, `--duration-sheet` |
| Constant motion: progress, marquee, a hold timer | `linear` | |

Never ease-in on interface elements, exits included [ease-in]: it idles at the
exact moment the user is watching, so the same duration feels slower. The
built-in `ease-out` keyword is too weak to read as intentional; use the tokens.
Take further curves from the project or a published set; do not invent control
points.

### Duration

| Element | Duration |
|---|---|
| Press feedback | 100-160ms |
| Tooltip, small popover | 125-200ms |
| Dropdown, select, menu | 150-250ms |
| Dialog | 200-300ms |
| Sheet, drawer, toast | up to 500ms |
| Explanatory or marketing sequence | longer, when seen once |

Interface motion stays under 300ms; dialogs, sheets, drawers and toasts are the
documented exceptions [motion-duration]. Exits are a little shorter than
entrances. A small floating panel uses about 200ms even if it is called a
drawer. Perceived speed is part of the design: a 180ms menu feels faster than a
400ms one, a faster spinner makes the same wait feel shorter, and once one
tooltip in a group is open its neighbours open instantly with no delay or
animation.

### Springs

Use a spring instead of a duration when the motion follows a gesture, can be
interrupted or reversed, or should carry momentum. Think in two parameters,
settle time and bounce: `{ type: "spring", duration: 0.4, bounce: 0 }` is the
default, and bounce 0.1-0.3 appears only after a gesture that carried force (a
flick, a throw, a drag release). The same sheet closed from a button gets no
bounce: nothing pushed it. Smaller elements need a touch more bounce to read the
same; a spring that feels odd usually needs more damping.

## Interruption and exit

- Anything the user can trigger twice in a second (toasts, toggles, hover,
  anything under a gesture) uses transitions or springs, which continue from the
  current value. Keyframes restart from zero and visibly jump.
- Exit the way it entered: a toast that rose from the bottom leaves through the
  bottom. That symmetry is what makes swipe-to-dismiss guessable.
- Asymmetric timing where the user is deciding: a hold-to-confirm fill runs 2s
  `linear` (it visualises time, and time is linear); releasing early snaps back
  in 200ms ease-out.
- When a crossfade shows two overlapping objects whatever the timing, add
  `filter: blur(2px)` during the swap so the eye reads one transformation. Keep
  animated blur small; it is expensive, especially in Safari.

## Choreography: several things at once

Good choreography removes moving parts and runs the rest in parallel.

1. **Cast** every element that reacts to the event.

| Role | Treatment |
|---|---|
| Lead: the one thing to notice | Moves first, furthest, longest |
| Support: follows the lead | Shorter, smaller motion |
| Decoration: pills, badges, dividers | Fades in place, or nothing |
| Static: everything else, including containers whose content animates | Does not animate |

Two candidates for lead is a hierarchy problem; motion cannot fix it.

2. **Relate** each pair.

- Same object or same moment: **together**. A removed item leaves the layout
  immediately so its siblings close the gap while it fades; a view swap in one
  container is a crossfade, not exit-then-enter.
- Order carries meaning (reading order, cause then effect): **overlap**, a
  stagger where the next starts while the previous still moves.
- Both visible at once would look broken (two dense views in a container that
  changes size in both axes): **sequence**, with the second starting just before
  the first ends.
- You cannot drive a child directly: move its **parent** and let it ride along.

3. **Budget.**

- One entrance per container. If the panel slides in, its rows are already
  there; never animate a parent and then stagger its children.
- Product UI: 30-80ms between items and about 300ms for the whole group. Long
  lists stagger the first handful only. Marketing and first-run moments may use
  100-150ms steps.
- Never uniform: equal delay, distance and duration tick like a metronome. Vary
  by importance, with gaps that shrink through the group.
- No stagger on anything opened many times a day, and none that delays a button
  the user is already reaching for. Everything visible is clickable.
- Exits are simultaneous, shorter and simpler. Never reverse-stagger out.

4. **Direction** follows the mental model: forward brings content in from the
   trailing side, back returns it; content between sibling menus enters from the
   side the pointer came from.
5. **Anchor secondary effects to a moment of the lead** (its start, impact or
   settle), not to a delay that happens to look right. Accents land with the
   lead in the last fifth of its timeline.
6. **Scale timing to the change** when the distance varies: a container that
   resizes between views needs a shorter fade for a small jump. With a handful
   of states, hand-tune each transition instead of deriving a formula.
7. **Interrupt it.** Re-trigger halfway, click Next twice, switch while opening.
   Each run stops the in-flight animations before starting; nothing stacks.

Idle attention loops wait a few seconds before the first run, repeat rarely,
stop while the user interacts and never run on persistent chrome. A loop that
shows something (a product demo in a card) starts from its finished frame,
rests on it at the end of each cycle, stops when off screen, and has a visible
pause control when it runs longer than five seconds. One loop per screen.

Write the timeline before the code, one row per moving element:

| Element | Role | Starts | Duration | Motion | Relationship |
|---|---|---|---|---|---|

## Common components

| Component | Motion |
|---|---|
| Button, any pressable | `scale(0.97)` on `:active`, 100-160ms ease-out; hover changes colour only |
| Menu, dropdown, popover | Opacity plus `scale(0.95-0.97)` from the trigger, 150-250ms ease-out; none when opened from the keyboard |
| Tooltip | 125-200ms after a delay; instant for the next tooltip in the same group |
| Dialog | Opacity plus slight scale from centre, 200-300ms ease-out; scrim fades with it |
| Sheet, drawer | `translate` by its own size on the sheet curve; scrim opacity derived from the same progress; follows the finger while dragged |
| Toast | Enters and leaves through the same edge on a transition, never keyframes; stack shifts together |
| Accordion | Height with opacity in one timing family; content does not slide separately |
| Tabs, segmented control | Indicator moves on ease-in-out; panel content swaps instantly |
| List add and remove | New item fades in; removed item leaves layout at once while siblings close the gap |
| Destructive hold | `clip-path` fill 2s linear, 200ms ease-out release |
| Loading | No spinner or skeleton for work under about 300ms; a skeleton matches the final layout |

## Reduced motion and related preferences

Ships with the animation, never as a follow-up [reduced-motion].

- `prefers-reduced-motion: reduce` means fewer and gentler, not zero: keep
  opacity and colour changes that carry meaning, remove travel, scale, parallax,
  bounce and stagger delays. A group simply appears together.
- A sequence that is itself the explanation steps between its frames.
- Direct manipulation stays: the user produces that motion. Drop momentum
  flings and bounce after release.
- `prefers-reduced-transparency: reduce` makes translucent surfaces opaque;
  `prefers-contrast: more` gives them a solid background and a clear border.
- No full-viewport moving backgrounds, no slow endless oscillation, nothing
  flashing more than three times a second.
- Gate hover motion with `@media (hover: hover) and (pointer: fine)`; touch
  leaves an ungated hover state stuck after a tap [hover-motion]. Hover never
  moves the hit target: transform a child, not the element under the pointer.
- Content exists without the animation. An entrance enhances something already
  in the page; with scripting off, motion reduced or the script late, everything
  is visible and readable. Never wait on `animationend` to reveal or enable.
- An authored animation carries its own reduced form. A blanket "set every
  duration to nearly zero" rule is a floor for a starter, not a design.

The starter's `base.css` implements this floor and repeats it under
`:root[data-motion="reduce"]`, so `?motion=reduce` previews it without changing
the operating-system setting.

## Performance

Motion that drops frames is worse than none. Budget 16.7ms a frame at 60Hz and
8ms at 120Hz, on a mid-range phone rather than the development machine.

| Tier | Properties | Cost per frame |
|---|---|---|
| Composite | `transform`, `opacity` | Cheapest |
| Paint | `box-shadow`, `border-radius`, `color`, `background` | Redraw |
| Layout | `width`, `height`, `margin`, `padding`, `top`, `left` | Re-measure, and neighbours move too |

| Symptom | Cause and fix |
|---|---|
| Stutters | A layout or paint property is animating; use `scale()` and `translate()`, and `filter: drop-shadow()` instead of an animated `box-shadow` |
| Janky only during navigation or loading | It runs on the main thread; move predetermined motion to CSS or the Web Animations API |
| Drag slows as the list grows | An inherited CSS variable drives the transform; write `transform` on the element |
| Hand-rolled animation drops frames in React | State is set every frame; write to the element's style or a motion value |
| Blur transition lags | Animated `blur()` is too large; keep it to a few pixels |
| Unexpected properties animate | `transition: all`; list the properties |
| One-pixel shift at the start or end | Add `will-change: transform` to that element only, after seeing the shift |
| Long list scrolls slowly | Virtualise or paginate; motion is not the cause |

Frame-by-frame script animation always competes with the page. Library layout
animations, per-frame callbacks and values tied to a drag run on the main thread
in every version; check the installed library's documentation for which
shorthand properties it hands to the compositor before relying on them.
`will-change` is the last step, never the first, and never on large containers.

## Never ship

| Never | Instead |
|---|---|
| `transition: all` [transition-all] | The exact properties |
| `ease-in`, or a curve shaped like it [ease-in] | Ease-out, or ease-in-out for on-screen movement |
| Entrance from `scale(0)` [scale-zero] | `scale(0.95)` plus `opacity: 0` |
| Motion on a keyboard shortcut or a 100-a-day action | Nothing |
| Interface motion over 300ms without being a dialog, sheet, drawer or toast [motion-duration] | 150-250ms |
| A popover scaling from its centre | `transform-origin` at the trigger |
| Keyframes on toasts, toggles or anything under a gesture | Transitions or springs |
| Animated `width`, `height`, `margin`, `padding`, `top`, `left` [layout-animation] | `transform`, `opacity` |
| Ungated hover transform [hover-motion] | `@media (hover: hover) and (pointer: fine)` |
| Motion with no reduced alternative [reduced-motion] | A gentler variant |
| Parent entrance plus staggered children | One entrance per container |
| Uniform or slow stagger | 30-80ms, varied, about 300ms in total |
| Scroll-reveal on every section, endless pulses and glows | Remove |

## Motion audit: adding and subtracting

For "review the animations", "it feels sluggish" or "add some polish", inventory
every animation (element, trigger, driver, properties, duration, curve, how
often it is seen), run each through the gate, and report three lists.

- **Remove**: keyboard-triggered and 100-a-day motion, decoration on data,
  anything whose purpose cannot be named outside a rare moment.
- **Reduce**, to a smaller version of the same motion: hover lift becomes a
  colour change under 150ms; a slide on a frequent surface becomes a 150ms fade;
  over-long motion comes down to 200-250ms; a long stagger is capped or dropped;
  an endless loop runs once.
- **Add**, at most five to seven for a whole product, by leverage: pressables
  with no pressed state, content that teleports, panels with no link to their
  trigger, snapping accordions, drags with no physics, flat rare moments.

Before deleting an animation, check what depends on it: a hidden start state
(`opacity: 0` waiting for a reveal), code waiting on `animationend` or a timer
sized to the duration, exit animations that delay unmount, a layout animation
masking a real layout jump, focus moved in a completion callback, tests that
wait for it. Remove the dependency with the motion. Ask before removing a
library.

## Feel check

Code cannot settle feel. Before presenting motion, look at it as a filmstrip
(before, first frame, middle, last frame, settled) in normal and reduced modes.
Named failures to look for: the entrance replays when it should not; a crossfade
dips (both layers partly transparent at once, so the background shows through);
something lingers after its container has gone; a jump at the first or last
frame; the final frame differs from the resting state.

1. Play it at quarter speed (`?motion=slow`, or Motion in the review workbench, or the
   browser's animation inspector): colours crossfade as one object, nothing
   starts or stops abruptly, the origin is right, properties stay in sync.
2. Step through coordinated sequences frame by frame; a wave and a queue look
   alike at full speed.
3. Run every interruption: re-trigger, reverse, switch rapidly.
4. Switch to `?motion=reduce` and confirm meaning survives without movement.
5. Imagine the fiftieth use today. If you would skip it, cut it.
6. Gestures and anything spring-driven are judged on a real device, ideally a
   mid-range phone at 120Hz. Say so when that did not happen.

In the report, state the gate result (frequency and purpose), the ingredients
(tool, properties, curve, duration or spring) and what remains to be felt on a
device. Anything rejected by the gate is listed with its reason.

## Native platforms

The gate, purposes and choreography apply everywhere; the ingredients are the
platform's. iOS and macOS use system springs and transitions, which are
interruptible by default. Android follows Material motion tokens and predictive
back. React Native keeps animation and gestures off the JavaScript thread. An
HTML prototype of a native screen shows intent and timing only; gesture feel,
haptics and system transitions need the native runtime
([platforms](platforms.md)).
