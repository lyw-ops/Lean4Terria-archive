# leafkit verify: .lake/original-accessory-movement — **ACCEPT-WITH-NOTES**

format leafkit/1, 2026-11-20T22:47:41, 126 s

1. Hashes: 359 checked (dependency/ok 8, evidence/archived 40, evidence/ok 305, formal/ok 1, toolchain/ok 5); 46 unbound values; manifests RELEASE.json, source-sha256.json, .lake/original-accessory-movement/builds/b1/receipt.json.
   - gc: 1516 file(s) packed in 1 chunk(s) (.lake/original-accessory-movement/gc/GC-20261120-224026.json); 40 bound hash(es) matched through that manifest
2. Replay: traj-20261127-arm64 PASS (TOTAL failures 0, 1 claimed lines); traj-20261127-x86_64 PASS (TOTAL failures 0, 1 claimed lines); traj-20261126-arm64 PASS (TOTAL failures 0, 1 claimed lines); traj-20261126-x86_64 PASS (TOTAL failures 0, 1 claimed lines); traj-20261124-arm64 PASS (TOTAL failures 0, 1 claimed lines); traj-20261124-x86_64 PASS (TOTAL failures 0, 1 claimed lines); traj-20261123-arm64 PASS (TOTAL failures 0, 1 claimed lines); traj-20261123-x86_64 PASS (TOTAL failures 0, 1 claimed lines); traj-20261121-arm64 PASS (TOTAL failures 0, 1 claimed lines); traj-20261121-x86_64 PASS (TOTAL failures 0, 1 claimed lines)
3. Controls: 42 mutants {'DETECTED': 39, 'SURVIVED': 2, 'HOLE': 1}; re-ran 6: refresh-autojump-dropped SURVIVED->SURVIVED (from gc archive), wallslide-epsilon SURVIVED->SURVIVED (from gc archive), ceiling-stop-0.02 HOLE->SURVIVED (from gc archive), jumpBoost-speed-6.5 DETECTED->DETECTED (from gc archive), dash-decay-0.99 DETECTED->DETECTED (from gc archive), refresh-assigns DETECTED->DETECTED (from gc archive)
   - equivalent `refresh-autojump-dropped`: ResetEffects clears justJumped and the start-jump block of JumpMovement sets it only under sliding || vy == 0, which already refreshes the double jumps, so (aut
   - equivalent `wallslide-epsilon`: -g + 1E-05f and -g + nextafter(1E-05f) are bit-identical for every float32 g in [0.0625, 1) (exhaustive, checks/wallslide_epsilon.py) — CHECK rc 0: checked 33554432 float32 g in [0.0625,1): 0 differences
   - tier `float`: met (42 controls, categories {'arith': 5, 'boundary': 3, 'branch': 5, 'callee': 1, 'compare': 1, 'constant': 18, 'flag': 10, 'float': 9, 'order': 2, 'state': 9}, arches ['arm64', 'x86_64'])
4. Scan: 0 hard hits; notes comment-marker 1, catch-all-constant 1; allowlisted 2

## Declared coverage holes (survive; not equivalent)
- `ceiling-stop-0.02`: UNREACHABLE in scope (Root decision 2026-11-20: accepted, not extended to slopes). Update IL_8d5d reads Collision.up and then stores velocity.Y = 0.01 (IL_8d6a). Between Player.SlopingCollision (IL_8c

## Defects
- negatives claim SURVIVED=3 but results have 2

## Notes
- scan comment-marker: 1 (e.g. Lean4Terria/OriginalAccessoryMovement.lean:26: `runSoundDelay`) are not modelled; they draw `Main.rand` and do not feed )
- scan catch-all-constant: 1 (e.g. Lean4Terria/OriginalAccessoryMovement.lean:82: | _ => none)
