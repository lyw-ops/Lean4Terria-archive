# Aglet addition in double precision: native rejection of the old undetected control

2026-11-19, Claude session, supplement requested by Root. Only this directory was written; the
released equipment sources and `.lake/original-player-equipment/` are unchanged (checked by hash).

## What was open

Control `aglet-added-in-double` of the equipment delivery (the Aglet's `moveSpeed + 0.05` computed in
double precision and rounded) was built and linked but not rejected: none of the 2,998 updates lands
on a rounding boundary. That result stays as recorded in the old `controls/results.json`.

## Inputs

Root supplied four `moveSpeed` start values (`equipment-double-counterexamples.json`, declared there as
plain IEEE arithmetic) for which the two computations differ by one unit in the last place.
`search.py` here looked for such a state among ordinary ones: slots 3–7 holding nothing, an Aglet or
an Anklet of the Wind, each with no prefix or prefix 73–76, starting from 1.0 or from 12 values a
buff step could leave (1.05 … 1.5, 0.5, 0.75) — **2,093,663 states, none differs**
(`search-results.json` is empty). So the difference is shown only for the declared start values;
nothing here claims they occur in play.

## Native runs

`rounding-scenarios.json`: four timelines, one per start value, six updates each (Aglet; nothing;
Aglet with prefix 73; Anklet; two Aglets; Aglet). The probe and capture script are byte-identical copies
of the released ones. As before, each update runs the real `ResetEffects`, writes the declared
`moveSpeed` (the stand-in for what `Update` did before `UpdateEquips`), then the real `UpdateEquips` and
`UpdateArmorSets` on a private copy of the desktop executable
(`d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`; installed hashes unchanged, no
exception, no random draw). Capture: `effects-i4e19i39/native.json`.

For each of the four start values the original's `moveSpeed` after the Aglet is the single-precision
sum Root computed, not the double-precision one:

| start bits | original | double variant |
|---|---|---|
| 925141723 | 1028445974 | 1028445973 |
| 1031823923 | 1038534810 | 1038534809 |
| 822369566 | 1028443342 | 1028443341 |
| 922686737 | 1028445382 | 1028445381 |

## Replays (existing executables, nothing rebuilt)

- Released `build/effects/effectsreplay`: **4 timelines pass, 24 updates, 1,008 field comparisons,
  nothing else changed** (`production-replay.log`).
- The original control executable `controls/aglet-added-in-double/effectsreplay/effectsreplay` (the
  hash recorded in the old results): **exit 1, first difference in update 0 of all four timelines**
  with exactly the bits of the table (`mutant-replay.log`).

So the control is rejected at run time on native records once the start value is one of these; on
every state reachable with the supported items that the search covered it is indistinguishable.
Hashes: `source-sha256.json`.
