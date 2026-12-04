# Critique

**You own findings with evidence. You do not own the verdict on taste, and a
critique that was asked only to review changes nothing.**

Enter when: an existing interface is to be judged ("make it better", a design
review). Production edits: defect repairs only, and only when the user asked
for fixes; design findings go through [prototype](prototype.md).

## Steps

1. Render the existing surface at its real sizes, themes and states. For a
   prototype, `pfui.py shots`; for a running product with `production.run`
   recorded, `pfui.py shots --production`.
2. Look at it before reading lint output. Where the host can start another
   agent, have one that has not read the brief do this from the screenshots
   ([a second look](../harness-adaptation.md#a-second-look)).
3. Run `pfui.py lint` on available HTML and CSS.
4. Answer the [critique](../design-quality.md#critique-protocol) checks with
   evidence. What cannot be measured goes to the user as questions, not as a
   verdict.
5. Report findings by severity (P0-P3), each with the state, size and element
   it concerns, the standard it misses, and its lane: defect repair or design
   change.
6. Repairs may be applied when the user asked for fixes; design changes become
   a normal `prototype`.

## Done when

- Every finding names its state, size and element, the standard it misses, a
  severity and a lane.
- Every check that could not run is listed as not checked.
- Nothing was changed unless fixes were asked for, and then only defect
  repairs, each in its own commit.

## Report

Findings ranked by severity with their evidence and lane, the repairs made
with their commits, the questions for the reviewer, and what was not checked.

Next: [prototype](prototype.md) for the design changes the user wants.
