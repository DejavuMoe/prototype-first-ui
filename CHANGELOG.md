# Changelog

## 6.2.1 — 2026-12-04

Scope: the release package of 6.2.0 carried an earlier draft of one self-test and did not pass its own checks; commands that start the local server were slow on macOS.

- `tests/run_self_tests.py` is the version the 6.2.0 tools were verified with: the rendered-probe case expects the `missing-file` rule and no longer starts a socket server of its own.
- The local server no longer asks the resolver for this machine's own name when it binds. On macOS that could hold up every `serve`, `shots`, `submit` and `probe` for half a minute.
- `probe` waits for two frames for at most 0.2 seconds, where it could wait three seconds on a browser that draws none while headless.
- `PFUI_CAPTURE_TRACE=1` makes `probe` say on stderr when each step with the browser ends.
- Commands that start a browser in that case have four minutes instead of 45 seconds, for hosted runners that start one slowly.

## 6.2.0 — 2026-12-04

Scope: the rendered page is measured, not only its source; the same answer is available to a pipeline; a review can leave the machine.

- `pfui.py probe` opens every state of every page at phone and desktop width in one headless Chrome or Edge and reports, with the element's selector and visible text: a page that scrolls sideways, an image that does not load, a file the page asks for and does not get, a script error, text cut off with no ellipsis, and small controls close enough to be mis-pressed. `--record` keeps the findings in `review-log.json`, where the workbench pins them to the element; one already open is not recorded twice, and one that stops showing is named for an answer instead of being closed silently.
- `scripts/pfui_capture.py` drives the browser over the DevTools protocol with the standard library only. Nothing is installed, and it connects to nothing but the browser it started on 127.0.0.1.
- `pfui.py verify` runs `check` and `probe` on a project, or on every project under a folder, as one exit code. Without a browser it reports the rendered result as unmeasured and does not pass, unless `--no-probe` accepts the static checks alone. `assets/ci/woodpecker.yaml` and `assets/ci/github-actions.yml` run it when a push touches `designs/`.
- `pfui.py export` writes the review as a folder that opens without a server: the workbench, the project and its records, read-only. `--zip` also writes an archive.
- `pfui.py compare --fail-over PERCENT` exits 1 when a pair differs by more than that share of its pixels, differs in height, or has no partner.
- Fixed, found by the probe in the starter itself: the spec page scrolled sideways at phone width (the type specimen and the motion demo).
- Fixed: the state picker in the workbench opened one row tall, because it was placed before it was filled.
- Fixed: `status`, `check` and the workbench read a project copied into an output folder (`exports/`, `handoff/`, `screenshots/`) as a second project.

Upgrading: nothing is required. Existing spec pages keep the sideways scroll until the two rules are copied from the starter's `components.html` (`.doc-type` and `.doc-motion__row` under `max-width: 40rem`); `pfui.py probe` names it.

## 6.1.0 — 2026-12-04

Scope: the decisions a starter cannot make are asked for instead of defaulted, and a prototype answers when it is used.

- `pfui.py calibrate` holds six either/or taste questions in plain words (how much on one screen, how loud the emphasis, which edges, how much colour, whether things move, which lettering). Answers are kept in `pfui.json` and added to `designs/taste.md`; they narrow the directions and never replace the user's choice of one.
- New projects record `"brand": {"accent": null, "voice": null}`. `pfui.py brand` records each decision, `check` reminds of an open one from the language stop on, and `submit` refuses to present the language while the accent is undecided. Keeping the starter's colour on purpose is a decision and is recorded the same way.
- `pfui.py tokens accent --hue` re-colours the ramp the accent tokens point at, rebuilds the CSS and re-runs every declared contrast pair, naming any that no longer holds.
- `pfui.py tokens sync <project>` copies changed system styles into a project's `styles/`, records the source and names the approvals the new styles undo.
- `styles/kit.js`, the interaction kit: `data-kit-open`, `-close`, `-toggle`, `-goto`, `-toast`, `-pending` and `-tabs` wire dialogs, disclosure, state changes, confirmations, busy states and tabs from attributes. The starter pages load it; a design system folder without it still works as a source.
- Unfilled `{{slot}}` copy is drawn as a dashed placeholder in the rendered page. `check` still fails while one remains.
- `brief.md` keeps its instructions to the writer in an HTML comment, which the workbench does not show.

