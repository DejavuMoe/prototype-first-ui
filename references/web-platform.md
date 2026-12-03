# Web platform

Read when a prototype or product runs in a browser and you are about to build
an overlay, menu, disclosure, carousel, form, theme or scroll effect, or to
load a library for one. The platform has already solved most of these, with
focus, dismissal and accessibility included. Mechanics for the common
components are in [recipes](recipes.md); behaviour is in
[interaction](interaction.md).

Feature status changes: verify anything marked
*newer* against the project's support policy and a current compatibility
source before relying on it.

## Where a component comes from

Stop at the first that fits.

1. **The project's own component.** Never add a second dialog, toast or menu
   beside one that exists.
2. **A native element or attribute** from the table below.
3. **A maintained headless component** already in the project's stack, when the
   native element cannot do the job.
4. **Hand-built**, last, and named in the handoff with what it does not handle.

## Browser support policy

- Use the project's stated support policy when it has one. Otherwise: features
  available in every current major browser for a couple of years are used
  directly; anything *newer* is an enhancement.
- **Additive enhancements** (an entrance animation, balanced headings, a
  scroll-linked flourish) may simply be absent in older browsers. No fallback.
- **Critical behaviour** (opening, closing, positioning, submitting) must work
  everywhere the product does. Feature-detect and supply a small specific
  fallback; load a polyfill only when the feature is missing, never
  unconditionally.
- An unknown value can void a whole declaration. Put newer values on their own
  line after a safe one (`transition-behavior: allow-discrete` after the
  `transition`, a keyword easing before `linear()`).

## Prefer the platform

