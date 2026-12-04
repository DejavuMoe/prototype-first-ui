# Adopt

**You own a baseline prototype that is an accurate picture of production as it
is today. You do not own making it better.** Adopting changes nothing a user
sees.

Enter when: a product has no prototype (or an abandoned one) and the team
wants the prototype to become the source of truth, so that later changes are
designed there first and kept in step with the code. Production edits: none.

## Steps

1. **Audit** ([audit](audit.md)) the surfaces in scope. Adopt surface by
   surface, highest-traffic or most-changed first; do not attempt the whole
   product at once. One route or one dialog is a complete adoption: the
   contract lists only the surfaces brought in, and the rest stay as they are.
2. **Extract the system, do not invent one.** Read the product's real tokens
   and components ([design system](../design-system.md)); the existing token
   source stays the only one. Record in `foundations.md` what the system
   actually is, inconsistencies included, and give the baseline a spec page
   that shows it.
3. **Rebuild each surface as a prototype that matches production as it is
   today**, in the project's own stack where it can render states in isolation
   ([build medium](../ui-design.md#choose-the-build-medium)), otherwise in
   HTML on the project's tokens. Capture every state the product can reach,
   with sanitized fixtures and a worst-case set.
4. **Do not improve while adopting.** A defect you notice is a finding for
   later, listed in the handoff. A baseline that is silently better than
   production makes every later comparison lie.
5. **Map it.** `ui-contract.json` links each prototype surface and state to
   its production route, files, interfaces and tests, with status
   `implemented`, and records `production.run`: how the product is started and
   the URL of each state.
6. **Compare** prototype and production side by side at the same sizes, themes
   and states: copy by DOM capture, layout by `pfui.py shots`,
   `pfui.py shots --production` and `pfui.py compare`. Record remaining
   differences in the contract as known gaps with their reason (for example
   "native date picker not reproduced").
7. **Approve the baseline.** The user confirms that the prototype is an
   accurate picture of the product, not that the design is good. Record it
   with `pfui.py approve` like any approval and commit:
   `design: adopt <surface> baseline`.

From then on the product is **aligned**:

- A change request starts in the prototype ([prototype](prototype.md)), is
  approved, and is implemented from it. The implementation map names what
  moved.
- A defect repair made directly in production updates the prototype in the
  same change.
- Before each release, or whenever someone edits either side, run
  [sync](sync.md). Drift found late is classified, never papered over.
- When several people or agents work in the repository, `AGENTS.md` carries
  the rule so that nobody edits production UI around the prototype.

## Done when

- Each adopted surface has prototype and production pairs for every state it
  can reach, with the remaining differences recorded as known gaps.
- `ui-contract.json` maps each adopted surface and records how to reach its
  states in the running product.
- The baseline is `approved` with a fingerprint, on the user's confirmation
  that it is accurate.
- No production file changed, and no defect was silently fixed in the
  prototype.

## Report

The surfaces adopted and those left out, the comparison page, the known gaps
with reasons, and the defects noticed but not fixed.

Next: [prototype](prototype.md) for the first change, [sync](sync.md) before a
release.
