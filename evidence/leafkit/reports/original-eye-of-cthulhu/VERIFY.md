# leafkit verify: .lake.nosync/original-eye-of-cthulhu — **ACCEPT-WITH-NOTES**

format leafkit/1, 2026-11-20T10:34:29, 11 s

1. Hashes: 360 checked (dependency/ok 28, evidence/ok 331, formal/ok 1); 53 unbound hash values.
2. Replay: arm64 PASS (PASS fight 6 cases/55128 lines, loot 300 cases/4992 lines, natural 5 cases/20 lines, summon 6 cases/21 lines); x86_64 PASS (PASS fight 6 cases/55128 lines, loot 300 cases/4992 lines, natural 5 cases/20 lines, summon 6 cases/21 lines); terrain-arm64 PASS (PASS natural 12 cases/46 lines, summon 33 cases/126 lines); terrain-x86_64 PASS (PASS natural 12 cases/46 lines, summon 33 cases/126 lines)
3. Controls: 28 mutants {'DETECTED': 26, 'SURVIVED': 2}; re-ran 5: rotation-wrap-float32 SURVIVED->SURVIVED, netspam-no-limit SURVIVED->SURVIVED, servant-timer-100 DETECTED->DETECTED, potions-5-15 DETECTED->DETECTED, luck-ignored DETECTED->DETECTED
4. Scan: 0 hard hits; notes Float64 7, constant-provider 1

## Notes
- scan Float64: 7 (e.g. Lean4Terria/OriginalEyeOfCthulhu.lean:87: private def atan2f (y x : Float32) : Float32 := (Float.atan2 y.toFloat x.toFlo)
- scan constant-provider: 1 (e.g. Lean4Terria/OriginalEyeOfCthulhu.lean:160: replaceable : Nat → Bool := fun _ => false)
