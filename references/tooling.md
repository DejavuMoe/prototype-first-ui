# Tooling reference

Everything here is optional, standard-library Python 3.9+ under
`<skill>/scripts/`. `pfui.py` is the front door, and the documents show every
command through it. Commands print human-readable output; `doctor`, `status`,
`check`, `shots`, `compare`, `feedback`, `lint` and `tokens check` also print stable JSON
with `--json`. Exit codes: 0 pass, 1 findings or failure, 2 usage error, 3
this machine cannot do it (`shots` with no usable browser). Nothing installs
packages, uploads files or binds beyond 127.0.0.1.

## Commands

| Command | Purpose |
|---|---|
| `pfui.py doctor [path] [--json]` | Git and repository state, browsers, automation (Playwright, adb, xcrun), detected stack (frameworks, component and motion libraries), platforms, token sources and design deliverables |
| `pfui.py status [root] [--json]` | Where each project stands and how to resume: rigor, stop, round, review status per file, whether each approval still covers its files, open comments, who acts next (`waitingOn`: `user` or `agent`) and the next command |
| `pfui.py init <kind> [options]` | Scaffold `system`, `app` or `site` |
| `pfui.py serve [dir] [--port 8765] [--open] [--read-only]` | Static preview on 127.0.0.1 plus the review workbench at `/__pfui/` |
| `pfui.py stop <project> brief\|direction --evidence "..." [--chosen NAME]` | Record the user's answer at the first two stops |
| `pfui.py submit <project> [--asset F ...\|--all] --note "..." [--question "..." ...] [--no-shots]` | Present a review round |
| `pfui.py feedback <project> [--all] [--json]` | The user's comments and the agent's own findings that are still open |
| `pfui.py resolve <project> <id ...> --note "..." [--decline]` | Answer comments after changing the prototype |
| `pfui.py comment <project> --text "..." [--asset F] [--by user\|agent]` | Record a comment the user gave in conversation, or a finding of your own |
| `pfui.py revise <project> [--asset F] --evidence "..."` | Record that the user asked for changes |
| `pfui.py screen add\|list <project> [id] [--title T] [--from page]` | Add a screen and list it in `pfui.json`; show screens and flows |
| `pfui.py rigor <project> [sketch\|standard\|strict]` | Show or change how much process the project carries |
| `pfui.py migrate [root] [--dry-run]` | Upgrade project records written before 6.0 |
| `pfui.py calibrate <project> [--answer axis=choice ...] [--words "..."] [--json]` | The six taste questions, and the user's answers |
| `pfui.py brand <project> [--accent "..."] [--voice "..."]` | The brand decisions a starter cannot make |
| `pfui.py shots <project> [--states ...] [--sizes ...] [--json]` | Screenshots of every state, size, theme and data set, with contact sheets |
| `pfui.py compare <prototype-shots> <production-shots> [--fail-over PERCENT]` | Screenshot pairs by file name, side by side, with the share of pixels that differ |
| `pfui.py probe <project> [--page F] [--sizes ...] [--target 24] [--record] [--json]` | Measure every rendered state in a headless Chrome or Edge |
| `pfui.py verify <project or folder> [--strict] [--no-probe] [--json]` | `check` and `probe` as one exit code, for a pipeline |
| `pfui.py export <project> [--out DIR] [--no-shots] [--zip]` | The review as a folder that opens without a server, read-only |
| `pfui.py check [root] [--final] [--strict] [--json]` | All applicable checks under a root |
| `pfui.py tokens check\|build\|ramp\|contrast\|accent\|sync ...` | DTCG token validation, contrast, platform builds, OKLCH ramps, re-colouring the accent, bringing a project's copy of the styles up to date |
| `pfui.py lint [paths] [--platform P] [--strict] [--json] [--list-rules]` | Static design lint |
| `pfui.py content seed\|static-scan\|check ...` | Content inventory for product UI copy |
| `pfui.py approve <project> [--asset F] --evidence "..."` | Record the user's approval and fingerprint the files it covers ([review contract](design-review.md#recording-an-approval)) |
| `pfui.py gate review\|approval\|contract\|sources\|structure\|design-scope\|implementation-gate ...` | Product UI gates |
| `pfui.py scaffold --project-name N --project-slug S [...]` | `AGENTS.md`, `README.md` and `docs/product/constraints.md` templates; keeps existing files, never touches Git |

