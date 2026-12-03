# Charts and dashboards in product UI

Use for dashboards, analytical screens and charts inside an interface. Read
[prototyping](ui-design.md) for the surrounding surface and
[motion](motion.md) before animating any mark. The perceptual grounding
follows the research of Stephen Few, Cleveland and McGill, and Edward Tufte.

## Why a dashboard fails

A monitoring screen is read in four steps: get the overview, see what needs
attention, look closer, act. A screen that shows everything at equal weight
passes the first step and fails the second. Design for the second.

Before any layout, write down:

1. **The question** the screen answers, for a named reader.
2. **Three to six numbers** that answer it.
3. **The problem rules, as numbers**: "cost per lead above 1.2x target on two of
   the last three days", "visitors down more than 30% on a base of at least
   100". A problem nobody can state as a rule cannot be highlighted.
4. **The action** each problem leads to.
5. **A fixture that triggers every rule**, with the expected answers written
   down before the interface exists.

## Open with the answer

The first thing on the screen is the answer to the question, in one short
line with its number and its comparison: "Integrations: 41% of tickets missed
first response this week, 9% the week before." Keep it to one line on a laptop;
supporting numbers go in the row beneath, not in the sentence. Everything below
supports, explains or lets the reader check that line. The line names the
problem the rules found, not the largest number on the page.

- **Window the question asks about.** "Are we slipping?" is about now: the
  latest complete days, compared with the previous equal window. All-time or
  whole-export rates dilute a recent problem until it disappears.
- **Partial periods are marked, not mixed in**: today so far is shown apart,
  hollow or dotted, and never compared with a full day.
- **Gaps are gaps**: a day with no data is drawn as missing, not as zero, and
  said once.
- When nothing is wrong, say that, with the same numbers.
- The items behind the problem (the overdue tickets, the failing accounts) are
  listed in view, worst first, so the reader can act without opening anything.
- Write the sentence from the data in the page, never by hand; it updates with
  the filters.

## Establish what the data means

Read the supplied dataset or authorized source. Record provenance, observation
period, refresh time, units, timezone, field definitions and missing values.
Identify aggregation grain, filters and comparison baselines before computing a
metric. A screenshot of a number is not a reproducible dataset.

Keep data and presentation separate. Compute totals, rates and changes from
source rows; record formulas and denominators. Do not treat missing as zero
without a domain rule. Parse dates explicitly and keep calendar dates separate
from instants.

When real data is unavailable, label fixtures as illustrative and draw no
business conclusions. Include only the fields the task needs; keep private raw
data out of client assets.

## Choose the encoding

People judge some visual properties far more accurately than others. Pick the
highest rung that fits.

| Rung | Encoding | Use for |
|---|---|---|
| 1 | Position on a common scale | Almost everything: dots, lines, aligned bars |
| 2 | Length | Bars from a zero baseline |
| 3 | Colour intensity, one hue | Matrices and heatmaps only |
| 4 | Area, angle | Almost never |

Hue names categories; people do not read hues as ordered. Off the ladder for a
monitoring screen: radial gauges, treemaps, 3D.

| Question | Useful starting point |
|---|---|
| Compare categories | Sorted bars or a dot plot; horizontal for categories |
| Change over time | A line, with explicit gaps for missing intervals; vertical bars for counts per period |
| Progress against a target | A bullet graph: a bar, a target tick, two to five muted bands |
| Distribution | Histogram, box plot or individual points |
| Relationship | Scatter plot with units and context |
| Part-to-whole | A stacked or segmented bar; a pie only for two or three parts |
| Steps in a flow | Equal-height bars whose width is the share of the first step; never a tapered funnel, which distorts by area |
| Exact lookup | A table, optionally with an inline bar or sparkline |

## Attention and colour

- A single saturated element in a quiet field is found at once; ten saturated
  elements are a search. Give colour three jobs at three strengths: pale for
  structure and de-emphasis, medium for data, strong only for what needs
  attention.
- **Intensity grows toward the problem.** A sequential scale makes low values
  pale; when low is the problem, the worst cell becomes the least visible. Flip
  the scale, or mark the breach with a warm tier plus a non-colour cue.
- Colour follows the entity: one hue for a series everywhere it appears. Warm
  colours are for problems only. Status colours keep their status meaning.
- No natural midpoint: sequential. A meaningful midpoint (zero, target,
  average): diverging, with a legend. Thresholds that matter: three to five
  classed steps rather than a continuous ramp.
- Never rely on colour alone: direct labels, markers, patterns or a table carry
  the distinction. Red and green together fail for roughly one man in twelve;
  check a colour-vision simulation when one is available.