Upgrading: nothing is required. An existing project has no `brand` record and is not asked for one; add `"brand": {"accent": null, "voice": null}` to `pfui.json` to opt in. `pfui.py tokens sync <project>` adds `kit.js` to an existing project's `styles/`.

## 6.0.0 — 2026-12-04

Scope: review becomes a recorded exchange between the agent and the user instead of a link and a chat message, and the page it happens on is rebuilt.

- The review harness is replaced by a **review workbench** (`pfui.py serve`, at `/__pfui/`). It lists every project by whose move it is, shows one project in full (the four stops, the latest round, what changed since the round before as old and new screenshots side by side, screens, flows, comments, the brief, the history), and reviews one page with two bars: where you are and what you decide, then how you are looking at it. Every control is one component at one height on one centre line, bars never wrap, menus are drawn by the page, and the interface is in English and Chinese. `tests` measure the alignment in a real browser.
- The user comments by clicking the element they mean; the comment keeps the page, state, variant, data set, width and element and shows as a numbered pin. They approve, ask for changes, confirm the brief and choose a direction in the workbench. Those controls are the user's: an agent never presses them.
- Work reaches the user in **rounds**. `pfui.py submit` records what is presented, the agent's note and questions, screenshots of every state and what changed since the last round; `pfui.py feedback` lists the user's comments; `pfui.py resolve` answers each one. `review-log.json` holds rounds, comments and decisions and is written only by the tools.
- The rules that were prose are enforced: `submit` refuses while the brief or the direction is unrecorded, while a comment of the user's is open, or while `check` finds an error in what is shown; `approve` refuses while a comment is open, when the file changed after it was presented, and for a screen before the language is approved.
- `pfui.py stop` records the user's words at the first two stops; `brief.md` is a file in the project, written from a template, and its confirmation is refused while a section is unwritten.
- A project has a **rigor**: `sketch` (a look to react to), `standard` (stops, rounds, fingerprinted approval; the default) or `strict` (also `ui-contract.json`, the content inventory and the implementation gate). `pfui.py rigor` shows or changes it; an approval taken before a project became `strict` still stands.
- `pfui.json` is schema version 2: rigor, the recorded stops, `screens` and `flows`. `pfui.py screen add` creates a screen and lists it. JSON schemas for the project records are in `assets/schemas/`, and `check` validates against them.
- `pfui.py gate` subcommands take the project as an argument (`pfui.py gate implementation-gate designs/orders --asset index.html`). `--project-dir` and `--asset-path` still work.
- The server answers only requests that name it as 127.0.0.1 or localhost, accepts writes only from its own page with a per-run token, and has `--read-only`.

Upgrading: run `pfui.py migrate` once per repository (`--dry-run` shows what it would write). It upgrades `pfui.json` and leaves approvals as they are. Links to `/__pfui/review.html?page=...` still open the page. `init --product` is now `init --rigor strict`; the old flag is kept.

## 5.0.0 — 2026-12-04

Scope: each mode is one page an agent can finish and prove finished, the look at a result is taken by someone who did not build it, and a running product can be captured the same way as a prototype.

