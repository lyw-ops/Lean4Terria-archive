# leafkit verify: .lake/original-accessory-movement — **REJECT**

format legacy+adapter, 2026-11-20T15:53:02, 31 s

1. Hashes: 29 checked (dependency/ok 8, evidence/MISMATCH 1, evidence/ok 5, formal/MISMATCH 1, toolchain/ok 14); 66 unbound values; manifests RELEASE.json, source-sha256.json, .lake/original-accessory-movement/build-r10/receipt.json.
   - MISMATCH [formal] Lean4Terria/OriginalAccessoryMovement.lean (RELEASE.json.moduleSha256)
   - MISMATCH [evidence] .lake/original-accessory-movement/ReplayTraj.lean (.lake/original-accessory-movement/build-r10/receipt.json.units[9].sourceSha256)
2. Replay: traj-arm64-bi0woftv PASS (TOTAL failures 0, 5 claimed lines); traj-arm64-9q1wdh1n PASS (TOTAL failures 0, 5 claimed lines); traj-arm64-a84mwq6_ PASS (TOTAL failures 0, 5 claimed lines)
3. Controls: 42 mutants {'DETECTED': 37, 'SURVIVED': 3, 'HOLE': 2}; re-ran 8: refresh-autojump-dropped SURVIVED->UNREBUILDABLE, wallslide-epsilon SURVIVED->UNREBUILDABLE, gfx-offset-clamp-30 HOLE->UNREBUILDABLE, ceiling-stop-0.02 HOLE->UNREBUILDABLE, conveyor-gfx-threshold-3 SURVIVED->SURVIVED (rebuilt), jumpBoost-speed-6.5 DETECTED->UNREBUILDABLE, eoc-dash-speed-14 DETECTED->UNREBUILDABLE, refresh-assigns DETECTED->SURVIVED (rebuilt)
   - equivalent `refresh-autojump-dropped`: declared in RELEASE.json
   - equivalent `wallslide-epsilon`: -g + 1E-05f and -g + nextafter(1E-05f) are bit-identical for every float32 g in [0.0625, 1) (exhaustive) — CHECK rc 0: checked 33554432 float32 g in [0.0625,1): 0 differences
4. Scan: 0 hard hits; notes comment-marker 1, catch-all-constant 1, Float64 1; allowlisted 1

## Declared coverage holes (survive; not equivalent)
- `gfx-offset-clamp-30`: declared in RELEASE.json
- `ceiling-stop-0.02`: declared in RELEASE.json

## Reject
- formal source Lean4Terria/OriginalAccessoryMovement.lean not bound to a matching hash in the manifests
- formal source changed: Lean4Terria/OriginalAccessoryMovement.lean
- undeclared surviving mutant conveyor-gfx-threshold-3
- mutant refresh-assigns recorded DETECTED but now SURVIVED

## Defects
- evidence hash mismatch: .lake/original-accessory-movement/ReplayTraj.lean (.lake/original-accessory-movement/build-r10/receipt.json.units[9].sourceSha256)
- negatives claim total=38 but results have 42
- negatives claim DETECTED=33 but results have 37
- mutant refresh-autojump-dropped not re-run: mutant source 114c90a91fa9 != recorded ee1090dabb08 (formal source moved since the run?)
- mutant wallslide-epsilon not re-run: mutant source 2e3ece47b25a != recorded ccea8ead54c8 (formal source moved since the run?)
- mutant gfx-offset-clamp-30 not re-run: mutant source e1e2121cc366 != recorded 3634d7daaf3c (formal source moved since the run?)
- mutant ceiling-stop-0.02 not re-run: mutant source 4cc12bd21d59 != recorded 3005c60c4715 (formal source moved since the run?)

## Notes
- replay traj-arm64-bi0woftv reports refusals/skips: outOfScope Lean4Terria.OriginalAccessoryMovement.OutOfScope.state "head and feet straddle a float binade": 50
- replay traj-arm64-9q1wdh1n reports refusals/skips: outOfScope Lean4Terria.OriginalAccessoryMovement.OutOfScope.state "head and feet straddle a float binade": 44
- replay traj-arm64-a84mwq6_ reports refusals/skips: outOfScope Lean4Terria.OriginalAccessoryMovement.OutOfScope.state "head and feet straddle a float binade": 24
- mutant jumpBoost-speed-6.5 not re-run: mutant source 0683eeaa40de != recorded a0b0a1a7e7ad (formal source moved since the run?)
- mutant eoc-dash-speed-14 not re-run: mutant source 0373283e2997 != recorded df5f74333194 (formal source moved since the run?)
- scan comment-marker: 1 (e.g. Lean4Terria/OriginalAccessoryMovement.lean:26: `runSoundDelay`) are not modelled; they draw `Main.rand` and do not feed )
- scan catch-all-constant: 1 (e.g. Lean4Terria/OriginalAccessoryMovement.lean:82: | _ => none)
- scan Float64: 1 (e.g. Lean4Terria/OriginalAccessoryMovement.lean:218: let height (factor : Float) : Int := (Float.ofInt p.jumpHeight * factor))
