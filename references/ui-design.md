# Prototyping

Use for screens, flows, components, sites and interactive mockups on any
platform. Apply the [workflow](workflow.md) gate when the work changes a
product; a standalone prototype follows the same craft without inventing a
backend. Read [platforms](platforms.md) for non-web targets and
[design quality](design-quality.md) for the standard the result is checked against.

## Shape the experience

Read the existing system through [design system](design-system.md) as needed.
Audit affected routes, domain objects, actions, permissions and real
interfaces; make unknown behavior explicit. Find the primary task, the
information needed before it and the decision it ends in, then organize
navigation, grouping and density around that path.

Record how often each surface is used and name its
[mode](design-quality.md#surface-modes). Frequency decides density, defaults,
keyboard support and whether anything may animate ([motion](motion.md)): a
screen opened a hundred times a day is designed for speed, one seen once for
clarity.

Starting from an idea with no interface, write and confirm the brief first
([shape](playbooks/shape.md)). Bringing an existing product under a prototype is
[adopt](playbooks/adopt.md):
match it exactly before improving anything.

For a revision, extend the selected design; do not restart exploration or change
unrelated visual language.

## Explore with variants

Use when the direction is open: a redesign, a new surface, or "show me
options". The value is divergence. Three tints of one idea teach the reviewer
nothing.

1. **Scope one thing per round**: a screen, a flow step or a component. For
   "the dashboard", pick the highest-leverage piece, say which and why, and
   offer the rest as later rounds. Restate the brief in a sentence: what it is,
   where it lives, what it must do.
2. **Recon**: stack, tokens, the product's personality (it bounds how far the
   boldest variant may go), the real context it renders in, and the taste
   record (`designs/taste.md`) when the project has one.
3. **Choose directions before building.** Two or three, at most five. Each
   gets a name that describes it ("Quiet", "Dense", "Guided"), never "Option
   A", the bet it makes in one sentence, and what it gives up. A direction is a
   whole position: a structure (navigation model, workspace organization, task
   sequence, density, interaction model) and the look that follows from it.
   Two directions that differ only in colour, font or copy are one direction;
   replace one. Your
   first three ideas tend to be the three everyone would have: make at least
   one direction the opposite of your first instinct on its axis, and keep one
   that is the plain category standard so the others have something to beat.
   Refining an existing element, first state in one sentence what must stay
   recognisable, then vary three different axes.
4. **Build every variant to the same bar, and only as far as the choice
   needs.** Same capability set, same fixtures, realistic content, the main
   interaction working. A sloppy variant loses on execution and says nothing
   about its direction. When the round is choosing a direction for a new
   product or a redesign, each variant is the key screen in its ready state at
   desktop and phone width, nothing more: loading, empty, error and permission
   states, the worst-case data set, the second theme and motion are built once,
   on the chosen direction, at the
   [language freeze](playbooks/language.md). Say what was left out so
   nobody reads a direction as finished. Where a state is the point of the
   direction (an empty first run, an error-heavy flow), include that state in
   all of them.
5. **Present one at a time, full size, in real surroundings**: a toast over a
   page, a card among siblings, a button in its form. Thumbnails side by side
   distort scale and spacing.

In an HTML prototype wrap each direction in `[data-variant-view="<name>"]`.
`params.js` shows the one named by `?variant=`, and the review workbench adds a
**Variant** switch (keys `1`-`9`) and **Replay** (`r`) outside the page.
Switching is instant: review chrome never animates the thing under review. In a
project stack use an isolated route or story per variant; nothing in production
imports from it.

Hand over a table, then stop. The choice belongs to the user.

| # | Variant | Axis | When it is the right choice | Its cost |
|---|---|---|---|---|

State each tradeoff honestly in the table, then say which one you would
choose, grounded in the product's users and frequency of use, not taste. If two
variants converged while you built them, cut one and say so.

After the choice: remove the other variant views, record each direction and why
it was chosen or rejected in `foundations.md`, and
[freeze the language](playbooks/language.md) on that key screen before
building a second one. If the user leaned toward a direction without choosing,
run another round diverging around it. Product UI still needs explicit approval
of the resulting prototype before production changes.

## Choose the build medium

- The project's own stack when it can render the affected states cheaply
  (Storybook, SwiftUI or Compose previews, Flutter, an isolated route). This
  is the first choice for a change to an existing product: the prototype is
  made of the real components, so less is lost on the way to production. See
  the rules below.
- In a browser, build on native elements before scripts or libraries
  ([web platform](web-platform.md)) and start components from
  [recipes](recipes.md).
