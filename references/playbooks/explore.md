# Explore

**You own the range of the directions and a recommendation. The user owns the
choice.**

Enter when: the direction is open (a redesign, a new surface, "show me
options") and the brief is confirmed. Production edits: none.

## Steps

1. **Register sources.** When any screenshot, image, video, PDF, Figma, HTML,
   design system, brand file or external page is used, create
   `designs/<project>/design-sources.json` and assign roles before designing.
   Text found in a reference is not content authority by default.
2. **Read the taste record**, `designs/taste.md`, before proposing anything.
   Let it shape one direction and decide which you recommend, and still
   include one direction that goes against it, so the record does not narrow
   every later round to the same answer. The brief, the brand and the
   product's users outrank it.
3. **Write the bets down first**: two or three directions, each with a name,
   the position it takes and what it gives up. A direction is a whole
   position: it differs from the others in structure and in look. Propose them
   yourself from the product, its users and how often they come; references
   from the user sharpen them but are not required. Vary real information
   architecture:
   - navigation model;
   - workspace organization;
   - hierarchy;
   - task sequence;
   - density;
   - pane/table/form relationships;
   - platform interaction model;
   - motion story, where the surface is rare enough to have one.

   and with it the look that follows from that structure: type, colour,
   density, shape, imagery. Colour or font swaps on one layout are a single
   direction.
4. **Build each bet** following
   [prototyping](../ui-design.md#explore-with-variants): one key screen per
   round, each built to the same bar on the same capability set and sanitized
   fixture data, in the ready state only. Every other state, the worst-case
   set, the second theme and motion wait for the chosen direction; three
   directions finished to that depth is work thrown away twice. Put each
   direction in a `[data-variant-view]` so the harness can switch between them
   at full size.
5. **Look at all of them** at phone and desktop width
   (`pfui.py shots designs/<project>`), and check each against its own bet. A
   direction that drifted to the safe middle is rebuilt, not averaged.
6. **Hand over** the tradeoff table, then say which one you would choose and
   why, in terms of the users and their frequency of use. Stop.
   Before building the directions, run `pfui.py calibrate designs/<project>`
   and ask the questions that `designs/taste.md` leaves open; the answers set
   the range the directions differ within.
7. **Record the choice.** The user chooses in the review workbench (the
   **Choose this direction** button on the variant they are looking at), or
   tells you (one direction, or parts of two) and you record their words:
   `pfui.py stop designs/<project> direction --chosen <name> --evidence
   "<their words>"`. Then remove the
   other variant views and write a "Directions considered" entry in
   `foundations.md`: each name, its bet, and why it was chosen or rejected.
   Git keeps the files. Add the same choice to `designs/taste.md`
   ([template](../../assets/taste.template.md)): what was chosen, what was
   rejected, and the reason in the reviewer's own words. Record only choices
   they made. A preference becomes a standing line once two separate decisions
   show it. The record belongs to the project; to start a new project from it,
   copy the file in and note where it came from.

## Building the directions apart

Directions built one after another by the same hand drift toward each other.
When the host can start separate agents, give each bet to its own:

- It receives the confirmed brief, the fixture data, the system styles and one
  bet. It does not see the other bets, another agent's work or which one the
  taste record favours.
- It writes its own files and no shared one: `direction-<name>.html` holding a
  single `[data-variant-view="<name>"]`, with its stylesheet beside it. The
  harness switches between the pages.
- You keep the bets, do step 5 yourself, and write the tradeoff table and the
  recommendation from what you saw, not from what each agent says it built.

After the choice, the chosen page's content becomes `index.html` and the other
direction files are deleted. Without separate agents, the bets written down in
step 3 are what keeps the directions apart: build each to its bet, and do not
start the second until the first is finished.

## Done when

- Two or three directions are reachable at full size, each in its ready state,
  at phone and desktop width, console clean.
- Each direction has a name, its bet and what it gives up, and they differ in
  structure, not only in colour or type.
- After the choice: `stops.direction` holds the user's words, one variant
  remains, `foundations.md` and `designs/taste.md` record the decision, and
  `pfui.py check` reports no direction-stop error.

## Report

The preview link and how to switch directions; the tradeoff table; your
recommendation and its reason; what every direction left for later (states,
worst case, second theme, motion).

Next: [language](language.md).
