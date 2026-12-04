# Language

**You own turning the chosen direction into rules that hold on every screen.
The user owns approving them.** From here the scale is closed.

Enter when: a direction is chosen and no second screen exists yet. Production
edits: none.

## Steps

1. Turn the chosen direction into the
   [spec page](../design-system.md#the-spec-page): the direction in one
   sentence, the rules that hold on every screen, the closed scales, and the
   components the key screen uses in every state.
2. Finish the key screen to the full bar, which the direction round skipped on
   purpose: every state, interaction, motion, the worst case, both themes when
   both are in scope.
3. Render both and check them: `pfui.py shots designs/<project>` for the key
   screen, `--page system.html` for the spec page, then
   `pfui.py check designs/<project>`.
   Settle the accent colour and the voice with the user first (`pfui.py
   brand designs/<project>` shows what is open; `pfui.py tokens accent` and
   `pfui.py tokens sync` apply a colour).
4. Present the two together and stop: `pfui.py submit designs/<project>
   --asset system.html --asset index.html --note "..." --question "..."`.
   It sets both to `needs-review` and records the round.
5. Answer what the user comments (`pfui.py feedback`, then `pfui.py resolve`)
   and submit again until they approve the language. They approve in the
   review workbench; if they approve in conversation instead, record it:
   `pfui.py approve designs/<project> --asset system.html --evidence
   "<their words>"`. Commit the design.

From here the remaining screens use only what the page holds. A screen that
needs something new adds it to the page in the same change and names it in the
review; a change to an existing rule or scale step reopens the language
approval, not just the screen.

## Done when

- The spec page states the direction and its rules, and shows every scale and
  every component of the key screen in each state, with no literal value
  beside the scale.
- The key screen has every state, the worst case, motion and each theme in
  scope, rendered and seen.
- `system.html` is `approved` with a fingerprint, and `pfui.py status` shows
  the language stop passed.

## Report

The spec page and the key screen as preview links, in each theme; the rules of
the language in plain words; what was checked and what was not.

Next: [prototype](prototype.md) for the remaining screens.