`<root>` defaults to `designs/` when it exists, otherwise the current folder.

## init

```sh
python <skill>/scripts/pfui.py init system --name "Harbor"
python <skill>/scripts/pfui.py init app --name "Harbor" --slug orders --platform ios --rigor strict
python <skill>/scripts/pfui.py init site --name "Harbor" --slug launch --lang zh-CN
```

`--name` is the real product or brand name: it appears in page titles and brand
areas, so it is never a task label. `--slug` names the folder
(`designs/<slug>`).

- `system` writes `tokens.json` (source), `tokens.css` (generated),
  `base.css` (components in cascade layers, with press feedback, motion tokens,
  a reduced-motion floor and touch defaults), `params.js`, `components.html`
  (live gallery with contrast readouts, theme, density and platform switches)
  and `foundations.md`.
- `app` and `site` write `brief.md` from a template and record
  `"stops": {"brief": null, "direction": null}` in `pfui.json`. `pfui.py stop`
  fills each with the user's own words once they have answered; `status` shows
  the current stop, `submit` refuses to present past an open one and `check`
  reports work that ran ahead. Pass `--change` for a change to an aligned
  product, which has no such stops.
- `--rigor` sets how much process the project carries: `sketch` (no stops, no
  review record), `standard` (the default) or `strict`, which also writes
  `ui-contract.json` for the implementation gate. `--product` is the 5.x
  spelling of `--rigor strict`. `pfui.py rigor <project> <level>` changes it
  later and adds the records the new level needs; it never deletes one.
