# leafkit verify: .lake/original-proj-ai-style14 — **ACCEPT-WITH-NOTES**

format leafkit/1, 2026-11-21T02:19:07, 2 s

1. Hashes: 228 checked (dependency/ok 1, evidence/ok 221, formal/ok 1, toolchain/ok 5); 43 unbound values; manifests RELEASE.json, source-sha256.json, .lake/original-proj-ai-style14/builds/b2/receipt.json.
2. Replay: main-arm64 PASS (PASS records 745 trajectories 28 refusals 17 frames 19180, 1 claimed lines); main-x86_64 PASS (PASS records 745 trajectories 28 refusals 17 frames 19180, 1 claimed lines); s2-arm64 PASS (PASS records 700 trajectories 0 refusals 0 frames 700, 1 claimed lines); s2-x86_64 PASS (PASS records 700 trajectories 0 refusals 0 frames 700, 1 claimed lines); s3-arm64 PASS (PASS records 700 trajectories 0 refusals 0 frames 700, 1 claimed lines); s3-x86_64 PASS (PASS records 700 trajectories 0 refusals 0 frames 700, 1 claimed lines); s4-arm64 PASS (PASS records 700 trajectories 0 refusals 0 frames 700, 1 claimed lines); s4-x86_64 PASS (PASS records 700 trajectories 0 refusals 0 frames 700, 1 claimed lines)
3. Controls: 24 mutants {'DETECTED': 24}; re-ran 1: ai0-ge-5 DETECTED->DETECTED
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
