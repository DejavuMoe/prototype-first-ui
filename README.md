# Prototype-first UI

[中文](README.zh-CN.md)

A skill for general-purpose AI agents that helps a product arrive at an
interface that is good to use and has taste. It is not a style pack: it reasons
from how people perceive and act, and proves the result on a rendered prototype
before it reaches production.

It stays with a product for its whole life:

| You have | The skill does |
|---|---|
| An idea, no interface | Shapes a brief, explores genuinely different directions, prototypes the chosen one |
| An interface to improve | Critiques the rendered result, repairs defects, prototypes the changes |
| A full redesign | Audits what exists, explores, then replaces it slice by slice |
| A product with no prototype | Adopts a baseline prototype that matches production, so every later change starts there |
| A change, or drift | Changes the prototype first, implements from it, and reconciles the two when they disagree |

It works for any product surface: web apps, sites and landing pages,
dashboards, iOS, Android and desktop apps, browser extensions and CLI/TUI. It
deliberately does not make slide decks, documents, print layouts or email.

One `SKILL.md` routes each request to the few references it needs. Tools are
optional, standard-library Python; any file-capable agent can follow the skill
without them.

## The lifecycle

```text
idea ─ shape ─┐
              ├─ explore ─ prototype ─ refine ─ critique ─ approve ─ implement ─ verify
product ─ audit ─ adopt ┘     │          │                                         │
                           variants   states → interaction              change: prototype first
                           on a real  → motion → stress test            sync: reconcile drift
                           axis
```

## What an agent gets

- **One page per mode.** [Workflow](references/workflow.md) routes to twelve
  short playbooks; each says what the agent owns, the steps, a done condition
  that can be checked, and what to report. `pfui.py status` tells a fresh
  session which one it is in.
- **Seven principles** behind the rules, so the agent can reason about a case
  no rule covers.
- **Four stops for a new product or a redesign**: a confirmed brief, two or
  three real directions to choose from, a frozen design language (a live spec
  page plus one finished screen), then the screens. `pfui.py check` reports work
  that ran ahead of a stop.
- **Review in plain words**: a preview link, a change note with a state table
  and questions anyone can answer by looking. The agent reports what it can
  measure and never scores how a design looks; that judgement is the
  reviewer's.
- **No browser default look**: native elements keep their behaviour and are
  drawn from the tokens, down to the select's open list, checkboxes and
  scrollbars.
- **Surface modes**: Operate, Persuade, Read and Experience decide how type,
  density, colour, motion and novelty apply. A daily tool and a landing page are
  not judged by the same rules.
- **A loop**: orient, triage, direct, build, refine, render and critique,
  deliver, with a fixed report that separates what was verified from what was
  not.
- **Exploration with variants**: named directions that differ on a real axis,
  each fully working, reviewed one at a time at full size behind a switch that
  never animates the thing under review.
- **Motion**: a gate that decides whether anything should animate at all
  (frequency, purpose, function), then the ingredients: tool, properties,
  curves, durations, springs, interruption, choreography, reduced motion,
  performance, and a motion audit that subtracts as readily as it adds.
- **Interaction**: feedback on press, keyboard paths, overlay behavior,
  gestures that track the finger 1:1 and finish with its velocity, and the
  phone-browser fixes that separate a web page from something that feels
  installed.
- **Component recipes** in plain HTML, CSS and JavaScript (menu, tooltip,
  dialog, draggable sheet, carousel, toast, accordion, tabs, list changes, a
  spring), with the scripted ones exercised in a real browser and a table for carrying them into any
  framework.
- **The web platform first**: native `dialog`, `popover`, `details` and scroll
  snap before a library, a support policy for newer features, forms,
  accessibility details and performance treated as part of the experience.
- **Stress testing**: a catalog of plausible worst-case data, the failure
  signatures to look for and the fix for each, switched in through the same
  boundary as demo data.
- **Dashboards**: problem rules written as numbers, an encoding ladder, colour
  intensity that grows toward the problem, honest deltas and a known-totals
  check.
- **Landing pages and copy**: one offer, one audience, one action; a fact sheet
  that decides what the page may claim; copy tells treated as evidence.
- **A quality standard and critique**: hierarchy, type, colour and contrast,
  states, accessibility, internationalization; "decide every axis" instead of
  aesthetic bans; Chinese and bilingual interfaces; a review that looks
  before it lints, answers checkable questions with evidence, ranks findings
  P0 to P3 and hands the rest to the reviewer.