- `app` adds state views (`ready`, `loading`, `empty`, `error`) and
  `fixtures.js` with `demo` and `worst` data sets; `site` is a content page.
  Both also get `system.html`, the gallery re-pointed at the prototype's own
  styles with a Language and a Product patterns section to fill
  ([the spec page](design-system.md#the-spec-page)).
- Other kinds copy `tokens.css`, `base.css`, `params.js` and `kit.js` into
  `styles/` from `--system`, else `designs/system/`, else the starter. The copy
  is a snapshot so an approved prototype stays reproducible; `pfui.json`
  records its source, and `pfui.py tokens sync <project>` refreshes it.
- `app` and `site` also record `"brand": {"accent": null, "voice": null}`.
  Both are the user's decisions; see [taste and brand](#taste-and-brand).
- Every kind writes `pfui.json`; `standard` and `strict` projects also get
  `design-review.json` (status `draft`) and an empty `review-log.json`.
- User-facing copy is left as `{{slot}}` markers. Each is a content decision to
  fill from evidence or approved copy; `check` fails while any remain.
- Existing files are never overwritten. `--force` only allows a non-empty
  folder and adds missing files.

## serve and review URLs

`styles/params.js` maps URL parameters to the page, so every state, variant and
data set has a stable address for screenshots and DOM capture:

```text
index.html?state=empty&theme=dark&platform=android&density=compact
index.html?variant=dense&data=worst&motion=slow
```

| Parameter | Page markup | Effect |
|---|---|---|
| `state` | `[data-state-view="<id>"]` | Shows that state; the first is the default |
| `variant` | `[data-variant-view="<id>"]` | Shows that direction of an exploration; state views may repeat inside each variant |
| `data` | `<html data-fixtures="demo worst ...">` | Sets `data-fixture` on the root and reports the set in the `pfui:params` event, so the page can read `window.FIXTURES[set]` |
| `motion` | none | `slow` plays CSS and Web Animations at quarter speed (script-driven frames are not affected); `reduce` sets `data-motion="reduce"`, which the starter styles treat like the reduced-motion preference |
| `theme`, `density`, `platform` | none | Set the matching root attribute |

Switching is instant by design: review chrome never animates the thing under
review.

### The review workbench

`serve` prints two addresses: `Preview:` is the folder itself, and `Review:`
is the workbench at `/__pfui/`, which is the one to give the user. It follows
the browser's language (English or Chinese) and has three views:

- **Projects.** Every design project under the folder, grouped by whose move
  it is, with the one action that follows.
- **One project.** The four stops, the latest round with your note and
  questions, what changed since the round before as old and new screenshots
  side by side, every screen, the declared flows, all comments, the brief and
  the history of decisions.
- **One page under review.** The first bar says where you are and holds the
  decisions; the second holds how you are looking at it. At width **Fit** the
  prototype fills the window with no frame; a fixed width (360-1920) shows it
  as a device. Use the prototype directly: the workbench follows the state and
  page it moves to. The state picker (`/` or Ctrl+K) filters by name and groups
  long lists by the prefix before the first hyphen, so name states
  `<screen>-<condition>`; `[` and `]` step, `t` cycles theme, `s` toggles **All
  states**, which tiles every state at 390 and 1280px and opens a tile on
  click. A page with variants gets a **Variant** switch (`1`-`9`); a page that
  declares data sets gets a **Data** menu (`d` cycles); **Motion** (`m`)
  switches full, slow and reduced; **Replay** (`r`) reloads the preview so
  entrances play again; `?` lists the keys.

The user comments by pressing `c` (or **Point at the page**) and clicking the
element they mean: the comment records the page, state, variant, data set,
width and the element, and shows as a numbered pin there. **Approve** and
**Request changes** in the first bar record the decision with the round, the
time and their words; at the first two stops the same bar offers **Confirm the
brief** and **Choose this direction**. Those controls belong to the user. An
agent that drives a browser never presses them, and never records through the
command line a decision the user did not give.

The page updates by itself when a file or a record changes. It accepts writes
only from its own page on 127.0.0.1, with a token that lasts as long as the
server runs; `--read-only` shows everything and accepts nothing. Links written
for the 5.x harness (`/__pfui/review.html?page=...`) still open the same page.

Capture DOM content per state URL, never from the workbench page itself.
`serve` blocks until stopped: start it as a background process (or in another
terminal), report its `Review:` address, and stop it (Ctrl+C or the host's
stop command) when the review ends.

## The interaction kit

`styles/kit.js` makes a prototype answer when it is used, from attributes
alone. It is prototype-only, like `params.js`.

| Attribute | On press |
|---|---|
| `data-kit-open="<dialog id>"` | Opens that `<dialog>` as a modal; a press outside closes it, and focus returns to the opener |
| `data-kit-close` | Closes the `<dialog>` it sits in |
| `data-kit-toggle="<id>"` | Shows or hides that element and keeps `aria-expanded` true to it |
| `data-kit-goto="<state>"` | Moves to another state of the page, so a flow can be walked by using it |
| `data-kit-toast="Text"` | Confirms in the page's live region (`data-kit-tone` sets the tone) |
| `data-kit-pending="900"` | Shows the control as busy for that long, then runs the others |
| `data-kit-tabs` | On the element holding a `role="tablist"` and its panels: selection, arrow keys, Home and End |

One control may carry several: a save button with `data-kit-pending`,
`data-kit-close` and `data-kit-toast` waits, closes its dialog and confirms.
Nothing reaches a server; say in the change note what is simulated. The kit
also draws every unfilled `{{slot}}` as a dashed placeholder, so undecided copy
reads as a gap and not as text. `check` still fails while one remains.

## Taste and brand

```sh
pfui.py calibrate designs/orders
pfui.py calibrate designs/orders --answer density=dense --answer shape=soft --words "I want everything at once"
pfui.py tokens accent --hue 150 --chroma 0.14        # designs/system/tokens.json
pfui.py tokens sync designs/orders
pfui.py brand designs/orders --accent "Their green, hue 150" --voice "Plain and brief"
```

- `calibrate` prints six questions with two answers each (how much on one
  screen, how loud the emphasis, which edges, how much colour, whether things
  move, which lettering). Ask the ones `designs/taste.md` does not already
  answer, in the user's language, both options in plain words; better still,
  show the two options. An answer is one of the two, or `other: <their words>`.
  Answers go to `pfui.json` (`calibration`) and as rows into `designs/taste.md`.
  They narrow the directions; they never replace the stop where the user picks
  one.
- `tokens accent` re-colours the ramp the accent tokens point at from an OKLCH
  hue, rebuilds `tokens.css` and re-runs every declared contrast pair. When a
  pair no longer holds it says which, and exits 1: re-point that token to
  another step, or lower `--chroma`. `--dry-run` shows the ramp and writes
  nothing.
- `tokens sync <project>` copies system styles that differ into the project's
  `styles/`, updates the source record in `pfui.json`, and names every
  approval the new styles undo. `--dry-run` only lists the files.
- `brand` shows or records the two decisions. `submit` refuses to present the
  language (`system.html`) while the accent is undecided, because a language
  judged in a colour nobody chose is judged wrongly; keeping the starter's
  colour on purpose is a decision too, and is recorded the same way.

## Review rounds

```sh
pfui.py stop designs/orders brief --evidence "Yes, but leave out refunds."
pfui.py stop designs/orders direction --chosen quiet --evidence "The quiet one, with the dense table."
pfui.py submit designs/orders --asset system.html --note "The language: ..." --question "Is the accent too loud?"
pfui.py feedback designs/orders
pfui.py resolve designs/orders c3 c4 --note "Rows are 44px now; the total moved above the table."
pfui.py resolve designs/orders c5 --decline --note "The filter stays: the brief names it as the main job."
pfui.py submit designs/orders --asset index.html --note "..."
```

- `stop` refuses while `brief.md` still has a section marked as not written,
  and refuses a direction before the brief is confirmed.
- `submit` opens a round. It records the files presented and their content
  hashes, your note and questions, which files changed since the round before,
  and, with Chrome or Edge present, a screenshot of every state at 390 and
  1280px under `screenshots/rounds/<n>/`, each compared with the same shot of
  the round before. It sets the files to `needs-review`. It refuses, and
  writes nothing, while a stop is unrecorded, while a comment of the user's is
  still open, or while `check` finds an error in what is being shown (the
  language not being approved yet does not block presenting the language).
  `--no-shots` skips the screenshots and says so in the round.
- `feedback` prints what is waiting for you: the user's open comments with
  where each points, then your own open findings. `--all` adds the answered
  and closed ones.
- `resolve` records what you changed for each comment. The comment then shows
  in the workbench as answered, and the user closes or reopens it. `--decline`
  answers without changing, and needs the reason.
- `comment --by agent --severity p1` records a finding of your own from the
  critique, so it sits beside the user's comments instead of in chat.
- `approve` and `revise` record a decision the user gave in conversation.
  Approval is refused while one of their comments on the file is open, when
  the file changed after it was presented, and for a screen while the
  language (`system.html`) is not approved. Approval closes the answered
  comments on the file.
- `review-log.json` holds all of this and is written only by these commands
  and the workbench. Never edit it by hand; `check` validates it against its
  schema and reports an approval that no round ever presented.

## shots

```sh
pfui.py shots designs/orders
pfui.py shots designs/orders --states ready,empty --themes light,dark --data worst
pfui.py shots designs/orders --page system.html --sizes 1280x800 --no-sheet
pfui.py shots designs/orders --production
```

Serves the project on 127.0.0.1 for the length of the run and drives a local
Chrome or Edge without a window. By default it takes every state of
`index.html` at 390x844 and 1280x800 for each data set the page declares, in
the page's own theme. Into `<project>/screenshots/prototype` (or `--out`) it
writes:

- one PNG per combination, named by what it shows: `ready_worst_390.png`,
  `dense_empty_dark_demo_1280.png` (variant, state, theme, data set, then
  width);
- `shots.json`: each file with its URL, requested and rendered size, and any
  failure;
- `sheet-1.png`, ...: contact sheets with every screenshot at 0.3 scale under
  its label, each sheet at most 1560px on an edge.

Read a sheet first to find a state that broke, clipped or went blank, then open
only those screenshots at full size. A sheet shows layout, not detail: text,
contrast and alignment are judged on the full screenshot, and motion,
interaction and scrolling are not in a screenshot at all. The viewport is
captured, not the whole scroll height. Exit 3 means no usable browser: say the
rendered result was not seen. In a container or as root, add `--no-sandbox`.

### Capturing a running product

A surface in `ui-contract.json` may record how each side is started and where
each state lives:

```json
"production": {
  "run": {
    "start": "pnpm dev",
    "baseUrl": "http://127.0.0.1:5173",
    "states": { "ready": "/orders", "empty": "/orders?fixture=empty", "ready_worst": "/orders?fixture=worst" },
    "notes": "Sign in as the seeded demo user first."
  }
}
```

A key of `states` is the screenshot name without its width (`ready`,
`ready_worst`, `empty_dark`), so both sides produce the same file names.

- `pfui.py shots <project> --production` captures those URLs into
  `<project>/screenshots/production`. It does not start the product: run
  `start` yourself and keep it running. Exit 3 when the base URL does not
  answer.
- Its report lists `unmapped`: prototype states with no production URL. Those
  were not compared; say so.
- `prototype.run`, in the same form, is for a prototype built in the project's
  own stack ([build medium](ui-design.md#choose-the-build-medium)); `shots`
  then captures those URLs in place of the static page.
- `--surface <id>` picks the surface when the contract has several.
- A base URL that is not on this machine is refused unless `--allow-remote` is
  passed; pass it only when the user named that host. Never record a URL that
  carries a token or a password.
- Then `pfui.py compare <project>/screenshots/prototype
  <project>/screenshots/production`. With `--fail-over 2` it exits 1 when a
  pair differs in more than 2% of its pixels, differs in height, or has no
  partner; the number is a tripwire for a pipeline, never the verdict on
  whether the two match.

## probe, verify and export

```sh
pfui.py probe designs/orders
pfui.py probe designs/orders --page index.html --states ready,empty --sizes 390x844
pfui.py probe designs/orders --record
pfui.py verify designs
pfui.py export designs/orders --zip
```

`probe` opens every state of every page, at phone and desktop width, in one
headless Chrome or Edge, and measures what a static rule cannot see. Nothing is
installed and nothing leaves 127.0.0.1.

| Rule | Severity | Reported when |
|---|---|---|
| `page-overflow` | P1 | The page scrolls sideways; names the innermost element, or the text, that reaches past the edge |
| `broken-image` | P1 | An `<img>` did not load |
| `missing-file` | P1 | The page asks for a stylesheet, script, font or image and does not get it |
| `script-error` | P1 | The page raised an error while it loaded |
| `clipped-text` | P2 | Text is cut off by its box with no ellipsis and no line clamp |
| `small-target` | P2 | A control is smaller than `--target` (default 24 CSS px) on a side *and* another control lies within that distance of its centre |

- A checkbox or radio is measured with its label, and a link inside a sentence
  is not measured: both follow WCAG 2.2 target size. Pass `--target 44` for a
  touch-first product.
- Each finding carries the element's selector, its visible text, and the states
  and widths it shows in. It is where to look, not a verdict: fix what is
  wrong, and say why for any you leave.
- `--record` keeps new findings in `review-log.json` as `probe` items, which
  the workbench pins to the element under "AI checks". A finding already open
  is not recorded twice. One that no longer shows is named, and stays open
  until you answer it with `pfui.py resolve`.
- `--states`, `--variants` and `--data` narrow one `--page`; `--themes` adds
  light and dark.
- Exit codes: 0 nothing found, 1 findings, 2 a wrong argument, 3 no browser or
  nothing rendered. On 3 the rendered result is unmeasured; say so.

`verify` runs `check`, then `probe`, on one project or on every project under
a folder, and answers with one exit code. It fails on a check error or a P1
finding; `--strict` makes check warnings and P2 findings fail too. Without a
browser it exits 3 and does not pass on the static checks alone, unless
`--no-probe` says that is accepted. It never gives or changes an approval.
`assets/ci/woodpecker.yaml` and `assets/ci/github-actions.yml` run it when a
push touches `designs/`; copy the one that fits and set `PFUI` to where the
repository keeps the skill.

`export` writes `<project>/exports/review/`: the workbench, a copy of the
project and its records, opened from `index.html` with no server. Nothing can
be written from it, and comment pins are not drawn (a browser does not let a
page opened from disk look inside another). An earlier export in the same
place is replaced; any other non-empty folder is refused. It carries the
comments and screenshots as they are, so read what it holds before sending
it. `--no-shots` leaves the screenshots out, and `--zip` also writes
`review.zip`.

## check

Finds and validates, under the root:

- `design-review.json`: statuses, unique paths, approval evidence only when
  approved, files exist, and whether each approved file and its dependencies
  still match the fingerprint (a warning while drafting, an error with
  `--final`).
- `ui-contract.json`: draft-phase rules, or approved-phase with `--final`.
- `design-sources.json`: roles, trust, permissions, sanitization.
- `content-inventory.json`: gaps are warnings while drafting, errors with
  `--final` (which also requires a rendered-DOM capture).
- `tokens.json` / `*.tokens.json`: structure, aliases, declared contrast pairs
  in every mode, and whether a generated `tokens.css` beside it is stale.
- HTML, CSS and JS: the design lint, per deliverable with its `pfui.json`.

It ends with what static checks cannot verify. A pass is a floor, not
approval or visual sign-off.

## Design tokens (DTCG)

Source files follow the W3C Design Tokens Community Group format: a token is an
object with `$value`; groups may set `$type` for their children; aliases are
`"{group.token}"`. Colors may be hex strings or `{"colorSpace": ..., "components":
[...]}` objects (srgb, hsl, hwb, oklab, oklch, display-p3; others need a `hex`
fallback). Dimensions accept `"16px"`/`"1rem"` or `{"value": 16, "unit": "px"}`.

Conventions this tool adds (other DTCG tools ignore them):

```json
{
  "$extensions": {"contrast": [{"fg": "color.text.primary", "bg": "color.bg.surface", "min": 4.5}]},
  "color": {
    "$type": "color",
    "bg": {"surface": {"$value": "{color.neutral.0}", "$extensions": {"mode": {"dark": "{color.neutral.950}"}}}}
  }
}
```

- `$value` is the default mode. Other modes live in `$extensions.mode`. A mode
  named `axis:value` (for example `density:compact`) targets
  `[data-density="compact"]`; plain names target `[data-theme]`, and `dark`
  also follows the OS setting when no theme is forced.
- `--overlay dark=tokens.dark.json` merges a per-mode file instead.
- Contrast pairs are checked in every theme mode; `over` names the backdrop for
  a translucent background.

```sh
pfui.py tokens check designs/system/tokens.json
pfui.py tokens build designs/system/tokens.json --out designs/system --format css
pfui.py tokens build tokens.json --out build/tokens --format css,json,ios,android,flutter
pfui.py tokens ramp --name brand --hue 160 --chroma 0.14 [--format css]
pfui.py tokens contrast "#6b6f75" "#ffffff"
pfui.py tokens contrast color.text.tertiary color.bg.subtle --tokens tokens.json --mode dark
```

| Format | Output |
|---|---|
| `css` | `tokens.css`: custom properties; aliases stay `var()` references; dark block plus OS media query; `--resolve` inlines values |
| `json` | `tokens.resolved.json`: every token resolved per mode |
| `ios` | `ios/DesignTokens.xcassets` color sets with dark appearances, `ios/DesignTokens.swift` (colors, metrics in pt, durations) |
| `android` | `android/values/colors.xml`, `values-night/colors.xml`, `dimens.xml` (dp; sp for font sizes), `integers.xml` |
| `flutter` | `flutter/design_tokens.dart`: `DesignColors`, `DesignColorsDark`, `DesignMetrics`, `DesignDurations` |

Generated platform files are build output: compile them in the target project
before relying on them, and never edit them by hand.

## pfui.json

Per-deliverable settings read by `lint`, `check`, `status` and `serve`:

```json
{
  "schemaVersion": 1,
  "kind": "app",
  "platform": "ios",
  "medium": "ui",
  "system": {"source": "designs/system", "copiedOn": "2026-11-24", "files": ["styles/tokens.css", "styles/base.css", "styles/params.js"]},
  "lint": {"disable": [], "severity": {"raw-color": "error"}, "ignore": ["vendor/**"]}
}
```

`platform`: web, desktop, ios, android (sets target sizes). `medium`: ui or
site.

## Design lint rules

`pfui.py lint --list-rules` prints all rules with default severities.

| Area | Rules |
|---|---|
| Document and semantics | html-lang, doc-title, viewport-zoom, viewport-missing, missing-main, heading-skip, duplicate-id, aria-reference |
| Names and labels | control-name, field-label, img-alt, ambiguous-link |
| Native controls | default-control |
| Keyboard and focus | positive-tabindex, static-click, outline-removed, no-focus-style, hover-only |
| Visual system | raw-color, raw-scale, font-size-scale, font-size-min, font-family-count, font-size-px, radius-scale, shadow-scale, z-index-scale, spacing-grid, important-overuse |
| Contrast and themes | low-contrast, color-scheme |
| Motion | reduced-motion, transition-all, ease-in, scale-zero, motion-duration, layout-animation, hover-motion, autoplay-media |
| Targets | touch-target (24px web/desktop, 44 iOS, 48 Android) |
| Content hygiene | placeholder-text, filler-copy, emoji-icon, gradient-text, inline-style |
| Assets | missing-asset, remote-asset |
| Data | table-header |

The motion rules catch what a file can show: an `ease-in` keyword or an
ease-in shaped `cubic-bezier`, `scale(0)` anywhere including keyframes, finite
non-linear durations over 500ms, transitions on layout properties and hover
transforms outside `@media (hover: hover)`. Whether something should animate at
all, and how it feels, is review work ([motion](motion.md)).

Disable rules or change severities in `pfui.json` rather than suppressing them
inline: HTML comments are part of the rendered content contract.

## Content capture (product UI)

1. Serve the prototype and open each state URL.
2. Evaluate `scripts/collect_dom_content.js` in the page, then call
   `window.__prototypeFirstUICollectDOMContent()`; save the JSON outside the
   repository until reviewed.
3. `pfui.py content seed --capture state-ready.json --capture state-empty.json
   --profile operational-strict --brief-file brief.txt --output
   designs/<name>/content-inventory.json`
4. Classify every string, then `pfui.py content check --inventory ...`.

Without a browser, `pfui.py content static-scan --root designs/<name> --output
static.json` feeds `seed` instead, and `content check --allow-static` accepts
the result as an explicitly provisional review; it is never final sign-off.

## Workflow gates (product UI)

```sh
pfui.py gate design-scope --repo .
pfui.py gate review designs/<name>
pfui.py gate approval designs/<name> --asset index.html
pfui.py gate contract designs/<name> --phase approved --asset index.html
pfui.py approve designs/<name> --asset index.html --evidence "<the user's words>"
pfui.py gate implementation-gate designs/<name> --asset index.html
```

- `design-scope` allows `designs/**`, `docs/ui/**` and this skill's own
  project-local install folder; add `--allow-constraints` or `--allow-agents`
  only when the user asked to change `docs/product/constraints.md` or
  `AGENTS.md`.
- Approval needs both records: the asset `approved` with evidence and a
  fingerprint in `design-review.json`, and the matching `ui-contract.json`
  surface `status` set to `approved` (`implemented` after it ships).
  `pfui.py approve` writes both.
- `implementation-gate` compares the files on disk with the fingerprint and
  needs no Git history. `--design-commit <sha>` adds the stricter check that
  the approval sits in a design-only commit.

See [workflow](workflow.md) and [review contract](design-review.md).