- `references/workflow.md` is now a router. Each of the twelve modes has a one-page playbook in `references/playbooks/`: what the agent owns and does not, the steps, a "Done when" list of conditions that can be checked, the report, and the next mode. `language` (the spec page and the finished key screen) is a mode of its own. Links to the old section anchors of `workflow.md` no longer resolve.
- The router ends with a table of what holds each rule: the command that checks it, or a plain statement that it is left to judgement.
- `validate_skill.py` fails when a playbook lacks its ownership line, `## Steps`, `## Done when`, `## Report` or `Next:`, or when the router does not link it.
- A second look ([harness adaptation](references/harness-adaptation.md#a-second-look)): where the host can start another agent, the rendered result is read by one that has not seen the brief, and its cold reading is compared with the intent. It never edits or approves. The report says who looked; a builder checking their own work says so.
- Directions can be built apart: each bet goes to its own agent with the brief and one bet, in its own `direction-<name>.html`, and the lead writes the tradeoff table from what was rendered. The choice stays with the user.
- A prototype built in the project's own stack is a first-class path, with rules: source under `designs/`, production never imports it, every state reachable by URL, and what the fingerprint does and does not cover.
- `ui-contract.json` surfaces may record `prototype.run` and `production.run`: the start command, the base URL and the path of each state. `pfui.py shots --production` captures the running product under the prototype's file names and lists the states with no production URL; a host that is not this machine needs `--allow-remote`.
- `pfui.py shots` writes to `<project>/screenshots/prototype` (production to `screenshots/production`) and puts the width last in each file name (`ready_worst_390.png`).
- The two defaults in `SKILL.md` that read as absolutes ("nothing is left as the browser drew it", "nothing keyboard-triggered animates") are stated as defaults, with the platform-native exception named.

Upgrading: update links that pointed at `workflow.md#...` sections. Nothing recorded in a project changes; a `run` record is optional and does not affect an existing approval.

## 4.1.0 — 2026-12-04

Scope: an agent that starts cold can resume the work, and an approval follows the content it covers instead of a commit.

- Approval is tied to content. `pfui.py approve <project> [--asset F] --evidence "..."` records the user's approval in `design-review.json` with a fingerprint: the SHA-256 of the reviewed file and of every prototype file its surface declares, plus a hash of the prototype mapping. It accepts a file only from `needs-review`, requires the user's words, moves the matching `ui-contract.json` surface to `approved`, and writes nothing when the contract, content inventory or source register is not ready.
- `pfui.py gate implementation-gate` no longer needs a design-only commit. It compares the files on disk with the fingerprint, so it gives the same answer after a squash merge, a rebase or a commit that also carries code, and it runs without Git. `--design-commit <sha>` remains as an optional stricter check, and is still required for an approval recorded before fingerprints existed.
- An edit after approval is caught everywhere: the gate closes, `pfui.py check` warns (an error with `--final`), and `pfui.py status` shows each approval as `current`, `changed` or `missing`.
- `pfui.py status` is a resume point: per file, who acts next (`waitingOn`: `user` or `agent`) and the next command with its arguments filled in.
- `pfui.py shots <project>` screenshots every state at each size, theme and data set with a local Chrome or Edge, names each file by what it shows (`ready_worst_390.png`) so `pfui.py compare` can pair it with production, writes `shots.json`, and packs the screenshots into contact sheets small enough to read in one look. Exit 3 means this machine cannot capture.
- `pfui.py scaffold` replaces calling `bootstrap.py` directly.
- Documents show every command one way, through `pfui.py`, with the skill folder written `<skill>`. `validate_skill.py` now fails on a command that does not exist, a script path that does not exist, `<skill-dir>`, or a direct call to a script that `pfui.py` wraps.
- CI also runs on macOS.

Upgrading: an existing `approved` record keeps working with `--design-commit`. To move it to a fingerprint, run `pfui.py approve <project> --asset <file>` when the files are demonstrably what the user approved; it keeps the recorded evidence.

## 4.0.0 — 2026-12-03

Scope: the skill now covers one thing end to end, the design and prototype of a product interface and its optimization, reasoned from how people perceive and act rather than a house style.

- `SKILL.md` opens with seven principles and enters by situation: an idea with no interface, an interface to improve, a full redesign, a product to bring under a prototype, and a change or drift on an aligned product.
- Surface modes (Operate, Persuade, Read, Experience) decide how type, density, colour, motion and novelty apply; "decide every axis" replaces aesthetic bans, and lists of AI tells are evidence for critique, not rules.
- The gate has two lanes: design changes still need a reviewed prototype and explicit approval; defect repairs (a standard already owed, with one correct answer) may go straight to production, minimally, in their own commit, listed in the report.
- New `shape` mode (a confirmed brief before any pixels) and `adopt` lifecycle (a baseline prototype that matches production, so later changes start in the prototype and `sync` catches drift).
- New [recipes](references/recipes.md): press, menu, tooltip, dialog, sheet with drag, carousel, toast, accordion, tabs, hold to confirm, group entrance, list add and remove, view swap, directional steps, a dependency-free spring. Plain HTML, CSS and JavaScript, with a table for carrying each into a framework.
- New [web platform](references/web-platform.md) reference: where a component comes from (project, native element, headless component, hand-built), a support policy, native elements to prefer, how view transitions, size animation and scroll snap meet the motion rules, forms, accessibility details and performance as experience.
- New [landing pages and copy](references/landing-page.md) reference: intake, structure, message match, a fact sheet that decides what a page may claim, copy tells with a device budget, and the competitor-swap test.
- [Data visualization](references/data-visualization.md) rebuilt around the monitoring question: problem rules written as numbers, the encoding ladder, intensity that grows toward the problem, delta semantics, stale, tiny and sample states, and a known-totals check.
- Critique protocol: check the evidence is valid, judge before reading lint output, audit the direction promise by promise, P0-P3 severity, classify a defect before fixing it, and verify fixes without starting a new hunt.
- Removed everything outside that scope: the `compose` and `visualize` modes, `pfui.py init deck` and `init doc`, the email lint medium and its five rules, the print, slide and email platform profiles, export detection in `doctor`, and the `bootstrap` history reset with its cleanup policy. `bootstrap.py` keeps only the non-destructive `scaffold`. Requests for decks, documents, print or email are declined as out of scope.
- New [motion](references/motion.md) reference: a gate that decides whether anything animates (frequency, purpose, function), then tool, properties, easing, duration, springs, interruption, choreography, reduced motion, performance, a motion audit that removes and reduces as well as adds, and a feel check.
- New [interaction](references/interaction.md) reference: feedback on press, capability-based input, overlay behavior, two-phase gestures (track 1:1, release with velocity), phone-browser fixes, and what each kind of prototype can prove.
- New [stress test](references/stress-test.md) reference: plausible worst-case data through the same boundary as demo data, a catalog, failure signatures with fixes, and truncate, wrap or clamp decisions.
- Exploration is now variant-based: named directions on a stated axis, each built to the same bar, reviewed one at a time at full size, handed over with a tradeoff table.
- The loop gains a Refine step (states, interaction, motion, stress test) and a new `optimize` mode for motion audits, interaction reviews, touch passes and stress tests of existing interfaces.
- Review harness: a Variant switch (`1`-`9`) for `[data-variant-view]`, a Data select (`d`) for sets declared in `<html data-fixtures>`, Motion full, slow 0.25x and reduced (`m`), and Replay (`r`). Matching URL parameters: `?variant=`, `?data=`, `?motion=`.
- Starter system: press feedback on buttons, `easing.out`, `easing.in-out`, `easing.sheet` and `duration.sheet` tokens (`easing.enter` renamed, the ease-in `easing.exit` removed), a reduced-motion floor that keeps colour and opacity transitions, `data-motion="reduce"` for previews, and touch defaults (no tap highlight, `touch-action: manipulation`, 16px fields on coarse pointers). The app scaffold ships `demo` and `worst` data sets.
- Design lint: `ease-in`, `scale-zero`, `motion-duration`, `layout-animation` and `hover-motion`, plus `raw-scale` for a literal font size, radius, duration or curve written beside a token scale.
- A new product or a redesign now stops four times for the user: the brief, the choice among two or three directions that differ in structure and in look (with a recommendation; the rejected ones are deleted and recorded in `foundations.md`), the language (spec page plus one finished key screen, approved before any second screen), and the screens. Prototypes are edited in place with Git as their history.
- No self-awarded verdicts: the critique no longer scores a design. It answers checks that have a yes-or-no answer with evidence and hands everything else to the reviewer as plain questions; the report gains "For you to judge".
- The four stops are checked: `pfui.py init app|site` records `stops` in `pfui.json` (`--change` skips them for a change to an aligned product), `status` shows the current stop, and `check` fails when directions precede a confirmed brief, rejected directions remain after the choice, a second screen exists before the language is approved, or the prototype is approved before its language.
- `pfui.py compare <prototype-shots> <production-shots>` pairs screenshots by file name, writes a side-by-side page and measures the share of pixels that differ.
- Chinese and bilingual interfaces: language declaration, font stack order, emphasis, tracking, size and line length, mixed text, label length across languages, locale formats, switching and copy authority, in [design quality](references/design-quality.md#chinese-and-bilingual-interfaces).
- No browser default look: native elements keep their behaviour and are drawn from the tokens. A new table in [web platform](references/web-platform.md#native-behaviour-never-the-default-look) covers selects (closed and open), checkboxes, radios, ranges, file, date and number inputs, scrollbars, selection, autofill, dialogs, tooltips, validation bubbles and `alert()`; a [select recipe](references/recipes.md#select) draws the open list where `base-select` is not available; the starter draws its own checkbox and radio, hands the select's open list to `base-select`, and styles selection, scrollbars, autofill and the file button; lint gains `default-control`. 48 rules.
- `SKILL.md` is shorter: the two reading tables are one, and limits that `pfui.py check` already enforces are no longer repeated as prose.
- A taste record (`designs/taste.md`, from `assets/taste.template.md`) keeps what the reviewer chose and rejected, in their words; it is read before directions are proposed and can be copied into a new project.
- Review in plain words: every review hands over the preview link, a change note with a state table, and questions that need no design vocabulary; vague reactions are turned into concrete candidates and confirmed. Production verification shows prototype and production as pairs per state with a difference list and a lane for each difference.
- The spec page: `pfui.py init app|site` writes `system.html` beside the screens, on the prototype's own styles. It opens with the language in words (the direction and the rules that hold on every screen), reads token values from the rendered page, plays durations and curves, and shows every component state and the patterns the product adds. It is built, reviewed and approved with the screens, and is the reference during implementation and sync. The gallery gains a Motion section; the starter gains `duration.spin` and `duration.pulse` so loops come from the scale too.
- `doctor` detects motion and component libraries (Motion, GSAP, Base UI, Vaul, Sonner, Reanimated).
- Critique rubric adds Motion and feel and "Decided, not defaulted" dimensions; the evaluation set replaces out-of-scope cases with motion, gesture, touch, variant, stress-test, lifecycle, platform and copy cases.

## 3.1.0 — 2026-11-30

- Review harness: a one-row toolbar with a searchable state picker (`/` or Ctrl+K) replaces the chip list; long state lists are grouped by the prefix before the first hyphen.
- At width Fit the prototype fills the window with no frame; only fixed widths draw a device frame.
- The harness follows state and page changes made inside the prototype, without reloading it and without changes to existing projects.
- Sheet loads tiles as they scroll into view and opens a tile on click.

## 3.0.0 — 2026-11-24

- Self-contained, project-local design skill for any file-capable agent; no other skill, editor or runtime has to be installed.
- One operating loop (orient, triage, direct, build, render and critique, deliver) with a fixed report separating verified from unverified work.
- Design quality standard: direction-setting, hierarchy, type, color and contrast, states, motion, accessibility, internationalization, anti-patterns of the generic AI look, and a scored critique rubric; new `critique` mode.
- Platform and medium profiles for web, iOS/iPadOS, Android, macOS, Windows, Linux, browser extensions, CLI/TUI, email, print, slides, TV, watch and spatial targets.
- `pfui.py` front door: `doctor`, `status`, `init` (system, app, site, deck, doc), `serve` with a localhost review harness and per-state URLs, and a one-command `check`.
- DTCG token pipeline with per-mode contrast checks, OKLCH ramp generation and builds to CSS, iOS asset catalogs and Swift, Android resources and Flutter.
- 46-rule static design lint covering names, focus, contrast, target sizes, type/color/radius/shadow discipline, motion, placeholders, assets and email.
- Accessible starter design system (203 tokens, 116 passing contrast checks across light and dark), components in cascade layers with platform and density adaptation, and scaffolds whose copy is left as explicit `{{slot}}` decisions.
- Project-owned design-review.json is the only approval record, with a whole-file `review` gate and upgrade guidance for 2.x projects.
- UI implementation gate checks all declared prototype files and current mappings, including binary assets.
- Revised behavior evaluations, rubric dimensions for craft and platform fit, and isolated self-tests for the new tools.
- Blind ablation of the skill's layers ([evals/ablation.md](evals/ablation.md)); its findings tightened triage routing to platform rules, the backend-only exit, token-source ownership, slot filling and approval carry-over.

## 2.1.0 — 2026-09-29

- UI audit, prototype, approval, implementation, and verification workflows.
- Versioned prototype approval through an external design skill.
- DOM content auditing and multimodal source tracking.
- Repository cleanup with verified recovery snapshots.
- English and Chinese usage guides.
- Validated ZIP releases through GitHub Actions.