- Use the categorical `color.data.1-n` tokens for series and semantic tokens for
  chrome; each starter data colour clears 3:1 against surfaces in both themes.

## A number needs context

A number alone says nothing.

- Every headline number carries a comparison (target, previous period or
  baseline), a unit, and its freshness. Compare like with like: the same elapsed
  part of the previous period, and never a red delta for a period that is not
  over.
- A delta is coloured by meaning, not by sign: for cost, churn or error rate,
  down is good. Neutral measures (volume, spend) stay grey.
- A change on a tiny base is not a percentage: show "was 1", not "+400%". A new
  item is "new".
- Compact on the tile (5.2M), exact on demand. No data is a dash, never a false
  zero or 0%. Durations in the unit a person thinks in: "3 d 8 h", not
  "4,833 min".
- One number, one claim: the same value does not headline twice, and wherever it
  reappears it matches.
- State the basis of money once ("net of tax, before fees, in USD"), mark
  estimates as estimates, and show "data through" a time.
- The definition is reachable from the number without a mouse.

## Composition

- Order by decision: status and headline numbers, then the main view, then
  breakdowns, then detail. Group by question, not by chart type.
- The monitoring view (numbers plus the problem view) fits the first screen at a
  common laptop size without scrolling.
- Problems are marked where the data is, with the action on or beside the mark;
  after the action the mark changes state. A separate "needs attention" list is
  a last resort, at most three lines.
- A shared time range and filter bar drives every chart, number and table;
  active filters stay visible and removable.
- No holes: cards in a row hold similar amounts; a half-empty card means
  regroup, not stretch. Rows fold before they truncate.
- A handful of primary views per screen; the rest sit behind tabs or drill-down.

## Chart craft

- Bars start at zero. A line may start above zero when the axis says so. Do not
  mix incompatible scales on dual axes; split them.
- Four or five round ticks, about four light gridlines, a fixed range when the
  range is known (0 to 100%).
- Sort categories by value unless the order is meaningful.
- Label directly at the end of lines and bars instead of using distant legends;
  no 3D, shadows or gradients on marks.
- An unfinished period is drawn differently (dotted or hollow) from finished
  ones.
- Annotations come from the data, in two or three words, a few per chart.
- A sparkline has no axis, covers the same window as the chart it summarises,
  and shares its window with its neighbours.
- Heatmap: numbers inside cells only when there are few cells and the text has
  full contrast; missing is its own state; future cells are not drawn.
- Tabular figures, locale-aware formatting, consistent precision; more decimals
  never add truth.

## States a dashboard needs

Loading, empty, partial, error and also:

- **Stale**: dim the old numbers and block interaction while the new range
  loads; never flash zeros; discard a response that arrives after a newer
  request. After a failed refresh show the age, not "current".
- **Tiny data**: one day, one item, one customer. Charts that need a trend say
  so instead of drawing a single point.
- **Sample data**: unmistakably labelled.
- **Empty is not "all clear"**: no data is not good news.

## Interaction and accessibility

- The hit area of an interactive chart is the full height of the plot; arrow
  keys move the focus between points. Tooltips are keyboard and touch reachable
  and never the only place a value appears.
- Read values context first: "5-A, 28 October, 20 of 26 present". Long series
  are summarised by range. Provide a text summary of the main finding and a
  table alternative for complex charts.
- Data marks have 3:1 against their neighbours; text in a chart has 4.5:1.
- Data does not move for style. A mark may animate from its old value to its new
  one when the user changed something; never redraw from zero or count up on
  every load or refresh.

## Verify

1. **Known totals.** Compute the expected values outside the dashboard code,
   then check every component against them separately: the tile, the sum of the
   chart, the list plus "Other". Three components can agree on the same wrong
   number.
2. **Problem rules.** Each rule's fixture lights the right mark, and nothing
   else.
3. **Salience.** Look for one second, or blur the screenshot, and note where
   the eye lands first, second and third. It should be the problem, then the
   headline numbers.
4. **Forbidden strings**: `NaN`, `Infinity`, `-0%`, `1 visitors`, `1m 60s`, a
   negative zero amount.
5. Worst-case data from [stress test](stress-test.md): zero, one, negative,
   huge and missing values, very long category names, every width in scope and
   an ultra-wide screen.
6. One filter against the expected rows; one metric against its formula.

Deliver the editable view, safe source references, metric definitions, problem
rules and the checks actually run. Do not add a scheduler, database, connector,
chart framework or live-feed claim unless the task needs it and the environment
supports it.
