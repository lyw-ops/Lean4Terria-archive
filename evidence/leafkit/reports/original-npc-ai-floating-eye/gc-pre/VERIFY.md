# leafkit verify: .lake/original-npc-ai-floating-eye — **ACCEPT-WITH-NOTES**

format leafkit/1, 2026-11-20T23:44:37, 10 s

1. Hashes: 239 checked (dependency/ok 1, evidence/ok 232, formal/ok 1, toolchain/ok 5); 42 unbound values; manifests RELEASE.json, source-sha256.json, .lake/original-npc-ai-floating-eye/builds/b1/receipt.json.
2. Replay: main-arm64 PASS (PASS records 770 trajectories 70 frames 30100, 1 claimed lines); main-x86_64 PASS (PASS records 770 trajectories 70 frames 30100, 1 claimed lines); s2-arm64 PASS (PASS records 1750 trajectories 0 frames 1750, 1 claimed lines); s2-x86_64 PASS (PASS records 1750 trajectories 0 frames 1750, 1 claimed lines); s3-arm64 PASS (PASS records 1750 trajectories 0 frames 1750, 1 claimed lines); s3-x86_64 PASS (PASS records 1750 trajectories 0 frames 1750, 1 claimed lines); extra-arm64 PASS (PASS records 28 trajectories 28 frames 18480, 1 claimed lines); extra-x86_64 PASS (PASS records 28 trajectories 28 frames 18480, 1 claimed lines)
3. Controls: 25 mutants {'DETECTED': 25}; re-ran 1: nan-gt-unordered DETECTED->DETECTED
   - tier `float`: met (25 controls, categories {'arith': 4, 'boundary': 4, 'branch': 3, 'callee': 3, 'compare': 3, 'constant': 10, 'flag': 2, 'float': 7, 'order': 1, 'state': 2}, arches ['arm64', 'x86_64'])
4. Scan: 0 hard hits; notes comment-marker 2, Float64 1; allowlisted 1

## Notes
- scan comment-marker: 2 (e.g. Lean4Terria/OriginalNpcAiFloatingEye.lean:9: touching anything, so a caller can tell "not ported" from "ported and uncha)
- scan Float64: 1 (e.g. Lean4Terria/OriginalNpcAiFloatingEye.lean:113: if !(Float.le s.posY.toFloat (ws * 16.0)) then return false)