- **Platform profiles**: web, iOS and iPadOS, Android, macOS, Windows, Linux,
  browser extensions, CLI/TUI, TV, watch and spatial.
- **A starter design system**: 207 DTCG tokens with light and dark modes, 58
  declared contrast pairs (116 checks) that all pass, components in cascade
  layers with press feedback, motion tokens, a reduced-motion floor and touch
  defaults, and a live gallery; scaffolds for app and site prototypes.
- **A review workbench** on localhost, in English and Chinese: every project
  and whose move it is, each round with what changed since the last one as
  old and new screenshots side by side, every state at phone and desktop
  width, comments pinned to the element they are about, and the approve and
  request-changes decisions, recorded with the files they cover.
- **Tools** (`scripts/pfui.py`): environment doctor, status, scaffolding,
  review rounds, a one-command check, a 48-rule design lint, side-by-side
  comparison of prototype and production screenshots, and a token pipeline
  from one source to CSS, iOS, Android and Flutter.
- **Governance**: content firewall (the brief never becomes UI copy), a gate
  with two lanes (design changes need an approved prototype; defect repairs may
  go straight to production), untrusted-media policy and sanitized fixtures.

## Quick start

From the target project, after installing the skill (see below):

```sh
S=.agents/skills/prototype-first-ui/scripts
python $S/pfui.py doctor                                   # what can this machine verify?
python $S/pfui.py init system --name "Harbor"              # tokens, components, gallery
python $S/pfui.py init app --name "Orders" --platform ios  # prototype shell: states, data sets, motion tokens, spec page
python $S/pfui.py serve designs --open                     # the review workbench, http://127.0.0.1:8765/__pfui/
python $S/pfui.py check                                    # records, tokens, contrast, lint
```

The agent presents its work in rounds (`pfui.py submit`), and you review in
the workbench: switch state, variant, data set, theme, platform and width,
play motion at quarter speed or reduced, see what changed since the last
round, click an element to comment on it, then approve or ask for changes.
Every state also has a plain address:

```text
index.html?state=empty&theme=dark&platform=ios
index.html?variant=dense&data=worst&motion=slow
```

Then ask your agent, for example:

```text
$prototype-first-ui explore
Show me three genuinely different takes on the invitations screen, using our
tokens and the same data, and tell me what each one costs.
```

## Modes

| Mode | Deliverable |
|---|---|
| `shape` | A confirmed brief for an idea with no interface: user, job, frequency, screens, promises |
| `explore` | Named variants on a real axis behind a switch, with a tradeoff table |
| `prototype` | Screens, flows and components with every state, variant and data set reachable by URL |
| `critique` | Evidence-backed checks, ranked findings and questions for the reviewer |
| `optimize` | Findings from a motion audit, interaction review, touch, platform or copy pass, or stress test |
| `adopt` | A baseline prototype that matches production, mapped to its routes and files |
| `system` | Tokens, themes, components, gallery and consumption recipe |
| `audit`, `approve`, `implement`, `verify`, `sync` | The product UI lifecycle |

A design change keeps the gate: prototype, review, explicit approval recorded
with a fingerprint of the reviewed files, implementation gate, one implemented
slice, verification.
A defect repair (contrast, overflow, a missing focus ring, drift from the
approved prototype) may be made directly, minimally and in its own commit. A
standalone prototype is verified the same way without fake routes or approval
commits.

## Commands

| Command | Purpose |
|---|---|
| `pfui.py doctor` | Git, browsers, automation, detected stack (frameworks, component and motion libraries), token sources |
| `pfui.py status` | Deliverables, review states, who acts next and the next command |
| `pfui.py init system\|app\|site` | Starter system or prototype shell; copy left as `{{slot}}` decisions |
| `pfui.py serve` | Localhost preview plus the review workbench: projects, rounds, changes between rounds, every state, pinned comments, decisions |
| `pfui.py stop`, `submit`, `feedback`, `resolve` | The agent's side of a review: record the brief and direction, present a round, read comments, answer them |
| `pfui.py rigor`, `screen`, `migrate` | How much process a project carries (`sketch`, `standard`, `strict`); add screens; upgrade 5.x records |
| `pfui.py calibrate`, `brand` | Six either/or taste questions with the answers kept; the accent and voice decisions |
| `pfui.py check [--final]` | Review records, UI contracts, sources, content inventory, token contrast, lint |
| `pfui.py tokens check\|build\|ramp\|contrast\|accent\|sync` | DTCG tokens to CSS, iOS asset catalog and Swift, Android resources, Flutter; re-colour the accent; refresh a project's copy of the styles |
| `pfui.py lint` | Names, focus, contrast, targets, type and color discipline, motion craft (ease-in, scale(0), long durations, layout transitions, ungated hover), placeholders, assets |
| `pfui.py shots` | Screenshots of every state, size, theme and data set with a local Chrome or Edge, plus contact sheets |
| `pfui.py probe`, `verify` | Measure every rendered state (sideways scroll, cut-off text, crowded small controls, missing images and files, script errors) and name the element; `check` plus `probe` as one exit code, with CI templates for Woodpecker and GitHub Actions |
| `pfui.py export` | The review as a folder that opens without a server, read-only, to send or archive |
| `pfui.py approve`, `revise` | Record a decision the user gave in conversation; approval fingerprints the files it covers |
| `pfui.py content`, `pfui.py gate` | Rendered-copy inventory and product UI gates |

