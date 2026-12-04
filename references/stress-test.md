# Stress test: break it with real data

Read before presenting any prototype whose content comes from data, and for
"stress-test this", "find the edge cases" or "does it hold up". A design drawn
against Jane Doe, twelve members and a filled-in profile has not been tested.

## Rules

1. **Plausible or schema-backed, never random.** Each worst-case value is
   something a real person could produce, or the limit the validation schema,
   column or API actually allows. A row of `aaaa...` proves nothing and gets the
   finding dismissed. No limit found is itself a finding.
2. **Change the data, not the component.** The worst case enters where demo data
   does: the fixture, mock, props or API stub. Editing markup to cause a break
   tests the edit.
3. **One set, many failures.** Spread the cases across the first visible rows,
   the way production data arrives, instead of stacking them all in row one.
4. **Do not stop at long text.** The breaks that ship are the one-letter name,
   the missing avatar, the count of exactly one, the empty list, the translated
   badge.
5. **Review-only.** Data switches live in the review workbench or a development
   route. They never ship, and fixtures stay synthetic with reserved domains
   (`example.com`, `.test`).
6. **In a prototype, fix what breaks before presenting. In production code,
   report first**: some breaks are design decisions, and production changes
   follow the [workflow](workflow.md) gate.

## Procedure

**1. Map the surface.** List every value it renders, including the ones people
forget: counts in headings, relative times, badge text, labels that come from
data, tooltips, images, and the length of the list itself.

| Field | Source | Type | Limit | Optional |
|---|---|---|---|---|
| name | `member.name` | string | 255 (schema) | no |
| email | `member.email` | string | none found | no |
| role | `member.title` | string | 120 | yes |
| count | `workspace.memberCount` | integer | | no |

Look for limits in validation schemas, migrations, API types and `maxlength`.
Where the form allows 50 characters and the column 255, the longer value will
arrive through an import.

**2. Build the sets** beside the demo data, in the same shape.

| Set | Contents |
|---|---|
| `demo` | What the design was drawn against |
| `worst` | Every applicable row of the catalog below, mixed across rows |
| `empty` | Zero items and the no-results case, when the surface has no separate empty state view |
| `one` | A single item, and every count at exactly 1 |
| `many` | The realistic upper bound; 1,000+ rows if the list is not paginated |

**3. Wire the switch.** In an HTML prototype list the sets on the root element,
`<html data-fixtures="demo worst one many">`, and read
`window.FIXTURES[event.detail.data]` on the `pfui:params` event. The review
harness then offers a **Data** control (`d` cycles) and every set has a URL:
`?data=worst`. In a project stack use a development-only parameter or story
that selects the fixture where demo data is chosen.

**4. Break it.** With the worst set active, check:

- the component's real container width, then 320px, then the widest layout;
- browser zoom 200% or a larger root font size: text grows, boxes do not;
- dark theme and `dir="rtl"` when the product supports them;
- a touch device or coarse pointer for hover-only actions;
- every state view, not only `ready`;
- headings and labels stretched to the longest the field allows;
- beyond data: a request that fails, times out or returns after a newer one, a
  double submit, two edits at once, and a gesture interrupted halfway.

Screenshot both sets at each width when a browser is available. Otherwise reason
from the CSS and mark which findings were seen and which were inferred.

**5. Fix or report**, then flip through every set again: a fix for the worst
case must not damage the demo. Keep the worst-case fixture; it is the regression
test for the next change.

## Catalog

Use the rows that apply to the mapped fields.

**People and names**

| Value | What it breaks |
|---|---|
| `Małgorzata Dąbrowska-Szczepańska` | Wraps; the hyphen is a break point; diacritics |
| `Jonathan Frederick Abernathy IV` | Naive first-plus-last initials give `JI` |
| `Li`, `K` | Column looks empty; one-character initials; tiny link target |
| `Nguyễn Thị Hồng Ánh` | Stacked diacritics clipped by tight line height with hidden overflow |
| `陈雨桐` | No spaces: word-based initials find one word; breaks anywhere |
| `سارة عبد العزيز المنصور` | Right-to-left: punctuation and icons on the wrong side without `dir="auto"` |
| `Ana Lucía del Río y Ortega` | Lowercase particles; initials and sort by "last name" |
| `🐙 Octo`, `🧑🏾‍🚀 Tunde` | First "character" is half a surrogate pair or a multi-part sequence |
| `  Ira   Voss ` | Leading, trailing and repeated spaces |
| missing | Only an email; the fallback itself |

**Emails, URLs, identifiers** (no spaces, so nowhere to wrap)

| Value | What it breaks |
|---|---|
| `wilhelmina.vanderkellen@harborline-logistics-group.example.com` | Pushes siblings off the row |
| `x@y.test` | Layout that assumed a long value looks empty |
| `given.family+invoice-reminders@example.com` | Validation that rejects `+`; truncation hides the meaningful part |
| `https://example.com/teams/harbor/boards/dock-rollout/items/4c1d9e7a2b60?view=activity&status=open` | Overflow; end truncation hides what differs |
| `4c1d9e7a-2b60-4f38-9a15-7e0c3d6b8f21` | Monospace width; needs middle truncation |
| `Dock schedule 2026 (final, corrected) v9 [signed off].xlsx` | End truncation hides version and extension |

**Labels and copy from data**

| Value | What it breaks |
|---|---|
| `Regional Operations Lead, Cold Chain and Customs` | Three lines in a secondary slot |
| `Access request pending for 9 days` | Badge wraps or squeezes its neighbour |
| `Aufenthaltsgenehmigungsantrag` | Twenty-eight characters, no break point |
| `Préférences de notification et de facturation` | Translations run about 30% longer |
| Twelve tags on one item; one tag wider than the container | Tag wall; needs a `+8` overflow |
| Empty string, spaces only, `Untitled` | Collapsed heading, zero-height row |
| `<b>bold</b>`, `&amp;`, `**bold**` | Must render as literal text |
| A value with a line break; a 2,000-character paste | Row height, clamping, show more |