| Need | Use | Instead of | Status |
|---|---|---|---|
| Blocking dialog | `<dialog>` with `showModal()`, `::backdrop`, `<form method="dialog">`, `autofocus` | Custom overlay, focus trap, Escape handler, focus-return code | Established |
| Transient panel, menu surface, toast, tour | `popover` (`auto` or `manual`) in the top layer | z-index stacks, click-outside listeners | Established in current browsers |
| Open and close without script | `popovertarget`; `command`/`commandfor` | Click listeners | `popovertarget` established; `command` *newer* |
| Disclosure, accordion | `<details>`/`<summary>`; shared `name` for exclusive groups | Scripted accordion | Established; animating `::details-content` is *newer* |
| Animate to natural size | The grid-row technique in [recipes](recipes.md); `interpolate-size` | `max-height` hacks, measuring in script | Grid technique established; `interpolate-size` *newer*, instant change is the fallback |
| Position next to a trigger | CSS anchor positioning with flip fallbacks | Coordinates computed in script | *Newer*: keep the project's positioning code as the fallback; never ship a centred menu |
| Tooltip on hover and focus | `popover` plus the hover and focus wiring in [recipes](recipes.md); interest invokers | `title` | Interest invokers *newer* |
| Select | A native `<select>` with `appearance: base-select`, closed control and open list both styled | An unstyled select | `base-select` *newer*: where the support policy does not cover it, use the listbox in [recipes](recipes.md#select) on desktop; a phone keeps the system picker |
| Carousel | A native scroller with scroll snap and real previous, next and marker buttons | A slider library | Established |
| Swipe to remove or reveal, simple drawer | A two-stop scroll-snap scroller plus a visible button for the same action | Pointer-driven transforms | Established |
| Entrance and exit of something that is `display: none` | `@starting-style` with `transition-behavior: allow-discrete` | Class toggling on a timer | Established in current browsers; without it the element just appears |
| Reorder, morph, page-to-page continuity | View transitions | A FLIP library | Same-document established in current browsers; cross-document and element-scoped *newer* |
| Scroll-linked progress or reveal | `animation-timeline: scroll()` / `view()` under `@supports` | Scroll listeners | *Newer*: decorative only, so no fallback |
| Component adapts to its container | Container queries and container units | Viewport media queries per component | Established |
| Style a parent from its content or state | `:has()` | Modifier classes set by script | Established |
| Aligned internals across cards | `subgrid` | Fixed heights | Established |
| Headings and paragraphs that wrap well | `text-wrap: balance` on headings, `pretty` on body | Manual breaks, script balancers | Additive |
| Field grows with its content | `field-sizing: content` | Autosize script | *Newer*, additive |
| Light and dark | `color-scheme: light dark` on the root plus the matching `<meta>`, `light-dark()` | Duplicate theme stylesheets, a flash-prevention script | Established in current browsers |
| High-contrast modes | `forced-colors: active`, system colours, borders rather than shadows | Nothing | Required wherever state is drawn only with background or shadow |
| Focus ring | `:focus-visible` with `outline` and `outline-offset` | `:focus`, shadow-only rings | Established |
| Disable a region | `inert` | `aria-hidden` plus tabindex juggling | Established |
| Skip rendering far off-screen content | `content-visibility: auto` with `contain-intrinsic-size` | Virtualising a moderately long page | Below the fold only |
| Viewport height | `dvh` for an app shell, `svh` for a first screen | `100vh`; never `100vw` | Established |
| Accent on native controls | `accent-color` | Rebuilding checkboxes and radios | Established |
| Validation styling | `:user-invalid` and `:user-valid` | "touched" classes, bare `:invalid` | Established |
| Stable scrollbars | `scrollbar-gutter: stable` | Layout that shifts when a scrollbar appears | Established in current browsers |

Decide between the three overlay primitives by intent: `<dialog>` interrupts,
`popover` is transient, `<details>` expands in place.


## Native behaviour, never the default look

Native elements are chosen for what they do: focus, keyboard, dismissal, form
submission, accessibility. What the browser paints for them by default is
nobody's design, differs on every system and reads at once as unfinished. Keep
the element; draw it from the tokens. `pfui.py check` reports a select,
checkbox, radio, range, progress bar or meter with no restyling rule
[default-control].

| Default | Replace it with |
|---|---|
| `<select>`, closed | `appearance: none` (or `base-select`), the field's border, radius and padding, the system's own chevron |
| `<select>`, open list | `appearance: base-select` with `::picker(select)`, `option` and `option::checkmark` styled; or the [select recipe](recipes.md#select). The system list is acceptable only on a phone, where it is the platform's picker |
| Checkbox, radio | `appearance: none`, a box drawn with border and background tokens, the mark in `::before`, every state (hover, checked, indeterminate, disabled, focus). `accent-color` alone only tints the browser's drawing |
| Range, progress, meter | `appearance: none` and the track and thumb pseudo-elements for each engine |
| File input | `::file-selector-button` styled as a button, or a hidden input behind a labelled button |
| Date, time, colour inputs | The field styled like other fields; when the system panel does not fit the design, a popover with the project's own calendar or swatches and the native input kept as the value |
| Number input | `appearance: textfield`; steppers only when the task needs them, as real buttons |
| Search input | The field styled; a real clear button in place of the engine's own |
| Scrollbars | `scrollbar-color` and `scrollbar-width` from the tokens; never hidden where content scrolls |
| Text selection | `::selection` with a token pair that keeps contrast |
| Autofill | The field's own background and text colour kept under `:autofill` |
| Links | The link colour and underline rule of the system, including visited where it matters |
| `<dialog>` | Its border, padding, radius, shadow and `::backdrop` from the tokens |
| `<details>` | The marker replaced with the system's chevron; the summary still focusable |
| `title` tooltips | The [tooltip recipe](recipes.md#tooltip) |
| Validation bubbles | `novalidate` on the form, messages rendered beside the field and announced; the constraint API still does the checking |
| `alert()`, `confirm()`, `prompt()` | A `<dialog>`; never the browser's own |
| Focus ring | A `:focus-visible` outline from the focus token. Restyled, never removed |

Forced-colours mode is the exception: there the system's drawing wins, so hand
controls back with `appearance: auto` inside `@media (forced-colors: active)`.
Show every restyled control, in every state, on the spec page.

## What native elements change

- On a native modal dialog do **not** add `role="dialog"`, `aria-modal`, a focus
  trap, an Escape handler or focus-return code: it has them. Put `autofocus` on
  the primary control, or on the safe choice in a destructive confirmation.
- Do not lock page scroll with `overflow: hidden` or `position: fixed` on the
  body; use `overscroll-behavior: contain` on the overlay.
- Every dismissible surface keeps a visible close button, even when Escape and
  an outside press also work.
- Site navigation is not a menu: no menu roles and no arrow-key model. A menu
  role is for application commands.
- Tabs are not page navigation. The selected tab never changes size, and its
  indicator is drawn with a border so it survives forced colours.
- No heading inside `<summary>`; build a custom disclosure when each item needs
  a real heading.
- A card that goes to one place is one link with nothing interactive nested in
  it. Selection styling must not change `border-width`, `padding` or weight.
- State styles never change layout: a selected, focused or autofilled control
  keeps its box.

## Where this meets the motion and gesture rules

The platform's newer features overlap with [motion](motion.md) and
[interaction](interaction.md). Resolve them this way.

- **View transitions.** A document-level transition blocks input and freezes
  running animation until it ends, which breaks "never lock input". Use them for
  navigation between pages and for one-off reorders; inside a component the user
  can keep poking at, use the transition and FLIP recipes, or an element-scoped
  transition where supported. Give each shared element a unique name, keep the
  set small, and route focus yourself.
- **Animating size.** The motion rule stands: transform and opacity by default.
  Size animation is tolerated for a disclosure, a small tab indicator and a
  navigation submenu, kept short, with collapsed content removed from the tab
  order (`visibility: hidden` or `content-visibility`).
- **Gestures.** Prefer a native scroller with scroll snap for drawers, carousels
  and swipe actions: the browser supplies momentum, rubber-banding and
  interruption. Use pointer events only for free dragging and reordering, and
  then follow the track and release rules.
- **Scroll-driven animation** needs keyframes; that is the exception to
  "transitions for anything interruptible". Animate transform and opacity only,
  keep content visible with scripting and motion off, and never use it on a
  surface someone opens daily.
- **Springs in CSS.** `linear()` can draw a spring curve, but it has a fixed
  duration and cannot inherit a gesture's speed. Fine for an entrance; not for a
  release.
- **Keyboard-opened menus.** The platform allows a short fade because focus
  moves immediately. This skill still opens them without animation: at that
  frequency nothing is gained.

## Forms

- Choice by count: one option is a checkbox, two to five are radios, six or
  more a select, many or dynamic a field with suggestions. Never submit on
  change.
- Labels are visible and associated; above text fields, after checkboxes and
  radios; closer to their field than to the next group. Format rules live in the
  label or a persistent hint, never only in the placeholder.
- Hints sit above the field and are linked with `aria-describedby`, so autofill
  suggestions do not cover them.
- Validation timing: while typing, only clear an existing error; on leaving an
  edited field, validate it; on submit, block and move focus to the first
  invalid field or an error summary.
- Errors: `aria-invalid` only once the field is actually invalid, the message
  linked while it applies, and one polite live region for the page rather than
  one per field.
- Do not disable submit to signal invalid input; do disable it after a valid
  submission is on its way.
- Keyboards and autofill: `autocomplete` on every personal field,
  `inputmode="numeric"` with `type="text"` for codes, card and postal numbers
  (not `type="number"`), `enterkeyhint`, and autocorrect and capitalisation off
  for identifiers. Never block paste, and never split one value across
  auto-advancing boxes.
- Field text at least 16px on touch; one column; a single name field; postal
  code optional where it can be; non-Latin characters accepted.
- Check for an active input-method composition before treating Enter as submit.

## Accessibility details the platform expects

- One `main`, one `h1` (a modal may have its own), no skipped levels, a skip
  link on content sites.
- `<button>` acts, `<a>` navigates. `type="button"` on every non-submit button
  inside a form.
- `title` and `placeholder` never name a control. The visible label is part of
  the accessible name.
- Prefer `aria-disabled` to `disabled` where a control must stay discoverable.
  Never `aria-hidden` on something focusable.
- Hover or focus content (tooltips, hovercards) is dismissible without moving
  the pointer, can itself be hovered, and stays until dismissed. Never move
  focus into it. Touch needs another path to the same content.
- Live regions: polite by default, assertive only for something critical, one
  of each per page, never a "Loading" announcement.
- Text in `rem`, unitless line height, no fixed height on anything that holds
  text; 200% text and 320px width without loss.
- Auto-starting motion longer than five seconds needs a visible pause control.
- Reordering moves real nodes; never reorder interactive content with `order`
  or a reversed direction, which splits visual and focus order.
- A drag or reorder has a handle with a name, a keyboard path (arrows, or grab,
  move, drop with Escape to cancel) and one polite announcement of the result.

## Performance is part of the experience

Targets for a real page on a mid-range phone: largest content painted within
2.5s, a response to input within 200ms, and layout shift under 0.1.

- **Nothing jumps.** Width and height (or `aspect-ratio`) on every image and
  video; a stable scrollbar gutter; fallback fonts sized to match; never insert
  content above what the user is reading.
- **The first image is in the HTML**, not injected, marked high priority, and
  never lazy-loaded. Lazy-load below the fold.
- **Answer first, work second.** Update the interface synchronously, then do the
  heavy work. Split any task over 50ms; move sustained work off the main thread.
- **Fonts.** Preload only the critical file or two; subset; at most two families.
- **Page chrome is small.** Sticky bars take a small fraction of the viewport
  height, and nothing modal opens on load.
- A prototype does not have to hit production numbers, but it must not design in
  a cost: an unsized hero image, a layout that shifts when data arrives, a
  twelve-font type system.

## Too new to depend on

Treat as enhancement only, and check current support before using: interest
invokers and `popover="hint"`, `focusgroup`, `interpolate-size` and
`calc-size()`, scroll-state and anchored container queries, element-scoped and
cross-document view transitions, the `overlay` property, customisable
`<select>`, `closedby`, `hidden="until-found"`, `moveBefore()`, scroll-snap
change events, `sibling-index()`, `contrast-color()`, `::scroll-button()` and
`::scroll-marker`.
