# Verify

**You own the evidence that production matches the approved prototype. You do
not own the verdict that it looks right.** Tests prove behaviour, not
appearance.

Enter when: a slice has been implemented, or an existing slice is to be
checked. Production edits: defect repairs; anything else only when already in
the contract.

## Steps

1. Repeat content capture against production rather than trusting the
   prototype inventory.
2. Capture both sides at the same size, theme, data and state, under the same
   file names:

```bash
python <skill>/scripts/pfui.py shots designs/<project>
python <skill>/scripts/pfui.py shots designs/<project> --production
python <skill>/scripts/pfui.py compare \
  designs/<project>/screenshots/prototype designs/<project>/screenshots/production
```

   `--production` reads `production.run` from the contract and needs the
   product running; it lists every prototype state that has no production URL
   recorded, and those stay unverified. Without a `run` record, capture
   production by hand under the prototype's file names.
3. Have the pairs read by someone who did not write the implementation where
   the host allows it ([a second look](../harness-adaptation.md#a-second-look)).
   Whoever implemented a slice sees what they meant to build.
4. List each difference in three groups: wording, token values (colour, size,
   spacing, radius, duration), and component states. Give each difference a
   lane: production missed the design (repair production), or production is
   right and the prototype is behind (update the prototype and return it to
   review).
5. Compare at the relevant:
   - normal and minimum dimensions;
   - zoom or display scaling;
   - light/dark/high-contrast modes if supported;
   - localization/long strings if supported;
   - keyboard, pointer, touch, and assistive behavior;
   - motion: curve, duration and origin against the prototype, interruption,
     reduced motion, and dropped frames on a mid-range device;
   - worst-case data through the real data boundary;
   - desktop/mobile/native runtime variants;
   - ready, loading, empty, error, permission, offline, progress, cancel,
     retry.
6. Run project tests and inspect runtime and console errors. Record
   unsupported platforms as unverified rather than assuming parity.
7. Present the pairs and the difference list to the user.

Commit:

```text
feat(ui): implement approved <workflow>
```

## Done when

- Every changed state has a prototype and production pair, or is listed as
  unverified with the reason.
- Every difference found has a lane, and each repair is made or listed.
- Project tests pass and the console is clean in the states exercised.
- "Matches" is not reported anywhere without the pairs and the list beside it.

## Report

The comparison page, the share of pixels that differ per pair, the difference
list by group and lane, who read the pairs, and what was not verified: states
with no production URL, platforms, devices, motion feel.

Next: the next slice ([implement](implement.md)), or [sync](sync.md) whenever
the two sides are edited apart.
