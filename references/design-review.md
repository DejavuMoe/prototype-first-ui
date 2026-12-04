# Project-owned review contract

`design-review.json` belongs to this skill's project workflow. It needs no
external recorder or editor. `pfui.py init` writes it, `pfui.py submit` moves
files to `needs-review`, and the user's decision is recorded by the review
workbench or, when they gave it in conversation, by `pfui.py approve` and
`pfui.py revise`. Beside it, `review-log.json` keeps every round as it was
presented, the comments and the decisions
([review rounds](tooling.md#review-rounds)); the tools write both, and
neither is edited by hand.

```json
{
  "schemaVersion": 1,
  "assets": [
    {
      "path": "index.html",
      "status": "needs-review",
      "approvalEvidence": null
    }
  ]
}
```

A prototype has two records: its entry and its spec page (`system.html`). The
spec page is approved first, at the language freeze, and its approval stands
until a rule or a scale step on it changes. One record per exact path relative
to the design project; use forward slashes,
no absolute paths or parent traversal. Status is `draft`, `needs-review`,
`changes-requested`, or `approved`.

## Recording an approval

```sh
pfui.py approve designs/<name> --asset index.html --evidence "<their words>"
```

`--evidence` is a concise reference to the actual user instruction and the
version reviewed. Do not copy sensitive chat history or invent a receipt; a
nonempty string is only a structural check, not proof that the user said it.
The command accepts a file only from `needs-review`, and writes nothing when it
refuses. It also refuses while a comment of the user's on that file is open,
when the file changed after the round that presented it, and for a screen
while the language (`system.html`) is not approved. An approval given in the
workbench records the same thing, with evidence that names the round and the
time (`Approved in the review workbench, round 3 on 2026-12-04 09:12 UTC:
<their words>`). On success the record reads:

```json
{
  "path": "index.html",
  "status": "approved",
  "approvalEvidence": "User, 2 Dec: approved the orders screen as shown.",
  "fingerprint": {
    "algorithm": "sha256",
    "files": {"index.html": "9f2c...", "app.css": "41ab...", "styles/tokens.css": "c07e..."},
    "mapping": "5d1e..."
  }
}
```

The fingerprint is what the approval covers: the content hash of the file and
of every file in the matching surface's `prototype.files`, plus a hash of that
surface's prototype mapping. For the spec page it covers `system.html` and the
system styles `pfui.json` lists. Text is hashed with LF line endings, so a
checkout that converts them still matches; binary files are hashed as they are.
Never write or edit a fingerprint by hand.

Approval covers those bytes and nothing later. `pfui.py status` shows each
approval as `current`, `changed` or `missing` (recorded before fingerprints
existed), and `pfui.py check` warns about a changed one, as an error with
`--final`.

A revision is presented again with `pfui.py submit`, which returns the file
to `needs-review` and clears `approvalEvidence`; the next approval writes a
new fingerprint. A project raised to `strict` after an approval keeps it: the
fingerprint goes on covering the files the page loads, and the implementation
gate asks for one `pfui.py approve` to re-fingerprint against the contract's
file list. Additions to the spec page are approved with
the screen that needs them. Revocation sets `changes-requested`. A preview,
successful check, or praise with requested changes is not approval. Keep
historical versions in Git or separate asset paths, not duplicate records for
the same path.

For product UI, `ui-contract.json` owns state and dependency mappings; the review
file owns user approval. The surface `status` mirrors it: when you record
approval here, set the matching surface to `approved` (later `implemented`).
The implementation gate requires both, and `pfui.py check` reports a surface
that claims approval the review file does not hold. `prototype.files` must include the entry, asset and all
local CSS/JS/fonts/images/fixtures needed to reproduce the reviewed surface.
Snapshot shared design-system assets inside this design project with their source
revision. Mutable remote assets cannot be frozen by this gate; use local permitted
copies for approval or explicitly report that exact reproduction is blocked.

`pfui.py gate implementation-gate` verifies the current approval, the
fingerprint against the files on disk, the contract, the content inventory and
the source register. It reads no history, so it gives the same answer after a
squash merge, a rebase or a commit that mixes design and code. It rejects
symlinks in the file list. Production mappings may evolve; changing prototype
mappings requires review. With `--design-commit <sha>` it also requires that
commit to be an ancestor of `HEAD`, to touch only the design project and
`docs/ui/`, and to hold every reviewed file as it is now. The validator cannot
discover every runtime dependency or judge consent: audit the file list and
the actual user approval.

For standalone prototypes and design-system previews, this record is optional unless
approval tracking is needed. Do not fabricate UI contracts or Git commits to use
it. Record the source revision in handoff when approval exists.

## Approvals recorded before 4.1

An `approved` record with no fingerprint still names a real approval, but
nothing ties it to the files. When the deliverable is demonstrably what the
user approved, run `pfui.py approve designs/<name> --asset <file>`: it keeps
the recorded evidence and adds the fingerprint. Otherwise return the file to
`needs-review`. Until then the gate passes only with `--design-commit <sha>`.

## Upgrading a 2.x project

Version 3 reads approval only from `design-review.json`. Status kept elsewhere
(an older metadata file, a design tool's flag, a ticket) is historical evidence:
leave it in place, copy the relevant asset paths into the new template as
`needs-review`, and complete the UI dependency list where applicable.

An old `approved` flag alone is insufficient. Reuse prior explicit approval only
if its evidence is available and the complete deliverable is demonstrably
unchanged; otherwise obtain approval of the current version. Record it with
`pfui.py approve` before running the gate. Existing
`ui-contract.json` schemaVersion 2 and content/source inventories remain usable.
