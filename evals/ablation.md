# Ablation study, 2026-12-02 (v4.0.0)

Rendered prototypes, screenshotted and judged blind. Re-run after large changes
to `SKILL.md` or the references.

## Method

- **Cases.** Three briefs, each with data and a delivery contract (one static
  `out/index.html`, no questions, assumptions in `NOTES.md`):
  - *members*: an admin screen for workspace members and invitations, with a
    typical data set and a worst-case one (1,284 members, long, short, missing,
    non-Latin, right-to-left and emoji names, every status).
  - *dashboard*: a support dashboard from five weeks of tickets, with a planted
    problem (one queue missing its target in the last three days), a day with
    no data and an unfinished today.
  - *landing*: a landing page from a fact sheet that has no customers,
    testimonials, logos or screenshots.
- **Builders.** Codex with gpt-6.2-astra, gpt-6.2-sol, MiniMax-M3.1-Flash and
  three DeepSeek-v4.1-flash routes; Claude Opus 5.5 and Sonnet 5.5.
- **Variants.** No skill; full skill; `SKILL.md` only; full without the first
  principles and surface modes; full without the recipes, web-platform and
  landing-page references. The layer variants ran on Sonnet and gpt-6.2-sol.
- **Capture.** Every page rendered in a real browser at 1280x800 and 390x844
  (members also with `?data=worst`), en-GB locale, under random labels.
- **Judging.** Opus and Sonnet each scored every entry blind against
  `judge.md`: nine 0-2 dimensions (clarity, hierarchy, layout, type, colour,
  fit, resilience, truth, taste), an overall 1-10 and a list of invented
  content. Judges agreed within one point on 86% of entries.

Fifty of the planned 66 builds finished; the slowest DeepSeek and MiniMax
skill runs were stopped and are not in the results.

## Round 1

| Variant | Entries x judges | Overall | Truth | Resilience | Taste | Invented items |
|---|---|---|---|---|---|---|
| Full skill | 26 | 6.81 | 1.92 | 1.92 | 1.46 | 0.15 |
| No skill | 46 | 6.46 | 1.46 | 1.57 | 1.41 | 1.35 |
| `SKILL.md` only | 12 | 6.00 | 1.83 | 1.58 | 0.92 | 0.17 |
| No principles or modes | 10 | 6.90 | 1.80 | 2.00 | 1.20 | 0.30 |
| No new references | 6 | 7.00 | 2.00 | 1.67 | 1.17 | 0.00 |

- Paired by model, case and judge, the full skill beat no skill by +0.73
  overall (13 wins, 11 ties, 2 losses). Weaker builders gained most.
- The gain was truth and resilience: without the skill, builders invented
  navigation, controls, alert values and product claims.
- Taste did not move, and the dashboard case was slightly worse with the skill:
  skill runs led with all-time totals and buried the recent problem.
- `SKILL.md` alone was the worst variant: rules without the craft references
  produced cautious, default-looking pages.
- Builders often skipped the reference that mattered (data visualization for
  the dashboard, landing pages for the landing page) and read the workflow file
  instead.
- Removing the principles or the new references made no measurable difference
  at this sample size.

## What changed

1. `SKILL.md` now opens with "read the one reference that matches what you
   build" and says standalone prototypes do not need the workflow file.
2. The decisive points are stated in `SKILL.md` itself, so a builder that skips
   the reference still gets them: the dashboard opens with a one-line verdict
   against the previous equal period; persuasive pages show the subject even
   without screenshots; operating lists keep values as text and row actions
   quiet; one date format per column; nothing clips at phone width.
3. Direction asks for the answer the first view must give and the idea that
   ties the page to its subject.

## Round 2

The revised skill was rebuilt with Sonnet, gpt-6.2-sol and gpt-6.2-astra and
judged blind alongside the same builders' round-1 entries.

| Variant | Entries x judges | Overall | Taste |
|---|---|---|---|
| Revised skill | 18 | 7.33 | 1.56 |
| Round-1 skill | 18 | 7.28 | 1.56 |
| No skill | 18 | 5.94 | 0.94 |

- Skill over no skill: +1.39 (13 wins, 4 ties, 1 loss) for these builders.
- Revised over round-1 skill: +0.06, within noise. Dashboards now named the
  problem with a comparison in the headline, and landing pages showed the
  mechanism, but two new faults appeared: one builder added a decorative hero
  banner to the admin screen and the dashboard ("a visual idea" read as
  decoration), and some verdicts became three-line paragraphs.

These were fixed afterwards: the subject idea is scoped to persuasive surfaces
(operating surfaces earn character through structure and wording, never a
banner), the verdict is one short line, durations read in hours and days, page
length follows the facts, and nothing clips at phone width. That revision has
not been measured yet.

## Round 3

The round-2 fixes were rebuilt twice per builder and case (Sonnet,
gpt-6.2-sol, gpt-6.2-astra; 18 builds) and judged blind in batches of the same
builder's five versions: no skill, round 1, round 2 and both round-3 builds.
One judge error was removed before scoring: the members data contains a seat
limit that the brief does not mention, and two judges counted it as invented.

| Variant | Entries x judges | Overall | Clarity | Hierarchy | Fit | Taste |
|---|---|---|---|---|---|---|
| Round-3 skill | 36 | 7.33 | 2.00 | 1.97 | 2.00 | 1.50 |
| Round-2 skill | 18 | 7.11 | 1.94 | 1.67 | 1.83 | 1.44 |
| Round-1 skill | 18 | 7.00 | 1.72 | 1.72 | 1.94 | 1.50 |
| No skill | 18 | 5.61 | 1.67 | 1.33 | 1.33 | 0.94 |

- Round-3 skill over no skill: +1.72, 17 wins and 1 loss of 18 pairs.
- Round 3 over round 1: +0.33. Dashboards gained most (6.67 to 7.58): every
  one now opened with the problem and its comparison. Members gained (6.67 to
  7.25); no decorative banners remained on operating screens.
- Landing pages slipped (7.67 to 7.17): "as long as the facts can carry" read
  as permission to be thin, dropping the visitor's problem, the limits or the
  closing action. Dashboards still left the missing day unlabelled and hid the
  overdue tickets behind a disclosure.

Fixed afterwards, not yet measured: short is not thin (problem, difference,
limits, price and a closing action stay whenever the facts cover them); the
items behind a dashboard's problem are listed in view; a period with no data is
labelled where it falls.

## Limits

- Small samples: one build per cell, so differences under about half a point
  are noise.
- Judges and builders are language models, and both judges are from one
  family; screenshots show static states only, so interaction and motion were
  not judged.
- Three cases cover an operating screen, a dashboard and a landing page;
  native platforms, exploration and the production workflow were not tested.
