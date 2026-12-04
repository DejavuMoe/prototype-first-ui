# Workflow reference

This file routes the product UI lifecycle behind `SKILL.md`: idea, design,
prototype, implementation and change sync. Find the situation you are in, then
open the playbook of the mode you are in and nothing else. Each playbook is one
page: what you own, the steps, a done condition that can be checked, and what
to report. A design system or a standalone prototype with no production change
uses its own reference and the delivery checks, not the gate.

## Start from the situation

| Situation | Path | First deliverable |
|---|---|---|
| **An idea, no interface yet** | [shape](playbooks/shape.md) → [explore](playbooks/explore.md) → [language](playbooks/language.md) → [prototype](playbooks/prototype.md) → [approve](playbooks/approve.md) → [implement](playbooks/implement.md) | A confirmed brief, then named directions |
| **An interface that needs improving** | [critique](playbooks/critique.md) or [optimize](playbooks/optimize.md) → [prototype](playbooks/prototype.md) the changes → [approve](playbooks/approve.md) → [implement](playbooks/implement.md) | Ranked findings |
| **A full redesign** | [audit](playbooks/audit.md) → [shape](playbooks/shape.md) → [explore](playbooks/explore.md) → [language](playbooks/language.md) → [prototype](playbooks/prototype.md) → [approve](playbooks/approve.md) → [implement](playbooks/implement.md) slice by slice | A capability record and a brief |
| **A product with no prototype, to be kept in step from now on** | [adopt](playbooks/adopt.md) → then every change starts in the prototype → [sync](playbooks/sync.md) | A baseline prototype that matches production |
| **A change request on an aligned product** | [prototype](playbooks/prototype.md) the change → [approve](playbooks/approve.md) → [implement](playbooks/implement.md) → [verify](playbooks/verify.md) | The changed prototype |
| **Prototype and product have drifted** | [sync](playbooks/sync.md) | A classified list of mismatches |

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

| Request/state | Playbook | Production edits allowed? |
|---|---|---:|
| An idea without a defined interface | [shape](playbooks/shape.md) | No |
| Understand current product behavior | [audit](playbooks/audit.md) | No functional change |
| Build a prototype that mirrors the current product | [adopt](playbooks/adopt.md) | No |
| Direction open: redesign, new surface, "show me options" | [explore](playbooks/explore.md) | No |
| Direction chosen, no second screen yet | [language](playbooks/language.md) | No |
| New or changed visible feature, or the remaining screens | [prototype](playbooks/prototype.md) | No |
| Judge an existing UI ("make it better", design review) | [critique](playbooks/critique.md) | Defect repairs only; design findings go through `prototype` |
| Improve feel: motion, interaction, touch, resilience | [optimize](playbooks/optimize.md) | Defect repairs only; design findings go through `prototype` |
| Explicitly approve exact deliverable | [approve](playbooks/approve.md) | No; design metadata/commit only |
| Implement exact approved deliverable | [implement](playbooks/implement.md) | Yes, scoped slice only |
| Prototype and production disagree | [sync](playbooks/sync.md) | Only after mismatch classification |
| Check an existing slice | [verify](playbooks/verify.md) | Defect repairs; anything else only when already in contract |

When a session starts cold, `pfui.py status designs/<project>` says which file
is waiting, on whom, and the next command; open the playbook that matches.
A mode is finished when its "Done when" list holds, not when the steps have
been walked through. What does not hold is reported as not done.

## What holds each rule

A rule that only lives in prose is forgotten in the session that needs it.
Where a rule can be checked, a command checks it; the rest is named as
judgement so that nobody mistakes it for checked.

| Rule | Held by |
|---|---|
| No production edit while designing | `pfui.py gate design-scope` |
| The four stops carry the user's own words | `pfui.py stop` records them; `pfui.py submit` refuses to present past an open stop; `pfui.py check` reports it |
| Work reaches the user as a round, with what changed since the last | `pfui.py submit` (`review-log.json`, `screenshots/rounds/`) |
| Every comment of the user's is answered before the next round or an approval | `pfui.py submit` and `pfui.py approve` refuse while one is open |
| Approval only from `needs-review`, with evidence | `pfui.py approve` refuses and writes nothing |
| Production starts only from the approved files as approved | `pfui.py gate implementation-gate` (content fingerprint) |
| An edit after approval reopens review | `pfui.py check`, `pfui.py status` |
| No invented or unclassified wording | `pfui.py content check` |
| Values come from the scale; mechanical design defects | `pfui.py check` (tokens, lint) |
| Every state was rendered | `pfui.py shots` (the files exist, under fixed names) |
| Prototype and production were compared | `pfui.py compare` (pairs and differing share) |
| These documents name commands that exist | `validate_skill.py` |

Left to judgement, and reported as such: whether a direction is good, whether
motion feels right, whether a repair is still a repair, whether the brief is
the right brief. These go to the user as questions.

## Validation command set

`pfui.py check designs/<project>` covers review records, the contract (draft
phase, or approved phase with `--final`, plus review/contract consistency),
design sources, the content inventory, tokens and the design lint. Structure,
design-scope, approval and the implementation gate run separately.
Each line below is run as `python <skill>/scripts/pfui.py ...`.

```bash
# Repository structure
pfui.py gate structure --repo . designs/<project>

# No accidental production edits during design
pfui.py gate design-scope --repo .

# UI contract
pfui.py gate contract designs/<project> --phase approved \
  --asset <approved-file>

# Multimodal source roles, when present
pfui.py gate sources designs/<project>

# Content inventory
pfui.py content check --inventory designs/<project>/content-inventory.json

# Approval recorded for this exact file
pfui.py gate approval designs/<project> --asset <file>

# The files on disk are still the approved deliverable
pfui.py gate implementation-gate designs/<project> \
  --asset <approved-file>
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