Full reference: [tooling](references/tooling.md).

## Requirements

- A file-capable AI agent; a shell to run checks.
- Optional: Python 3.9+ (standard library only) for the tools; Git for product
  UI commit gates; a browser, simulator or emulator for rendered review; a real
  phone for gesture and touch feel. `pfui.py doctor` reports what is present.

## Installation

Install per project, never globally. From the target project, choose project
scope and your agent:

```sh
npx skills add DejavuMoe/prototype-first-ui --skill prototype-first-ui --copy
```

Or extract the ZIP from
[GitHub Releases](https://github.com/DejavuMoe/prototype-first-ui/releases)
into `<project>/.agents/skills/prototype-first-ui/` or your host's
project-scoped skills folder (for example `.claude/skills/`). Hosts without
skill discovery can be pointed at the installed `SKILL.md` from `AGENTS.md`,
`CLAUDE.md`, `GEMINI.md` or their rules file. The installer needs Node.js;
manual extraction does not.

This repository is the distributable source, not a product workspace.

## Examples

```text
$prototype-first-ui prototype
Prototype bulk rename for this file manager: preview, conflicts, progress,
cancellation and errors. Present it for review with state URLs.

$prototype-first-ui optimize
Audit every animation in the app. Tell me what to remove, what to reduce and
the few places motion would actually help, before changing anything.

$prototype-first-ui optimize
Stress-test the member list with realistic worst-case data and show me what
breaks at 320px.
```

After review: `$prototype-first-ui implement` with the approved file. More: [English](references/prompts.en.md) ·
[中文](references/prompts.zh-CN.md).

[Skill instructions](SKILL.md) · [Prototyping](references/ui-design.md) ·
[Motion](references/motion.md) · [Interaction](references/interaction.md) ·
[Recipes](references/recipes.md) · [Web platform](references/web-platform.md) ·
[Stress test](references/stress-test.md) ·
[Dashboards](references/data-visualization.md) ·
[Landing pages and copy](references/landing-page.md) ·
[Design quality](references/design-quality.md) ·
[Platforms](references/platforms.md) · [Workflow](references/workflow.md) ·
[Release guide](RELEASING.md) · [Changelog](CHANGELOG.md)

## Upgrade from 3.x

Version 4 narrows the skill to interface design and prototyping, and widens it
across the lifecycle.

- The approval gate now has two lanes. If your project wants every visible
  change prototyped, say so in `AGENTS.md`; the stricter rule wins.

- Removed: the `compose` and `visualize` modes, `pfui.py init deck` and
  `init doc`, the email lint medium, print, slide and email platform profiles,
  export detection in `doctor`, and the `bootstrap` history reset
  (`bootstrap.py` keeps only the non-destructive `scaffold`). Existing deck and
  document folders are left alone but no longer scaffolded or linted as such.
- Renamed starter tokens: `easing.enter` is now `easing.out`, `easing.exit` is
  gone (exits ease out too), and `easing.in-out`, `easing.sheet` and
  `duration.sheet` are new. Prototypes keep their copied snapshot of the old
  styles until you refresh them.
- New lint findings may appear on existing prototypes: `ease-in` and
  `scale-zero` as warnings, `motion-duration`, `layout-animation` and
  `hover-motion` as notes.
- Approval records, UI contracts, content inventories and source registers are
  unchanged. Coming from 2.x, follow
  [the upgrade guide](references/design-review.md#upgrading-a-2x-project) first.

## License

[MIT](LICENSE)
