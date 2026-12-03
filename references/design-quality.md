# Design quality standard

Use while building any interface or prototype and whenever you critique one. These
are defaults for when nobody has set a stronger rule: the user's explicit
direction, an approved brand, the design system and platform guidelines win.
Nothing overrides accessibility minimums or the content contract.

Rule ids in brackets are checked by `pfui.py check` / `pfui.py lint`;
everything else needs rendered review by eye. The lint's thresholds are
deliberately looser than the targets here (for example it flags more than ten
font sizes or three families) so every finding is a clear violation. Passing
the lint is the floor, not the standard.

## Set a direction before pixels

Write a short direction in notes, foundations or the handoff. Never put it in
the product.

0. **Mode**: Operate, Persuade, Read or Experience
   ([surface modes](#surface-modes)).
1. **Audience and task**: who, in what context, doing what, how often.
2. **Platform and frequency**: screen sizes, input (touch, pointer, keyboard,
   remote), viewing distance, light/dark, and how many times a day the surface
   is used.
3. **Three attributes** that describe the intended feel, each translated into
   decisions. Adjectives without decisions are not a direction.

| Attribute (example) | Type | Color | Density and space | Shape and depth | Motion | Imagery |
|---|---|---|---|---|---|---|
| Calm | system sans, regular weights | neutral canvas, one muted accent | generous gaps between groups | soft 8px radii, low shadows | 150-200ms ease-out fades, no bounce | none or product-only |
| Precise | tabular numerals, tight scale | high-contrast text, status colors only for status | compact 32-36px rows | crisp 1px borders, 4-6px radii | press feedback only; everything else instant | diagrams over photos |
| Editorial | serif display + sans UI | near-monochrome, ink accent | wide margins, strong vertical rhythm | rules and whitespace, few boxes | one composed entrance per page | large, cropped with intent |

Derive the attributes from the audience, content and brand, not from trends.
A named style ("glassmorphism", "bento", "brutalist") is not a direction until
it is justified by the task and translated into the table above.

## Surface modes

Decide what the surface is for before applying any rule below. The mode is
chosen per surface, not per product: one product has an operating console, a
pricing page and a help article.

| Mode | The surface exists to | It succeeds when | Typical failure |
|---|---|---|---|
| **Operate** | Get work done, repeatedly | The tool disappears into the task | Strangeness without purpose, decoration, slow motion |
| **Persuade** | Earn a decision | The offer is understood and believed | The category template, proof with nothing behind it |
| **Read** | Be read at length | Nothing competes with the text | Narrow or endless measure, chrome over content |
| **Experience** | Be felt once | It is remembered | Novelty that blocks the content |

| Decision | Operate | Persuade | Read | Experience |
|---|---|---|---|---|
| Type | One family, fixed scale, ratio 1.125-1.2 | Display voice allowed, ratio 1.25-1.333, fluid sizes | Reading face, 16-18px, 60-75 characters | Free, within legibility |
| Density | High, set by frequency | Generous, one idea per screen | Calm, single column | Composed |
| Colour | Neutral, accent for action and state only | A committed palette is allowed | Near-monochrome | Free, within contrast |
| Motion | Press feedback; almost nothing else | One authored entrance (up to about 800ms, once); the rest as Operate | None beyond navigation | Authored, still interruptible |
| Novelty | Platform conventions win | Wherever it serves the offer | None | The point, within accessibility |

Accessibility minimums, the content contract and "content is visible with
scripting and motion off" hold in every mode.

## Decide every axis

A model left to itself lands on the category default for each axis it did not
decide, and the sum of defaults is the generic result. Taste here is not a
style; it is having decided. Before building, name the choice on each axis that
is free (type voice, palette strategy, density, shape, structure of the first
view, motion story), and the default you are declining and why. Reaching for a
default on a free axis means you were not deciding.

- The brief wins. A stated brand, a chosen aesthetic or an existing system
  overrides every preference in this file except accessibility and content
  truth. Steering a clear brief toward your own taste is a failure.
- Refining preserves; redesigning replaces. Never polish toward a different
  look than the one that was approved.
- **Memory test.** What would someone describe an hour later? If the answer is
  a mood rather than a thing, the direction has not committed yet.
- **An idea from the subject.** On a Persuade or Experience surface, take one
  image from the domain itself (the berth plan, the tide curve, the ledger) and
  let it shape the first view, the type and the colour; category conventions
  (hero, three cards, stat row) are the result of not having one. On an Operate
  or Read surface the idea is expressed through structure, density and words,
  never through a banner or illustration: a tool that decorates itself has
  missed the mode.
- Write the direction as a few promises a reviewer can check one by one ("the
  first view is the order table, not a hero"; "one accent, used only for the
  primary action"). The critique audits them.
- Light or dark follows the scene of use (who, where, under what light), not
  the category.

## Hierarchy and layout

- One focal point per region and one primary action per view. Squint test: the
  most important thing must stand out when the screenshot is blurred.
- Build hierarchy with size, weight, color contrast and space, in that order,
  before reaching for boxes, borders or color fills.
- Align to few edges. Use a 4px spacing grid and a spacing scale; padding inside
  a group is smaller than the gap between groups (proximity) [spacing-grid].
- Reading text: 45-75 characters per line (about 68ch). Forms: one column,
  labels above fields, related fields grouped.
- Density follows the task: expert and data tools 32-40px rows; consumer and
  touch 44-56px. Offer a density setting only when both audiences are real.
- Responsive by content, not by device names. Check 360, 390-412, 768, 1024,
  1280 and 1440+ widths. Content reflows at 320 CSS px without horizontal
  scrolling (WCAG 1.4.10); only data tables, code and diagrams may scroll inside
  their own container.
- Empty space is structure. Remove decoration that does not group, separate or
  emphasize something.
- More space above a heading than below it: a heading belongs to what follows.
- Text never touches the viewport edge (at least 16px) or the edge of its own
  container (at least 8px, usually 12-16).
- Skeleton test: remove the copy. Does the structure still say what each
  section is?

## Typography

- One or two text families, plus a monospace for code where needed. Prefer the
  platform's system stack unless a licensed brand font is available locally
  [font-family-count].
- One modular scale; at most 6-8 sizes per surface [font-size-scale]. Ratios of
  1.125-1.2 suit dense UI; 1.25-1.333 suit editorial and marketing.
- UI body 14-16px (iOS 17pt, Android 16sp); long reading 16-18px; never below
  12px on screen [font-size-min]. Use rem so text follows user settings
  [font-size-px].
- Line height 1.4-1.6 for body, 1.1-1.3 for headings. Large display text gets
  slight negative tracking (-1% to -3%); all-caps labels get +4% to +8%.
- Weights: regular for body, 500-600 for emphasis and headings. Avoid light
  weights for small text and synthetic bold/italic.
- Numbers: tabular figures in tables and metrics, right-aligned, consistent
  decimals, units in the header or label, locale-aware separators.
- `text-wrap: balance` for headings and `pretty` for paragraphs; avoid one-word
  last lines in headlines.
- Chinese, Japanese and Korean text follows its own rules:
  [languages and scripts](#internationalization-and-resilience).

## Color

- Build neutrals first, then one accent, then status hues. Tint neutrals very
  slightly toward the accent hue so the palette feels related.
- Components use semantic roles (canvas, surface, text, border, accent, status),
  never raw ramp steps or literal colors [raw-color]. Sizes, radii, durations
  and curves come from the scale as well [raw-scale].
- Contrast, WCAG 2.2 AA in every supported theme: 4.5:1 for text; 3:1 for large
  text (24px, or 18.66px bold), UI component boundaries, focus indicators and
  meaningful graphics [low-contrast]. Declare pairs and let
  `pfui.py tokens check` verify them per mode.
- Color is never the only signal: pair it with text, icon, shape or position.
- Mostly neutral surfaces; the accent marks action and selection only. Status
  colors mean status and nothing else.
- Generate ramps in a perceptual space (OKLCH) so steps look even:
  `pfui.py tokens ramp --name brand --hue 160`.
- Dark mode is a separate palette, not an inversion: near-black canvas (not
  #000), elevation shown by lighter surfaces, slightly desaturated accents, body
  text below pure white, contrast re-checked. Where a platform defines its own
  dark palette (iOS uses pure black base backgrounds with lighter elevated
  levels), follow the platform. Set `color-scheme` so native controls follow
  [color-scheme].
- A brand color that fails contrast becomes a fill or accent paired with a
  compliant text color; it does not become small text.

## Shape, depth, icons and imagery

- A short radius scale (4-5 values) used consistently; nested corners use the
  outer radius minus the padding [radius-scale].
- At most four elevation levels with soft, tinted shadows [shadow-scale]. Do not
  stack a heavy border, a shadow and a fill on the same element. In dark themes,
  lighter surfaces and borders carry depth.
- One icon family, one stroke weight, 16/20/24px sizes, optically centered.
  Unfamiliar actions get text labels; icon-only buttons get accessible names
  [control-name]. No emoji as interface icons [emoji-icon].
- Every image has a job: show the product, explain, or ground the context. No
  generic stock smiles or decorative blobs. Crop per breakpoint, give alt text
  or alt="" [img-alt], keep a local copy with provenance [remote-asset].

## Interaction and states

No control keeps the browser's default look: selects, checkboxes, radios,
ranges, file and date inputs, scrollbars and dialogs are all drawn from the
tokens, in every state
([web platform](web-platform.md#native-behaviour-never-the-default-look))
[default-control].

- Every interactive element defines default, hover (pointer), pressed,
  focus-visible, disabled and busy states, plus selected or current where it
  applies. The same state looks the same across components.
- Focus is always visible: at least a 2px ring with 3:1 contrast against what
  surrounds it. Never remove the outline without a replacement
  [outline-removed].
- Hover never moves the hit target: lift a child, not the element the pointer
  is on, or the target slides out from under the cursor.
- Overlays escape clipping ancestors: a menu or tooltip inside an
  `overflow: hidden` container needs the top layer
  ([web platform](web-platform.md)).
- Targets: at least 24x24 CSS px everywhere (WCAG 2.5.8); 44x44pt on iOS;
  48x48dp on Android [touch-target].
- Feedback lands on the press, not on release, and continues through a drag
  or slide. Details, gestures and touch behavior are in
  [interaction](interaction.md).
- Timing: under 100ms feels instant; show progress after about 1s; skeletons
  for content whose layout is known; no spinner or skeleton for work under
  about 300ms; optimistic updates with undo for reversible actions.
- Errors say what happened, why when known, and how to fix it; they sit next to
  the cause, keep the user's input and are announced to assistive technology.
- Destructive actions name the object and the consequence and offer undo or a
  confirmation whose button repeats the action ("Delete 3 files").
- Empty states say what is missing and offer the next action; never leave a
  table with headers and no rows.
- Forms: validate on blur or submit, not on every keystroke; do not disable
  submit without saying why; use correct input types and autocomplete.
- Content revealed on hover needs a keyboard and touch equivalent [hover-only].

## Motion

The full method, values and recipes are in [motion](motion.md). The floor:

- Frequency first: nothing seen a hundred times a day or started from the
  keyboard animates. Every animation names its purpose (feedback, spatial
  consistency, state, continuity); "it looks nice" is not one.
- Durations: 100-160ms for press, 150-250ms for menus and popovers, up to 300ms
  for dialogs, up to 500ms for sheets, drawers and toasts [motion-duration];
  exits a little faster than entrances.
- Easing: a strong ease-out to enter and to exit, ease-in-out to move on
  screen, linear only for progress and hold timers. Never ease-in [ease-in]; no
  bounce unless a gesture carried force.
- Animate transform and opacity, named explicitly [transition-all]
  [layout-animation]; never enter from scale(0) [scale-zero]; popovers grow from
  their trigger.
- One entrance per container; staggers are short, varied and never on daily-use
  surfaces.
- Mode sets the ceiling: an Operate surface gets press feedback and little
  else; a Persuade surface may have one authored entrance.
- Reduced motion is gentler, not absent: keep fades that carry meaning, drop
  travel and bounce [reduced-motion]. Hover motion is gated to devices that
  hover [hover-motion]. Nothing flashes more than three times per second.

## Words in the interface

The [content contract](content-contract.md) decides which words may appear.
This section decides how they read.

- Buttons use specific verbs that name the result ("Save changes", "Export
  CSV"), not "OK", "Submit" or "Yes".
- One term per concept everywhere, taken from the user's domain.
- Sentence case by default; follow platform capitalization where it differs
  (Apple uses title-style capitalization for many control labels).
- Front-load the important words; digits for numbers; localized dates, times,
  currency and units.
- No filler, slogans or fake data [filler-copy]; no "click here" links
  [ambiguous-link]; no unresolved slots or lorem ipsum [placeholder-text].
- Write whole translatable messages, never sentences assembled from fragments.
- One date format per column or list: relative within about a week, absolute
  after it, never both side by side.
- An empty state says which empty it is: first use, no results, filtered out,
  no permission, or failed to load.
- Errors without blame, jokes or exclamation marks.

## Accessibility floor

WCAG 2.2 AA unless the project sets a higher bar.

- Native semantics first (button, a, label, input, table, dialog, landmarks);
  ARIA only to fill gaps.
- Names and structure: every control, field and informative image is named
  [control-name] [field-label] [img-alt]; the page has a language, title, main
  landmark and ordered headings [html-lang] [doc-title] [missing-main]
  [heading-skip]; ids are unique and references resolve [duplicate-id]
  [aria-reference].
- Keyboard: everything operable, logical order, no traps, visible focus, no
  positive tabindex [positive-tabindex], skip link on content sites.
- Zoom and reflow: 200% text and 320px width without loss; never block pinch
  zoom [viewport-zoom].
- Test with a keyboard and, when available, a screen reader (VoiceOver,
  TalkBack, NVDA, Narrator, Orca). If you could not, say so.

## Internationalization and resilience

- Leave room for 30-40% longer strings; test the longest realistic value, an
  empty value and a huge number in every slot. The worst-case catalog and the
  fixes for what breaks are in [stress test](stress-test.md).
- Use logical properties (`margin-inline`, `inset-inline-start`) so RTL works.
- Localize number, date and currency formats; respect plural rules; never bake
  text into images.

### Chinese and bilingual interfaces

A product in two languages is designed in both from the first screen, not
translated at the end.

- **Declare the language.** `lang` on `<html>` (`zh-Hans`, `zh-Hant`, `en`) and
  on any fragment in the other language. The same code point is drawn
  differently for Chinese and Japanese; without `lang` the browser guesses.
- **Stack order.** Latin families first, then the Chinese ones (PingFang SC,
  Microsoft YaHei, Noto Sans CJK SC), so letters and digits come from the Latin
  face and Han characters from the Chinese one. Check on Windows as well as
  macOS: the system Chinese fonts differ in weight and width.
- **Emphasis.** No italics and no uppercase for Chinese: both are synthesized
  or do nothing. Use weight or colour. Chinese system fonts ship few weights,
  so 500 may render as regular; keep emphasis to 400 against 600 or 700 and
  look at it on each platform.
- **Tracking.** Letter-spacing tuned for Latin headings (negative on display,
  positive on caps) is not applied to Chinese text.
- **Size and leading.** Han characters are denser than Latin letters at the
  same size: nothing below 12px, body 14-16px, line height about 1.5 in UI and
  1.6-1.8 for reading.
- **Line length.** 25-40 Han characters for reading, where Latin takes 45-75
  letters. A width in `ch` holds about half as many Han characters as its
  number.
- **Mixed text.** Decide once whether a gap separates Han characters from Latin
  words and digits, apply it in every string (or with `text-autospace` where
  the browser supports it), and never mix the two habits. Chinese sentences use
  full-width punctuation, Latin ones half-width.
- **Length.** The same label is often one and a half to two times wider in
  English than in Chinese. Size controls by content, lay out for the longer
  language, and render every state in both. A button that fits "保存" must
  still fit "Save changes".
- **Numbers and dates.** Format per locale with the platform's formatter, not
  by hand: "2026年12月3日" and "3 Dec 2026", "1.2 万" and "12K". Units stay
  with their number in both.
- **Names and order.** One name field, not first and last. Sort Chinese text
  with a locale-aware collator.
- **Switching.** Each language is named in itself ("中文", "English"), never by
  a flag. Switching keeps the user's place and input, and the choice is
  remembered.
- **Copy authority.** A translation is copy like any other: it is traced to an
  approved source or marked provisional in the content inventory, in both
  languages. Review both; the reviewer's own language first.
- **Worst case.** The stress set carries the longest plausible string in each
  language, and a mixed one ("张伟 (Zhang Wei) – Senior Site Reliability
  Engineer").

## Anti-patterns: the generic "AI default" look

These are evidence, not a ban list. Each is what an undecided axis looks like,
and each is legitimate when the brief or the content earns it; then make it
accessible (contrast, names, reduced motion). Flag them in critique and ask
what decision is missing. Lists of "tells" date quickly, and a rule pack applied
to every page breeds its own uniform look, so fix the cause, not the symptom.

1. Purple-to-blue gradients, gradient-clipped headlines, glowing blobs, glass on
   everything [gradient-text].
2. Emoji as icons, bullets or status indicators in product UI [emoji-icon].
3. Everything centered; the reflexive hero of giant headline, subtitle and two
   buttons.
4. Card soup: every block boxed, cards inside cards, border plus shadow plus
   fill on one element.
5. Pill-shaped everything or inconsistent radii [radius-scale].
6. A rainbow of accents; badges on everything; status colors used decoratively.
7. Low-contrast gray-on-gray "minimal" text [low-contrast].
8. Fake data that looks fake: John Doe, Acme, lorem ipsum, 99.9%, round numbers,
   five-star testimonials [filler-copy] [placeholder-text].
9. Vanity dashboards: KPI tiles without definitions, baselines or a question.
10. Decorative motion: everything fades in on scroll, hover-scale on every
    card, staggered lists on daily screens, infinite pulsing and glows.
11. Marketing slogans inside tools ("Supercharge your workflow").
12. Placeholder-as-label inputs, nameless icon buttons, disabled buttons with no
    explanation.
13. Modals for everything; toasts for errors that need action.
14. Desktop layouts squeezed onto phones; hover-only affordances on touch;
    sticky hover, tap flashes and zooming inputs that mark a site as "not an
    app".
15. Dark mode by inversion; pure white text on pure black where the platform's
    own dark palette does not call for it.
16. The identical grid of icon, heading and sentence; three equal cards in a
    row by reflex; a label above every heading; numbered section markers;
    sparklines or progress rings standing in for content.
17. A stripe of colour down one side of a rounded card, a thin border with a
    wide soft shadow, glow behind dark surfaces, a grid or noise background as
    texture.
18. A whole saturated look adopted as a costume: cream with a serif and
    terracotta, near-black with neon glow, hairline broadsheet with italic
    serif, flat ink with hard offset shadows; monospace worn to seem technical.
19. Copy tells: inflated words, stock openings, virtue words, invented specifics
    ([landing pages and copy](landing-page.md#copy-tells)).
20. Unthemed browser surfaces next to a themed page: text selection, caret,
    scrollbars, focus rings, underline offset.

## Critique protocol

A model cannot tell whether an interface looks good. It can measure, count and
compare against a stated rule; the person who will use or approve the interface
judges the rest. So the critique has two outputs: checks you settle with
evidence, and questions you hand to the reviewer. Never give a design a score,
and never report that it looks good, clean or polished.

Run every step before each review request and hand-off. In `critique` mode for
an existing interface, run steps 0-4 and report; fixes then go through a normal
prototype.

**0. Is the evidence valid?** A screenshot with a blank region, an unfinished
entrance, a missing font or a console error is not a picture of the design.
Recapture before checking anything.

**1. Render** every affected state at the target sizes and themes.
`pfui.py serve` (it runs until stopped, so start it in the background) then
**Sheet** shows all states at mobile and desktop widths in one view. Switch
**Data** to the worst case, and **Motion** to slow and to reduced.

**2. Look before you lint.** Go through the rendered result and write down what
breaks a rule before reading any tool output; lint results narrow attention to
what tools can see. When the harness can run a sub-agent, have a fresh one do
this from the screenshots without the build history.

**3. Run `pfui.py check`** (or `pfui.py lint` on an existing interface). An
empty result is reported with what was scanned, never as "clean".

**4. Sort every observation into one of two kinds.**

*Checks* have a yes-or-no answer that someone else could reproduce. Answer each
with pass, fail or not checked, and the evidence: the state, size, selector,
measured value or screenshot.

*Judgements* are whether it looks right, feels right, has character, or which
of two is better. Do not answer them. Turn each into a question the reviewer
can answer by looking, and say what you observed that made you ask.

| Area | Checks you answer | Questions for the reviewer |
|---|---|---|
| Task | The primary action is present, named and reachable in each state; the first view contains the answer the brief asked for | "What is this screen for?" "What would you do first?" |
| Hierarchy | One primary action per view; the largest and heaviest text is the item the brief ranked first; count of competing accents | "What did you notice first, second, third?" |
| Layout | No overflow or clipping at each size; spacing values on the scale; items per group and top-level destinations counted | "Does anything look crowded, lost or out of line?" |
| Type | Sizes, weights and families counted against the scale; line length in characters; numerals tabular where compared | "Is anything hard to read?" |
| Colour | Contrast ratios in every theme; colour never the only signal; each meaning-bearing colour used for one meaning | "Does any colour mean two things to you?" |
| States | Each affected state exists and is reachable; none is the generic default | "Is anything missing when it is empty, loading or failing?" |
| Interaction | Keyboard path completes the flow; focus visible and returned; names present; targets at size; feedback on press | "Where did you hesitate or click twice?" |
| Motion | Each animation passes the gate; curve, duration and origin are tokens; interruptible; reduced form present | "Did anything feel slow, or move when it did not need to?" |
| Content | Every string traced to evidence or approved copy; no filler, invented claim or brief text; one term per thing | "Is any wording unclear or untrue?" |
| Platform | Navigation and controls are the platform's own; no decorative band on an Operate surface | "Does it feel like it belongs on this device?" |
| Direction | Each promise of the direction, stated checkably, holds on every screen; every value on screen is on the spec page | "Does it look like this product, or like any product?" |
| Resilience | Worst-case set, narrow and wide, 200% text, empty and huge lists: what broke | "Would your real data fit here?" |

Give every failed check a severity.

| Severity | Meaning |
|---|---|
| P0 | Blocks the task, loses data, or excludes a user (keyboard, screen reader, contrast) |
| P1 | A user would ask for help or make an error |
| P2 | Noticed, tolerated, costs trust |
| P3 | Polish |

Tie-breaker: would a user contact support about it?

**5. Fix** every P0, then the top P1s. Classify each defect first: a missing
token, a one-off that ignores an existing component, a mismatch with the
direction, or a local slip. The class decides where the fix goes.

**6. Verify the fixes without starting a new hunt.** Re-render and mark each
finding resolved, partly resolved or unresolved. New findings wait for the next
round.

**Ready for review**: no failed check at P0 or P1, no lint or contract errors,
every check that could not run listed as not checked, and the questions handed
to the reviewer with the preview. Whether it is good enough to approve is their
answer, not yours. Keep checks, findings and evidence in the handoff, never in
the product. In a later critique of the same surface, start from the previous
findings and the reviewer's earlier answers, and say what changed since.
