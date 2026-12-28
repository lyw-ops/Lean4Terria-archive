# leafkit verify: .lake/original-proj-ai-style14 — **ACCEPT-WITH-NOTES**

format leafkit/1, 2026-11-21T02:19:37, 3 s

1. Hashes: 228 checked (dependency/ok 1, evidence/archived 16, evidence/ok 205, formal/ok 1, toolchain/ok 5); 43 unbound values; manifests RELEASE.json, source-sha256.json, .lake/original-proj-ai-style14/builds/b2/receipt.json.
   - gc: 44 file(s) packed in 1 chunk(s) (.lake/original-proj-ai-style14/gc/GC-20261121-021909.json); 16 bound hash(es) matched through that manifest
2. Replay: main-arm64 PASS (PASS records 745 trajectories 28 refusals 17 frames 19180, 1 claimed lines); main-x86_64 PASS (PASS records 745 trajectories 28 refusals 17 frames 19180, 1 claimed lines); s2-arm64 PASS (PASS records 700 trajectories 0 refusals 0 frames 700, 1 claimed lines); s2-x86_64 PASS (PASS records 700 trajectories 0 refusals 0 frames 700, 1 claimed lines); s3-arm64 PASS (PASS records 700 trajectories 0 refusals 0 frames 700, 1 claimed lines); s3-x86_64 PASS (PASS records 700 trajectories 0 refusals 0 frames 700, 1 claimed lines); s4-arm64 PASS (PASS records 700 trajectories 0 refusals 0 frames 700, 1 claimed lines); s4-x86_64 PASS (PASS records 700 trajectories 0 refusals 0 frames 700, 1 claimed lines)
3. Controls: 24 mutants {'DETECTED': 24}; re-ran 3: ai0-ge-5 DETECTED->DETECTED (from gc archive), gravity-ulp DETECTED->DETECTED (from gc archive), cap-moved-before-gravity DETECTED->DETECTED (from gc archive)
   - tier `float`: met (24 controls, categories {'arith': 3, 'boundary': 1, 'branch': 4, 'callee': 1, 'compare': 3, 'constant': 7, 'flag': 1, 'float': 9, 'order': 4, 'state': 1}, arches ['arm64', 'x86_64'])
4. Scan: 0 hard hits; notes comment-marker 2, Float64 3

## Notes
- replay main-arm64 reports refusals/skips: PASS records 745 trajectories 28 refusals 17 frames 19180
- replay main-x86_64 reports refusals/skips: PASS records 745 trajectories 28 refusals 17 frames 19180
- replay s2-arm64 reports refusals/skips: PASS records 700 trajectories 0 refusals 0 frames 700
- replay s2-x86_64 reports refusals/skips: PASS records 700 trajectories 0 refusals 0 frames 700
- replay s3-arm64 reports refusals/skips: PASS records 700 trajectories 0 refusals 0 frames 700
- replay s3-x86_64 reports refusals/skips: PASS records 700 trajectories 0 refusals 0 frames 700
- replay s4-arm64 reports refusals/skips: PASS records 700 trajectories 0 refusals 0 frames 700
- replay s4-x86_64 reports refusals/skips: PASS records 700 trajectories 0 refusals 0 frames 700
- scan comment-marker: 2 (e.g. Lean4Terria/OriginalProjAiStyle14.lean:18: the same original method and are not ported here), so a caller can tell "not )
- scan Float64: 3 (e.g. Lean4Terria/OriginalProjAiStyle14.lean:50: def kStopLo : Float := Float.ofBits 0xBF847AE147AE147B)