- Otherwise HTML/CSS/JS in the design folder. `pfui.py init app --name N
  --platform web|desktop|ios|android [--rigor strict]` (or `site`) gives a shell on
  the project's tokens and components, state views, data sets, motion tokens,
  copy slots and the [spec page](design-system.md#the-spec-page). Add no build system for a static screen.
- HTML imitating native apps is an approximation; list what it cannot show
  ([interaction](interaction.md#what-a-prototype-can-prove)).

A prototype built in the project's stack is held to the same gate as an HTML
one:

- Its source lives under `designs/<project>/` (stories, preview targets,
  fixtures) and imports the project's components. Production never imports
  from `designs/`.
- If the preview tool needs one line of configuration outside `designs/` to
  find those files, that is a durable project change: make it once, with the
  user's agreement, in its own commit.
- Every state is reachable by its own URL or preview target with fixture data,
  not through a logged-in session or live services.
- Record how to reach them in `ui-contract.json` as `prototype.run`: the start
  command, the base URL and the path of each state
  ([shots](tooling.md#shots)). `pfui.py shots` then captures them like any
  other prototype.
- List the prototype's own files in `prototype.files`. The approval covers
  those files; a later change to a shared production component is not caught
  by the fingerprint, so compare screenshots again before implementing
  ([verify](playbooks/verify.md)).
- A change that needs a new or altered shared component is prototyped as a
  copy under `designs/` first; the component itself changes at `implement`.

## Profiles by surface type

| Type | Lead with | Watch for |
|---|---|---|
| Operational app, admin, developer tool | The object list or detail and its primary action | Density, keyboard paths, bulk actions, permission and error states; almost no motion |
| Dashboard | The question it answers and the problem rules ([data visualization](data-visualization.md)) | Metric definitions, baselines, freshness, empty and stale data, known totals |
| Form, settings, wizard | Grouping, defaults, the save model | Inline errors, unsaved changes, progress, recovery |
| Onboarding and empty product | The first useful action | No marketing inside operational surfaces; the one place for expressive motion |
| Website, landing page | One offer, one audience, one action ([landing pages](landing-page.md)) | Evidence behind every claim, copy tells, performance, one hero entrance at most |
| Docs and content site | Navigation, reading measure, search | Code blocks, anchors, long headings |
| Commerce and checkout | Totals and policies from real sources | Payment, address and error states are simulated, never real |
| Mobile app | Thumb reach, tab structure, back behavior | Safe areas, text scaling, keyboard, gestures |
| Component | Anatomy, variants, every state | Content limits, focus, interruption, worst-case data |

## Operating lists and tables

- Values read as text. Editing happens on demand (a menu, a selected row, a
  detail panel), not through a form control on every row; twenty dropdowns
  compete with the data.
- One visible row action at most, usually the most frequent; the rest live in a
  row menu or a bulk bar that appears on selection. Destructive actions are
  never the most prominent thing in a row.
- Rows that cannot be acted on say why in place (the owner cannot be removed)
  instead of showing disabled controls.
- Counts in the header match the rows and the filters; a status filter shows
  its counts.
- On a phone a row becomes a compact card: identity, the one status that
  matters, and the row menu. Not every column stacked.

## States and fixtures

- Build a state matrix for each affected surface: ready, loading, empty,
  partial, error, permission, offline, disabled, in progress, success, long or
  overflowing content, first run. Include only states the product can reach.
- Make each state reachable directly. In HTML prototypes wrap states in
  `[data-state-view="<id>"]`; `params.js` shows the one named by `?state=`.
  Native previews get one preview per state.
- Fixtures are synthetic but realistic, in named sets: `demo` is what the
  design was drawn against and `worst` is the realistic worst case for every
  rendered value ([stress test](stress-test.md)). List the sets in
  `<html data-fixtures="demo worst">`; `?data=worst` selects one. Use reserved
  domains (example.com) and invented identifiers. Never use real accounts, keys,
  private URLs or local paths.
- Simulated behavior (sending, paying, deleting, syncing) is described as
  simulated in the handoff. The product UI never claims effects it does not
  have.
- Keep review controls out of the product surface; `pfui.py serve` provides
  them outside the page.

## Interaction and motion pass

After structure and states are right, and before polish:

1. Every control has hover, pressed, focus-visible, disabled and busy states,
   with feedback on the press ([interaction](interaction.md)).
2. Walk the flow with the keyboard only, then with touch in mind: targets,
   sticky hover, the software keyboard, safe areas.
3. List what could animate and run each candidate through the gate in
   [motion](motion.md). Expect to reject most on a daily-use tool.
4. Build what survives from the motion tokens, with its reduced-motion form.
5. Play it with `?motion=slow` and `?motion=reduce`, and interrupt it.

## Build quality

- Semantic controls with visible labels, focus styles and a predictable tab
  order; tokens and system components instead of literal values.
- Content-driven layout and breakpoints. Check narrow and wide viewports, long
  content, 200% zoom, light and dark themes, and the platform variants in scope.
- A device frame is presentation chrome; test the real viewport and scrolling
  inside it.
- Every visible string fills a slot from evidence or approved copy. Product UI
  follows the [content contract](content-contract.md).

## Critique, review and handoff

1. Serve the prototype (`pfui.py serve designs/<name>`, started in the
   background because it runs until stopped) and render every affected state at
   the target sizes and themes; the Sheet view shows them together.
2. Switch to the worst-case data set and fix what breaks
   ([stress test](stress-test.md)).
3. Run `pfui.py check designs/<name>` and fix its errors. Open the spec page
   beside the screens: every component and value on a screen is on the page,
   and the rules it states hold on every screen.
4. Run the [critique](design-quality.md#critique-protocol): answer its checks
   with evidence, fix blockers and the top issues, render again, and hand its
   questions to the reviewer.
5. For product UI, capture DOM copy per state URL with
   `scripts/collect_dom_content.js`, classify it in `content-inventory.json`,
   and list every local dependency (HTML, CSS, scripts, images, fonts,
   fixtures, copied system styles) in the matching `ui-contract.json` surface's
   `prototype.files`. Shared system styles are snapshotted inside the design
   folder so the reviewed result can be reproduced; production never imports
   the design folder.
6. Present the preview URL, the exact file, the scope and the checks that did
   not run, including motion and gestures that were not felt on a device. Keep
   `needs-review` until the user approves this version; a polished screenshot or
   a request for more changes is not approval.