**Numbers and money**

| Value | What it breaks |
|---|---|
| `0` | "0 members", empty meter, division by zero |
| `1` | "1 members", "1 days ago" |
| `3907`, `2500000` | Missing separators; badge width; compact form |
| `48210337.5` as currency | Totals column overflow |
| `-18.75` | Sign, colour logic, accounting parentheses |
| `0.1 + 0.2` | `0.30000000000000004` shown raw |
| `117%`, `-6%` | Meters past their bounds |
| `null`, `undefined`, `NaN` | Rendered literally |
| A value that ticks from 99 to 100 | Width jump without tabular figures |

**Collections**

| Value | What it breaks |
|---|---|
| 0 items | Whether an empty state exists at all |
| 1 item | Grids that look broken with one card; "1 of 1" |
| Page size, and page size plus one | Off-by-one counts; an empty second page |
| 1,000+ unpaginated | Scroll and render performance |
| One item ten times taller than the rest | Rows stretched to the tallest |
| Identical names | Lists where the name is the only distinguishing field |

**Time**

| Value | What it breaks |
|---|---|
| Now | "0 seconds ago" |
| 9 days, 10 months, 4 years ago | Relative-time thresholds; switch to a date after about a week |
| A future date | "-3 days ago" |
| The zero timestamp | Shown as a real date |
| 23:30 in a negative UTC offset | Different day per time zone |

**Images and media**

| Value | What it breaks |
|---|---|
| URL that fails; no image at all | Broken-image icon; the fallback's size and colour |
| 4000×200 and 200×4000 | Distortion without `object-fit: cover`; blown-out card height |
| Transparent or dark logo on a dark theme | Invisible |
| Slow image | Layout shift without reserved dimensions |

**States and environment**

| Condition | What it breaks |
|---|---|
| Partial data in one list | Misaligned rows |
| Every status value at once | Badge widths vary |
| No permission | Disabled actions change row layout |
| The current user in the list | "You" labels; actions that should not apply to yourself |
| Raw API error | `TypeError: Cannot read properties of undefined` shown to the user |
| 320px, a 280px sidebar, 2560px | Overflow; over-long lines; stranded content |
| Zoom 200% | Fixed heights clip growing text |
| Touch | Actions that only appear on hover |

## Failure signatures

| What you see | Cause | Fix |
|---|---|---|
| Avatar or icon squashed into an oval | Flex child shrinking | `flex-shrink: 0` on fixed-size boxes |
| Text overflows instead of wrapping or truncating | Flex or grid child with `min-width: auto` | `min-width: 0` on the text column; `minmax(0, 1fr)` in grid |
| Email or URL runs past the edge | No break opportunity | `overflow-wrap: anywhere` on that element |
| Trailing action pushed off-screen | Middle content took the space | `min-width: 0` on the middle, `flex-shrink: 0` on the action |
| Badge on two lines | Badge allowed to shrink | `white-space: nowrap; flex-shrink: 0`, and decide what yields |
| Avatar adrift beside a three-line name | Centre alignment on rows of varying height | Top-align once text can wrap |
| Last row cut mid-glyph | Fixed-height container, no scroll cue | A visible scrollbar or a fade, and intended overflow |
| Heading broken mid-word | `word-break: break-all` | `overflow-wrap: anywhere` |
| Wrong or broken initials | Index-based string slicing | Grapheme-aware segmentation, first and last word, skip suffixes, icon fallback |
| A lone dash or blank line | Placeholder for a missing optional field | Omit the line or reserve the height on purpose |
| "1 members" | Hard-coded plural | Plural rules per locale |
| Jittering or misaligned numbers | Proportional figures | `font-variant-numeric: tabular-nums` |
| Raw `1284`, `NaN`, `undefined` | Unformatted number | Locale-aware formatting; guard missing values |
| Translated label overflows its button | Fixed width | Width from content with a minimum |
| Tall scripts clipped | Tight line height with hidden overflow | Looser line height or no clipping on text |
| Broken-image icon | No error fallback | Fall back to initials; `object-fit: cover` |
| Truncated text nobody can read | Ellipsis and nothing else | Full value on focus and hover, and in the detail view |
| Scrolling a long list stutters | Every row rendered | Virtualise or paginate, and say which |
| Markup or entities shown raw, or executed | Wrong escaping layer | Escape once at render; never inject user data as HTML |

## Truncate, wrap or clamp

Decide per field, never globally.

- **Wrap** what identifies the thing: names, titles in a detail view. Two lines
  are fine; four mean the column is too narrow.
- **Truncate the end** of secondary text whose start carries the meaning, and
  always pair it with a way to read the whole value.
- **Truncate the middle** when values differ at the end: file names, emails on a
  shared domain, paths, hashes.
- **Clamp** multi-line previews in cards so heights stay predictable.
- **Never truncate** numbers, amounts, dates or anything the user compares.

## Report

Worst first. **Broken**: content unreadable, action unreachable or wrong data
shown. **Ugly**: readable but visibly wrong. **Fragile**: fine today, one
realistic step from breaking (no limit, no fallback).

| # | Severity | Field | Worst-case value | What happens | Fix |
|---|---|---|---|---|---|

Then **decisions for the user** (breaks with more than one right answer, each
with a recommendation) and **what held up**, which shows the test was real and
what not to touch. Close with the URL of each data set. A short report on a
sturdy component is a good result.
