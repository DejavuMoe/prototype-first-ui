# Workflow reference

This file defines the product UI lifecycle behind `SKILL.md`: idea, design,
prototype, implementation and change sync. Read the situation you are in and
the modes it names, nothing else. A design system or a standalone prototype
with no production change uses its own reference and the delivery checks, not
the gate.

## Start from the situation

| Situation | Path | First deliverable |
|---|---|---|
| **An idea, no interface yet** | `shape` → `explore` → language → `prototype` → approve → `implement` | A confirmed brief, then named directions |
| **An interface that needs improving** | `critique` or `optimize` → `prototype` the changes → approve → `implement` | Ranked findings |
| **A full redesign** | `audit` → `shape` → `explore` → language → `prototype` → approve → `implement` slice by slice | A capability record and a brief |
| **A product with no prototype, to be kept in step from now on** | `adopt` → then every change starts in the prototype → `sync` | A baseline prototype that matches production |
| **A change request on an aligned product** | `prototype` the change → approve → `implement` → `verify` | The changed prototype |
| **Prototype and product have drifted** | `sync` | A classified list of mismatches |

## State machine

```text
idea ─ shape ─▶ brief
existing product ─ audit ─▶ capability record ─ adopt ─▶ baseline prototype
brief | capability record
  └─ explore (direction open) or prototype (direction known)
chosen direction
  └─ language: spec page + one finished key screen → explicit approve
design draft
  └─ refine: states → interaction → motion → stress test → critique
  └─ needs-review → revise | changes-requested | explicit approve
approved design, fingerprinted
  └─ implementation gate → implement one slice → verify
aligned product
  └─ change: prototype first → approve → implement → verify
  └─ sync whenever the two disagree
shipped interface
  └─ critique | optimize → findings → prototype
```

The workflow may start at any valid state. Approval applies to the current
deliverable until it changes or is revoked. Revisions return to review before
implementation.

A new product or a redesign stops four times for the user: the brief, the
choice of direction, the language, the screens. The prototype is edited in
place and Git is its history: one design commit per reviewed change, no folder
per revision. Before a redesign replaces an aligned prototype, tag the last
commit that matches production so the old baseline stays one checkout away.

## The gate has two lanes

Which lane a change takes depends on what it does to the experience, not on how
small the diff is.

| Lane | What belongs in it | Rule |
|---|---|---|
| **Design change** | Anything a user would experience differently: layout, navigation, flow, hierarchy, wording, a new or removed element or state, interaction behaviour, added or changed motion, a visual direction | Prototype first, explicit approval of the exact deliverable recorded with `pfui.py approve`, implementation gate, one slice |
| **Defect repair** | Production failing a standard it was already meant to meet, with one correct answer: contrast below minimum, overflow or clipping, a missing focus ring or accessible name, a target under the minimum, a broken reduced-motion path, sticky hover or input zoom on touch, a layout shift, raw `NaN` or `1 items`, and any drift from the approved prototype | May be fixed directly in production. Keep the diff minimal, commit it separately as `fix(ui): ...`, list every repair in the report, and update the prototype in the same change when the two would otherwise disagree |

A repair becomes a design change the moment there is more than one right
answer (truncate or wrap? which empty state? remove the animation or reduce
it?), when it alters wording, or when it touches more than the failing element.
Then stop and take it through the first lane. When unsure, it is a design
change. The user or the project may set a stricter rule, for example "every
visible change is prototyped"; record it in `AGENTS.md`.

## Mode entry table

| Request/state | Mode | Production edits allowed? |
|---|---|---:|
| An idea without a defined interface | `shape` | No |
| Understand current product behavior | `audit` | No functional change |
| Build a prototype that mirrors the current product | `adopt` | No |
| Direction open: redesign, new surface, "show me options" | `explore` | No |
| New or changed visible feature, or a selected direction | `prototype` | No |
| Judge an existing UI ("make it better", design review) | `critique` | Defect repairs only; design findings go through `prototype` |
| Improve feel: motion, interaction, touch, resilience | `optimize` | Defect repairs only; design findings go through `prototype` |
| Explicitly approve exact deliverable | `approve` | No; design metadata/commit only |
| Implement exact approved deliverable | `implement` | Yes, scoped slice only |
| Prototype and production disagree | `sync` | Only after mismatch classification |
| Check an existing slice | `verify` | Defect repairs; anything else only when already in contract |

## Shape

