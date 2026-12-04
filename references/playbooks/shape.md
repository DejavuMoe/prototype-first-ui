# Shape

**You own the brief. The user owns whether it is right.** No pixels and no
code: the output is a brief the user confirms.

Enter when: an idea has no defined interface. Production edits: none.

## Steps

1. Read whatever exists: notes, a competitor the user named, a data model, an
   API. Never invent a capability to make the idea bigger. Draft the brief
   yourself from that; the user corrects a proposal faster than they answer a
   questionnaire.
2. Ask at most a few questions, in one batch, only where the answer changes the
   design: who uses it and how often; the one job it must do well; what they do
   today instead; what exists already (brand, system, data, platform); what is
   out of scope. For a persuasive surface use the intake in
   [landing pages](../landing-page.md#ask-before-designing). State an
   assumption for anything left open.
3. Write the brief, in the handoff and never in the product:
   - the user, the job, the frequency, and so the surface mode;
   - the smallest set of screens and the main flow through them, as a list;
   - the objects and the states each can be in;
   - what success looks like, and what is deliberately left out;
   - the direction as checkable promises
     ([decide every axis](../design-quality.md#decide-every-axis));
   - open questions.
4. Write it into the project's `brief.md` (`pfui.py init` creates it from a
   template; delete a section that does not apply) and stop for confirmation.
   The user confirms in the review workbench, or tells you, and then you
   record their words: `pfui.py stop designs/<project> brief --evidence
   "<their words>"`.

## Done when

- The user has confirmed or corrected the brief in their own words.
- `pfui.json` holds those words in `stops.brief`, and `pfui.py status` no
  longer shows the brief as the current stop.
- No screen, variant or production file was written.

## Report

The brief, each assumption you made in place of a question, and the open
questions that remain.

Next: [explore](explore.md), or [prototype](prototype.md) when the direction is
already known.
