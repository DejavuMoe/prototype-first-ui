# Tooling reference

Everything here is optional, standard-library Python 3.9+ under
`<skill>/scripts/`. `pfui.py` is the front door, and the documents show every
command through it. Commands print human-readable output; `doctor`, `status`,
`check`, `shots`, `compare`, `lint` and `tokens check` also print stable JSON
with `--json`. Exit codes: 0 pass, 1 findings or failure, 2 usage error, 3
this machine cannot do it (`shots` with no usable browser). Nothing installs
packages, uploads files or binds beyond 127.0.0.1.

## Commands

| Command | Purpose |
|---|---|
| `pfui.py doctor [path] [--json]` | Git and repository state, browsers, automation (Playwright, adb, xcrun), detected stack (frameworks, component and motion libraries), platforms, token sources and design deliverables |
| `pfui.py status [root] [--json]` | Where each deliverable stands and how to resume: stop, review status per file, whether each approval still covers its files, who acts next (`waitingOn`: `user` or `agent`) and the next command |
| `pfui.py init <kind> [options]` | Scaffold `system`, `app` or `site` |
| `pfui.py serve [dir] [--port 8765]` | Static preview on 127.0.0.1 plus the review harness at `/__pfui/review.html` |
| `pfui.py shots <project> [--states ...] [--sizes ...] [--json]` | Screenshots of every state, size, theme and data set, with contact sheets |
| `pfui.py compare <prototype-shots> <production-shots>` | Screenshot pairs by file name, side by side, with the share of pixels that differ |
| `pfui.py check [root] [--final] [--strict] [--json]` | All applicable checks under a root |
| `pfui.py tokens check\|build\|ramp\|contrast ...` | DTCG token validation, contrast, platform builds, OKLCH ramps |
| `pfui.py lint [paths] [--platform P] [--strict] [--json] [--list-rules]` | Static design lint |
| `pfui.py content seed\|static-scan\|check ...` | Content inventory for product UI copy |
| `pfui.py approve <project> [--asset F] --evidence "..."` | Record the user's approval and fingerprint the files it covers ([review contract](design-review.md#recording-an-approval)) |
| `pfui.py gate review\|approval\|contract\|sources\|structure\|design-scope\|implementation-gate ...` | Product UI gates |
| `pfui.py scaffold --project-name N --project-slug S [...]` | `AGENTS.md`, `README.md` and `docs/product/constraints.md` templates; keeps existing files, never touches Git |

`<root>` defaults to `designs/` when it exists, otherwise the current folder.

## init

```sh
python <skill>/scripts/pfui.py init system --name "Harbor"
python <skill>/scripts/pfui.py init app --name "Harbor" --slug orders --platform ios --product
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
- `app` and `site` record `"stops": {"brief": null, "direction": null}` in
  `pfui.json`. Write the user's own words into each once they have answered;
  `status` shows the current stop and `check` fails on work that ran ahead of
  one. Pass `--change` for a change to an aligned product, which has no such
  stops.
- `app` adds state views (`ready`, `loading`, `empty`, `error`) and
  `fixtures.js` with `demo` and `worst` data sets; `site` is a content page.
  Both also get `system.html`, the gallery re-pointed at the prototype's own
  styles with a Language and a Product patterns section to fill
  ([the spec page](design-system.md#the-spec-page)).
- Other kinds copy `tokens.css`, `base.css` and `params.js` into `styles/` from
  `--system`, else `designs/system/`, else the starter. The copy is a snapshot
  so an approved prototype stays reproducible; `pfui.json` records its source.
- Every kind writes `pfui.json` and `design-review.json` (status `draft`).
  `--product` adds `ui-contract.json` for the product UI gate.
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

The harness is one toolbar over the page. At width **Fit** the prototype fills
the window with no frame; a fixed width (360-1920) shows it as a device. Use
the prototype directly: the harness follows the state and page it moves to.
The state picker (`/` or Ctrl+K) filters by name and groups long lists by the
prefix before the first hyphen, so name states `<screen>-<condition>`; `[` and
`]` step, `t` cycles theme, `s` toggles **Sheet**, which tiles every state at
390 and 1280px, loads tiles as they scroll into view and opens a tile on click.
A page with variants gets a **Variant** switch (`1`-`9`); a page that declares
data sets gets a **Data** select (`d` cycles); **Motion** (`m`) switches full,
slow and reduced; **Replay** (`r`) reloads the preview so entrances play again. Capture DOM content per state URL, never from the
harness page itself. `serve` blocks until stopped: start it as a background process (or
in another terminal), report its URL, and stop it (Ctrl+C or the host's stop
command) when the review ends.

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
  <project>/screenshots/production`.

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
pfui.py gate review --project-dir designs/<name>
pfui.py gate approval --project-dir designs/<name> --asset-path index.html
pfui.py gate contract --project-dir designs/<name> --phase approved --asset-path index.html
pfui.py approve designs/<name> --asset index.html --evidence "<the user's words>"
pfui.py gate implementation-gate --project-dir designs/<name> --asset-path index.html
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
