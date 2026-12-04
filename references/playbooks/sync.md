# Sync

**You own naming every mismatch and which side is right. You do not own
changing the intended design: that goes back to the user through the
prototype.**

Enter when: prototype and production disagree, before a release, or whenever
someone has edited either side. Production edits: only after each mismatch is
classified.

## Steps

1. Capture current prototype and production evidence: DOM copy per state,
   screenshots at the same sizes and themes (`pfui.py shots`, then
   `pfui.py shots --production` and `pfui.py compare`), the motion table
   against what actually runs, and production token values and component
   states against the spec page.
2. Classify each mismatch: production missed the design; production was
   changed on purpose without the prototype; the prototype moved on and was
   never implemented; or a known gap already recorded.
3. Choose the authoritative side according to source roles and approval
   history. `pfui.py status` shows whether each approval still covers its
   files.
4. If intended UX changed, update the prototype and take it through
   [approve](approve.md) first.
5. If production missed the approved design, repair production directly.
6. Update the UI contract and content inventory; set a surface to `drift`
   while a mismatch is open and back to `implemented` when it is closed.

Never update both sides in one opaque commit.

## Done when

- Every mismatch is classified and has an authoritative side.
- Each is repaired, sent back through the prototype, or recorded in the
  contract as a known gap with its reason.
- No surface is left at `drift` without an open item the user knows about.
- A fresh comparison shows the repaired states as pairs.

## Report

The classified list of mismatches, what was repaired on which side and in
which commit, what is waiting for the user's decision, and the comparison
page.

Next: [prototype](prototype.md) for an intended change; otherwise done.
