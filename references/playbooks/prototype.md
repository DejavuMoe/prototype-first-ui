# Prototype

**You own a prototype that is ready to be judged: every state, seen rendered,
with nothing invented. The user owns the judgement.**

Enter when: a visible feature is new or changes, a direction has been chosen,
or the remaining screens are to be built from an approved language. Production
edits: none.

Start from the current approved prototype and bound design system, and edit it
in place. Unless the user asks for exploration, produce one coherent extension.

## Steps

1. Read current production behavior and affected interfaces.
2. Read the approved design, UI contract, content inventory and source
   register.
3. Choose where the prototype is built
   ([build medium](../ui-design.md#choose-the-build-medium)) and modify only
   the design scope.
4. Cover changed ready/loading/empty/error/permission/progress/cancel/retry
   states.
5. Use sanitized data in `demo` and `worst` sets, and mock async behavior.
6. Run the interaction and motion pass
   ([prototyping](../ui-design.md#interaction-and-motion-pass)): states on
   every control, keyboard and touch walk-through, the motion gate, reduced
   motion.
7. Break it with the worst-case set and fix what breaks
   ([stress test](../stress-test.md)).
8. If the change added or altered a token, a component or a rule of the
   language, update the [spec page](../design-system.md#the-spec-page) in the
   same change; otherwise leave it and say so.
9. **Render and look.** `pfui.py probe designs/<project>` measures every state
   as rendered and names the element at fault; fix what it finds before
   anyone looks. `pfui.py shots designs/<project>` captures every state
   and data set at phone and desktop width; read the contact sheet first, then
   the screenshots that look wrong. Serve over HTTP (`pfui.py serve`, kept
   running in the background) for what a screenshot cannot show: interactions,
   console errors, motion slowed and reduced. Where the host can start another
   agent, the look is taken by one that did not build the screen
   ([a second look](../harness-adaptation.md#a-second-look)).
10. **Content.** Enforce the [content contract](../content-contract.md):
    capture rendered DOM strings and text-bearing attributes from each state
    URL, create or update `content-inventory.json`, classify every string and
    run `pfui.py content check`.
11. Go through the [critique](../design-quality.md#critique-protocol): fix
    blockers and collect the questions for the reviewer.
12. Present and stop: `pfui.py submit designs/<project> --asset <file>
    --note "<what is new, what is simulated, what you are unsure of>"
    --question "..."`. It sets the record to `needs-review`, captures every
    state and records what changed since the last round. When comments come
    back, `pfui.py feedback` lists them; change the prototype, answer each
    with `pfui.py resolve`, and submit the next round.

Recommended structure:

```text
designs/<project>/
├── design-review.json
├── ui-contract.json
├── design-sources.json       # when external/multimodal sources are used
├── content-inventory.json
├── index.html                # variants as [data-variant-view], states inside
├── styles.css
├── fixtures.js
├── screens/
├── components/
├── assets/
└── screenshots/              # prototype/ and production/, written by shots
```

Create only files the deliverable needs; plain HTML/CSS/JS or the existing
stack is sufficient. `pfui.py init app --name <Name> --platform <p> --rigor strict`
creates the shell, copied system styles, the spec page (`system.html`), state
views, `pfui.json`, `design-review.json` and `ui-contract.json` in one step;
add `--change` for a change to an aligned product. Keep small changes
diff-readable and list visual and behavior dependencies in the UI contract. No
external editor or runtime is required.

Commit meaningful iterations separately:

```text
design: explore <surface>
design: prototype <workflow>
design: revise <workflow>
```

## Done when

- `pfui.py check designs/<project>` passes, and `pfui.py gate design-scope
  --repo .` reports no change outside the design scope.
- Every changed state was seen rendered at the target sizes, in each theme in
  scope and with the worst-case set; what could not be seen is listed.
- `content-inventory.json` covers the rendered strings with none unclassified.
- No failed check at P0 or P1 remains from the critique.
- The record is `needs-review` and `pfui.py status` shows it waiting on the
  user.

## Report

The report in `SKILL.md`, with the review hand-over: the preview link and what
to switch on it, the change note with its state table and what is simulated,
and the questions for the reviewer. Say who took the look: a separate agent or
you.

Next: [approve](approve.md) on the user's explicit approval; a change request
returns here.
