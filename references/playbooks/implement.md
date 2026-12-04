# Implement

**You own one slice of production that matches the approved prototype. You do
not own design decisions: a gap in the prototype goes back to it.**

Enter when: the exact deliverable is approved and
`pfui.py gate implementation-gate` passes. Production edits: yes, the scoped
slice only.

## Steps

1. Run the gate. If it fails, stop: the prototype changed or was never
   approved.
2. Produce a compact implementation map before editing:

   | Prototype surface/state | Production route/window | Components/files | Existing interfaces | Tests |
   |---|---|---|---|---|

3. Implement the smallest complete vertical slice. Reuse production
   abstractions. Prototype code is specification, not a runtime dependency:
   production never imports `designs/**` or fixtures.
4. Motion is implemented with the production stack's own primitives and the
   project's motion tokens, matching the approved curve, duration, origin and
   reduced-motion form.
5. Carry the worst-case fixture into the project's tests or stories as the
   regression case.
6. Update `ui-contract.json` as the slice lands: the production mappings, the
   surface `status` set to `implemented`, and `production.run` with how the
   product is started and the URL of each state the slice can reach
   ([shots](../tooling.md#shots)), so the comparison can be repeated by anyone.
7. Keep design and implementation commits separate.

A full redesign ships slice by slice, each one leaving the product usable and
each verified before the next starts; old and new may coexist behind a route or
a flag, and the contract records which surfaces have moved. Typical slices:

1. tokens/foundations and application shell, checked against the spec page;
2. primary navigation/workspace;
3. core task flow;
4. secondary actions/dialogs;
5. loading/empty/error/progress states;
6. interaction feedback and motion, from the prototype's tokens and timeline;
7. accessibility, keyboard, window, and platform polish.

## Done when

- The slice runs in the real product and its project tests pass.
- `ui-contract.json` maps the slice's states to production files, interfaces
  and tests, with `status` `implemented`.
- The gate still passes: no reviewed prototype file changed while implementing.
- Design and production changes are in separate commits.

## Report

The implementation map, what landed in this slice and what remains, the tests
run, and anything the prototype did not specify that you had to send back.

Next: [verify](verify.md) for this slice, before the next one starts.
