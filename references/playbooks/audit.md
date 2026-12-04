# Audit

**You own a true record of what the product does today. You do not own
changing it, and you do not record what is planned.**

Enter when: a redesign or an adoption needs the current behavior established
first. Production edits: no functional change.

## Steps

1. Product UI work expects `AGENTS.md` and `docs/product/constraints.md` (with
   the content profile). When they are missing, propose creating them with the
   non-destructive `pfui.py scaffold --repo . --project-name "<Name>"
   --project-slug <slug> --surface-type operational --content-profile
   operational-strict`. It only writes templates, keeps existing files and
   never touches Git history. These are durable project files: create them
   only with the user's agreement, and pass `--allow-agents
   --allow-constraints` to `pfui.py gate design-scope` for that change.
2. Create `docs/ui/capabilities.md` from the template. Evidence should
   include:
   - users and primary product jobs;
   - routes, screens, windows, panels, and native surfaces;
   - domain objects, fields, terminology, and permissions;
   - visible actions and keyboard/pointer/touch behavior;
   - how often each surface is used, and existing motion with its tokens;
   - normal and exceptional states;
   - APIs, IPC, commands, events, schemas, persistence, and tests;
   - minimum viewport/window/device and platform behavior;
   - how the product is started locally and how each state is reached;
   - known unknowns.
3. Use file paths, interface names, test names, or runtime observations as
   evidence. Do not put planned features in this document.

Commit:

```text
docs(ui): record current capabilities and states
```

## Done when

- Every capability listed cites a file, interface, test or runtime
  observation.
- What could not be established is under known unknowns, not guessed.
- No production behavior changed.

## Report

The capability record, the surfaces covered and those left out, and the known
unknowns.

Next: [shape](shape.md) for a redesign, [adopt](adopt.md) to bring the product
under a prototype.