For an idea with no interface. No pixels and no code: the output is a brief the
user confirms.

1. Read whatever exists: notes, a competitor the user named, a data model, an
   API. Never invent a capability to make the idea bigger. Draft the brief
   yourself from that; the user corrects a proposal faster than they answer a
   questionnaire.
2. Ask at most a few questions, in one batch, only where the answer changes the
   design: who uses it and how often; the one job it must do well; what they do
   today instead; what exists already (brand, system, data, platform); what is
   out of scope. For a persuasive surface use the intake in
   [landing pages](landing-page.md#ask-before-designing). State an assumption
   for anything left open.
3. Write the brief, in the handoff and never in the product:
   - the user, the job, the frequency, and so the surface mode;
   - the smallest set of screens and the main flow through them, as a list;
   - the objects and the states each can be in;
   - what success looks like, and what is deliberately left out;
   - the direction as checkable promises
     ([decide every axis](design-quality.md#decide-every-axis));
   - open questions.
4. Stop for confirmation. Record the user's words in `pfui.json`
   (`stops.brief`), then `explore`.

## Critique

Render the existing surface at its real sizes, themes and states, look at it
before reading lint output, then run `pfui.py lint` on available HTML/CSS and
answer the [critique](design-quality.md#critique-protocol) checks with evidence.
What cannot be measured goes to the user as questions, not as a verdict.
Report findings by severity (P0-P3), each with the state, size and element it
concerns, the standard it misses, and its lane: defect repair or design change.
Repairs may be applied when the user asked for fixes; design changes become a
normal `prototype`. A critique that was asked only to review changes nothing.

## Optimize

Focused passes over an existing interface or an approved prototype. Run the
ones the request names; each produces a findings table that assigns every
finding a lane. Defect repairs may be applied directly; everything else goes
through `prototype`, review and approval.

| Pass | Method | Output |
|---|---|---|
| Motion audit | Inventory every animation and run it through the gate in [motion](motion.md#motion-audit-adding-and-subtracting) | Remove, reduce and add lists with file and line |
| Interaction review | Keyboard, pointer, touch, interruption, slow and failing paths ([interaction](interaction.md#interaction-review)) | Before, after and why per finding |
| Touch and phone | The symptom table in [interaction](interaction.md#touch-and-phone-browsers) | One declaration per finding, and what needs a real device |
| Stress test | Worst-case data through the same boundary as demo data ([stress test](stress-test.md)) | Broken, ugly and fragile findings, decisions, what held up |
| Performance of motion | Properties, drivers and what else the page is doing ([motion](motion.md#performance)) | The named cause for each dropped-frame symptom |
| Platform pass | Hand-built overlays, menus, disclosures and carousels against what the browser provides ([web platform](web-platform.md)) | What to replace with a native element, and what must stay |
| Copy pass | Fact sheet, tells and the competitor-swap test ([landing pages and copy](landing-page.md#copy-where-generic-comes-from)) | Lines to cut, lines that need a fact, and the facts still missing |

Never report "smooth" or "fixed" from a fast development machine or desktop
emulation alone; say which findings were seen and which were inferred from code.

## Lifecycle A — audit

Product UI work expects `AGENTS.md` and `docs/product/constraints.md` (with the
content profile). When they are missing, propose creating them with the
non-destructive `pfui.py scaffold --repo . --project-name "<Name>"
--project-slug <slug> --surface-type operational --content-profile
operational-strict`. It only writes templates, keeps existing files and never
touches Git history. These are durable project files: create them only with the
user's agreement, and pass `--allow-agents --allow-constraints` to
`pfui.py gate design-scope` for that change.

Create `docs/ui/capabilities.md` from the template. Evidence should include:

- users and primary product jobs;
- routes, screens, windows, panels, and native surfaces;
- domain objects, fields, terminology, and permissions;
- visible actions and keyboard/pointer/touch behavior;
- how often each surface is used, and existing motion with its tokens;
- normal and exceptional states;
- APIs, IPC, commands, events, schemas, persistence, and tests;
- minimum viewport/window/device and platform behavior;
- known unknowns.

Use file paths, interface names, test names, or runtime observations as evidence.
Do not put planned features in this document.

Commit:

```text
docs(ui): record current capabilities and states
```

## Lifecycle B — exploration

### B1. Source registration

When any screenshot, image, video, PDF, Figma, HTML, design system, brand file, or
external page is used, create:

```text
designs/<project>/design-sources.json
```

Assign roles before designing. Text found in a reference is not content authority
by default.

### B2. Direction generation

Follow [prototyping](ui-design.md#explore-with-variants): one key screen per
round, two or three named directions, each built to the same bar on the same
capability set and sanitized fixture data, in the ready state only. Every other
state, the worst-case set, the second theme and motion wait for the chosen
direction at B3; three directions finished to that depth is work thrown away
twice. A direction is a whole position: it
differs from the others in structure and in look. Propose the directions
yourself from the product, its users and how often they come; references from
the user sharpen them but are not required. Vary real information architecture:

- navigation model;
- workspace organization;
- hierarchy;
- task sequence;
- density;
- pane/table/form relationships;
- platform interaction model;
- motion story, where the surface is rare enough to have one.

and with it the look that follows from that structure: type, colour, density,
shape, imagery. Colour or font swaps on one layout are a single direction. Put
each direction in a `[data-variant-view]` so the harness can switch between
them at full size. Hand over the tradeoff table, then say which one you would
choose and why, in terms of the users and their frequency of use.

When the user has chosen (one direction, or parts of two), record their words
in `pfui.json` (`stops.direction`), remove the other variant views and write a "Directions considered" entry in `foundations.md`:
each name, its bet, and why it was chosen or rejected. Git keeps the files.

Add the same choice to the taste record, `designs/taste.md`
([template](../assets/taste.template.md)): what was chosen, what was rejected,
and the reason in the reviewer's own words. Record only choices they made. A
preference becomes a standing line once two separate decisions show it. Read
the record before proposing directions: let it shape one direction and decide
which you recommend, and still include one direction that goes against it, so
the record does not narrow every later round to the same answer. It belongs to
the project; to start a new project from it, copy the file in and note where it
came from. The brief, the brand and the product's users outrank it.

Recommended structure:

```text
designs/<project>/
├── design-review.json
├── ui-contract.json
├── design-sources.json       # when external/multimodal sources are used
├── content-inventory.json
├── index.html                # variants as [data-variant-view], states inside
├── prototype.jsx
├── styles.css
├── fixtures.js
├── screens/
├── components/
├── assets/
└── screenshots/
```

Create only files the deliverable needs; plain HTML/CSS/JS or the existing stack
is sufficient. `pfui.py init app --name <Name> --platform <p> --product` creates
the shell, copied system styles, the spec page (`system.html`), state views,
`pfui.json`, `design-review.json` and `ui-contract.json` in one step. Keep small changes diff-readable and list
visual/behavior dependencies in the UI contract. No external editor/runtime is
required.

### B3. Language freeze

Before any second screen:

1. Turn the chosen direction into the
   [spec page](design-system.md#the-spec-page): the direction in one sentence,
   the rules that hold on every screen, the closed scales, and the components
   the key screen uses in every state.
2. Finish the key screen to the full bar, which the direction round skipped
   on purpose: every state, interaction, motion, the worst case, both themes
   when both are in scope.
3. Present the two together and stop. Record the approval of the language
   with `pfui.py approve designs/<project> --asset system.html --evidence
   "<their words>"` and commit the design.
4. From here the remaining screens use only what the page holds. A screen that
   needs something new adds it to the page in the same change and names it in
   the review; a change to an existing rule or scale step reopens the language
   approval, not just the screen.

### B4. Content and runtime review

- Enforce `references/content-contract.md`.
- Capture every state with `pfui.py shots` where a browser is found and read
  the contact sheet first. Serve over HTTP (`pfui.py serve`, kept running in
  the background) and inspect
  interactions, errors, and screenshots of every state and variant; switch to
  the worst-case data set; play motion slowed and reduced; run the critique
  checks, fix blockers and collect the questions for the reviewer.
- Capture rendered DOM strings and text-bearing attributes from each state URL.
- Create/update `content-inventory.json`.
- Run `pfui.py content check` after classification.
- Record the deliverable `needs-review`.
- Run design-scope, contract, sources, and content checks.
- Present and stop.

Commit meaningful iterations separately:

```text
design: explore <surface>
design: prototype <workflow>
design: revise <workflow>
```

## Lifecycle C — normal prototype change

Start from the current approved prototype and bound design system, and edit it
in place. Unless the user asks for exploration, produce one coherent extension.

1. Read current production behavior and affected interfaces.
2. Read approved design, UI contract, content inventory, and source register.
3. Modify only the design scope.
4. Cover changed ready/loading/empty/error/permission/progress/cancel/retry states.
5. Use sanitized data in `demo` and `worst` sets, and mock async behavior.
6. Run the interaction and motion pass
   ([prototyping](ui-design.md#interaction-and-motion-pass)): states on every
   control, keyboard and touch walk-through, the motion gate, reduced motion.
7. Break it with the worst-case set and fix what breaks
   ([stress test](stress-test.md)).
8. If the change added or altered a token, a component or a rule of the
   language, update the [spec page](design-system.md#the-spec-page) in the same
   change; otherwise leave it and say so.
9. Re-run rendered review and validation.
10. Set `needs-review` and stop.

## Lifecycle D — approval

Approval is a state transition, not a mood. It is the user's answer to a
deliverable that was presented as `needs-review`: require the exact path or an
unambiguous immediately preceding version, and never record it for a file the
user has not been shown.

1. Re-capture strings; no unclassified or removal-pending content may remain.
2. Record the approval:

```bash
python <skill>/scripts/pfui.py approve designs/<project> \
  --asset <approved-file> --evidence "<the user's words, or a reference to them>"
```

   It refuses a file that is not `needs-review`, a missing `--evidence`, and
   a contract, content inventory or source register that is not ready for
   implementation; a refusal writes nothing. Otherwise it sets the file to
   `approved` in `design-review.json`, moves the matching `ui-contract.json`
   surface to `approved`, and stores a fingerprint: the content hash of the
   file and of every prototype file the surface declares
   ([review contract](design-review.md)). Surface statuses: `prototype` while
   drafting, `needs-review`, `approved`, `implemented` once Lifecycle E lands,
   `drift` when sync finds a mismatch.
3. Commit the design on its own where the history allows it:

```text
design: approve <workflow>
```

4. Pass the implementation gate before any production edit:

```bash
python <skill>/scripts/pfui.py gate implementation-gate \
  --project-dir designs/<project> --asset-path <approved-file>
```

The gate compares the files on disk with the fingerprint, so it holds through
a squash merge, a rebase or a commit that also carries code, and it closes the
moment a reviewed file or its mapping changes. An edit after approval returns
the file to `needs-review`; `pfui.py check` and `pfui.py status` report an
approval that no longer covers its files. A team that requires the approval in
a commit of its own adds `--design-commit <sha>`, which also checks that the
commit is an ancestor of `HEAD` and touches only the design project and
`docs/ui/`.

## Lifecycle E — implementation

Before editing, produce a compact implementation map:

| Prototype surface/state | Production route/window | Components/files | Existing interfaces | Tests |
|---|---|---|---|---|

Implement the smallest complete vertical slice. Reuse production abstractions.
Prototype code is specification, not a runtime dependency.

A full redesign ships slice by slice, each one leaving the product usable and
each verified before the next starts; old and new may coexist behind a route or
a flag, and the contract records which surfaces have moved. Typical slices:

1. tokens/foundations and application shell, checked against the spec page;
2. primary navigation/workspace;
3. core task flow;
4. secondary actions/dialogs;
5. loading/empty/error/progress states;
6. interaction feedback and motion, from the prototype's tokens and timeline;
7. accessibility, keyboard, window, and platform polish.

Motion is implemented with the production stack's own primitives and the
project's motion tokens, matching the approved curve, duration, origin and
reduced-motion form. Carry the worst-case fixture into the project's tests or
stories as the regression case.

Update `ui-contract.json` production mappings as each slice lands and set the
surface `status` to `implemented`. Keep design and implementation commits
separate.

## Lifecycle F — production verification

Repeat content capture against production rather than trusting prototype inventory.

Tests prove behaviour, not appearance. For every changed state, capture the
prototype and production at the same size, theme, data and state under the same
file name in two folders (`pfui.py shots` writes the prototype side and names
each file by what it shows), run `pfui.py compare <prototype-shots>
<production-shots>` for the side-by-side page and the share of pixels that
differ, show the pairs, and list each difference in three groups: wording, token
values (colour, size, spacing, radius, duration), and component states. Give
each difference a lane: production missed the design (repair production), or
production is right and the prototype is behind (update the prototype and
return it to review). Present the pairs and the list to the user; "matches" is
never reported without them.

Compare at relevant:

- normal and minimum dimensions;
- zoom or display scaling;
- light/dark/high-contrast modes if supported;
- localization/long strings if supported;
- keyboard, pointer, touch, and assistive behavior;
- motion: curve, duration and origin against the prototype, interruption,
  reduced motion, and dropped frames on a mid-range device;
- worst-case data through the real data boundary;
- desktop/mobile/native runtime variants;
- ready, loading, empty, error, permission, offline, progress, cancel, retry.

Run project tests and inspect runtime/console errors. Record unsupported platforms
as unverified rather than assuming parity.

Commit:

```text
feat(ui): implement approved <workflow>
```

## Lifecycle G — drift repair (sync)

1. Capture current prototype and production evidence: DOM copy per state,
   screenshots at the same sizes and themes, the motion table against what
   actually runs, and production token values and component states against the
   spec page.
2. Classify each mismatch: production missed the design; production was changed
   on purpose without the prototype; the prototype moved on and was never
   implemented; or a known gap already recorded.
3. Choose the authoritative side according to source roles and approval history.
4. If intended UX changed, update prototype and approve first.
5. If production missed the approved design, repair production directly.
6. Update UI contract and content inventory.

Never update both sides in one opaque commit.

## Lifecycle H — adopt: bring an existing product under the prototype

Use when a product has no prototype (or an abandoned one) and the team wants
the prototype to become the source of truth, so that later changes are designed
there first and kept in step with the code. Adopting changes nothing a user
sees.

1. **Audit** (Lifecycle A) the surfaces in scope. Adopt surface by surface,
   highest-traffic or most-changed first; do not attempt the whole product at
   once.
2. **Extract the system, do not invent one.** Read the product's real tokens and
   components ([design system](design-system.md)); the existing token source
   stays the only one. Record in `foundations.md` what the system actually is,
   inconsistencies included, and give the baseline a spec page that shows it.
3. **Rebuild each surface as a prototype that matches production as it is
   today**, in the project's own stack where it can render states in isolation,
   otherwise in HTML on the project's tokens. Capture every state the product
   can reach, with sanitized fixtures and a worst-case set.
4. **Do not improve while adopting.** A defect you notice is a finding for
   later, listed in the handoff. A baseline that is silently better than
   production makes every later comparison lie.
5. **Compare** prototype and production side by side at the same sizes, themes
   and states: copy by DOM capture, layout by screenshot. Record remaining
   differences in the contract as known gaps with their reason (for example
   "native date picker not reproduced").
6. **Map it.** `ui-contract.json` links each prototype surface and state to its
   production route, files, interfaces and tests, with status `implemented`.
7. **Approve the baseline.** The user confirms that the prototype is an accurate
   picture of the product, not that the design is good. Record it like any
   approval and commit: `design: adopt <surface> baseline`.

From then on the product is **aligned**:

- A change request starts in the prototype (Lifecycle C), is approved, and is
  implemented from it. The implementation map names what moved.
- A defect repair made directly in production updates the prototype in the same
  change.
- Before each release, or whenever someone edits either side, run `sync`
  (Lifecycle G). Drift found late is classified, never papered over.
- When several people or agents work in the repository, `AGENTS.md` carries the
  rule so that nobody edits production UI around the prototype.

## Validation command set

`pfui.py check designs/<project>` covers review records, the contract (draft
phase, or approved phase with `--final`, plus review/contract consistency),
design sources, the content inventory, tokens and the design lint. Structure,
design-scope, approval and the implementation gate run separately.
Each line below is run as `python <skill>/scripts/pfui.py ...`.

```bash
# Repository structure
pfui.py gate structure --repo . --project-dir designs/<project>

# No accidental production edits during design
pfui.py gate design-scope --repo .

# UI contract
pfui.py gate contract --project-dir designs/<project> --phase approved \
  --asset-path <approved-file>

# Multimodal source roles, when present
pfui.py gate sources --project-dir designs/<project>

# Content inventory
pfui.py content check --inventory designs/<project>/content-inventory.json

# Approval recorded for this exact file
pfui.py gate approval --project-dir designs/<project> --asset-path <file>

# The files on disk are still the approved deliverable
pfui.py gate implementation-gate --project-dir designs/<project> \
  --asset-path <approved-file>
```

## Commit grammar

```text
docs(ui): record current capabilities and states
design: adopt <surface> baseline
design: explore <surface>
design: prototype <feature>
design: revise <feature>
design: approve <feature>
feat(ui): implement approved <feature>
fix(ui): restore approved <feature>
```

The grammar is less important than keeping design intent and production
implementation independently reviewable.
