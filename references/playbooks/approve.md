# Approve

**You own recording an approval exactly. The user owns giving it.** Approval
is a state transition, not a mood.

Enter when: the user explicitly approves the exact deliverable that was
presented as `needs-review`. Production edits: none; design metadata and a
commit only.

Require the exact path or an unambiguous immediately preceding version. Praise
and change requests are not approval, and it is never recorded for a file the
user has not been shown.

## Steps

1. Re-capture strings; no unclassified or removal-pending content may remain.
2. Record the approval:

```bash
python <skill>/scripts/pfui.py approve designs/<project> \
  --asset <approved-file> --evidence "<the user's words, or a reference to them>"
```

   An approval the user gives in the review workbench is recorded there and
   needs no command; this one is for an approval given in conversation. It
   refuses a file that is not `needs-review`, a missing `--evidence`, a file
   with an open comment of the user's or changed since it was presented, and
   a contract, content inventory or source register that is not ready for
   implementation; a refusal writes nothing. Otherwise it sets the file to
   `approved` in `design-review.json`, moves the matching `ui-contract.json`
   surface to `approved`, and stores a fingerprint: the content hash of the
   file and of every prototype file the surface declares
   ([review contract](../design-review.md)). Surface statuses: `prototype`
   while drafting, `needs-review`, `approved`, `implemented` once
   [implement](implement.md) lands, `drift` when [sync](sync.md) finds a
   mismatch.
3. Commit the design on its own where the history allows it:

```text
design: approve <workflow>
```

4. Pass the implementation gate before any production edit:

```bash
python <skill>/scripts/pfui.py gate implementation-gate \
  designs/<project> --asset <approved-file>
```

The gate compares the files on disk with the fingerprint, so it holds through
a squash merge, a rebase or a commit that also carries code, and it closes the
moment a reviewed file or its mapping changes. An edit after approval returns
the file to `needs-review`; `pfui.py check` and `pfui.py status` report an
approval that no longer covers its files. A team that requires the approval in
a commit of its own adds `--design-commit <sha>`, which also checks that the
commit is an ancestor of `HEAD` and touches only the design project and
`docs/ui/`.

## Done when

- `pfui.py status` shows the file `approved` with approval `current`.
- `pfui.py gate implementation-gate` passes for it.
- The evidence recorded is what the user said about this deliverable.

## Report

What was approved, the evidence recorded, the gate result and the first slice
you propose to implement.

Next: [implement](implement.md).
