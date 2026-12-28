# Root review: OriginalEyeOfCthulhu — verdict ACCEPT-WITH-NOTES

1. leafkit verify = ACCEPT-WITH-NOTES (report: leafkit/reports/original-eye-of-cthulhu/VERIFY.md, run 2026-11-20 10:34): 360 hashes ok; replays arm64/x86_64/terrain-arm64/terrain-x86_64 PASS (fight 6 cases/55128 lines, loot 300, natural 5+12, summon 6+33); 28 mutants (26 DETECTED, 2 SURVIVED); reran 5 (2 survivors still SURVIVED, 3 detected stay DETECTED); scan 0 hard hits.
2. Survivors: rotation-wrap-float32 equivalent (no float32 lies in (6.2829999923706055, 6.283], so the double test used by the original agrees with the float32 test for every angle; the Lean source and IL both compare against the double 6.283). netspam-no-limit equivalent within the declared scope (single player never raises netSpam).
3. CIL spot check: NPC.AI_004 rotation easing (ai4.txt IL_06d9..0759: `rot<num7` -> `(double)(num7-rot) > 3.1415` -> -/+ num8, `bge.un`/`ble.un` NaN edges) vs Lean lines 487-496: match; num8 table (0.02/0.05/0.08/0.15) and the 6.283 wrap match.
4. Scan: Float64 only for atan2/sqrt (original uses double Math.* then casts to float; Lean does the same via toFloat) and double-literal comparisons; the one constant provider is `SlotView.replaceable := fun _ => false`.
Notes:
- COVERAGE HOLE (minor): `SlotView.replaceable` (CanBeReplacedByOtherNPCs) is `false` in the replay's Pool.view, so the replaceable-slot branch of the NewNPC slot search is never exercised natively; no mutant covers it. The module takes it as caller input, so semantics are right only if the wiring supplies the true flags.
- Audio, boss bar and music are typed requests, not natively compared; Expert/Master/remix not transcribed (error branches).
