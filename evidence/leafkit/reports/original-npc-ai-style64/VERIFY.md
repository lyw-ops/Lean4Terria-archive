# leafkit verify: .lake/original-npc-ai-style64 — **ACCEPT-WITH-NOTES**

format leafkit/1, 2026-11-21T03:18:52, 63 s

1. Hashes: 524 checked (dependency/ok 1, evidence/archived 16, evidence/ok 501, formal/ok 1, toolchain/ok 5); 43 unbound values; manifests RELEASE.json, source-sha256.json, .lake/original-npc-ai-style64/builds/b4/receipt.json.
   - gc: 86 file(s) packed in 1 chunk(s) (.lake/original-npc-ai-style64/gc/GC-20261121-031722.json); 16 bound hash(es) matched through that manifest
2. Replay: main-arm64 PASS (PASS records 68 trajectories 68 frames 43440, 1 claimed lines); main-x86_64 PASS (PASS records 68 trajectories 68 frames 43440, 1 claimed lines); s1-arm64 PASS (PASS records 520 trajectories 0 frames 520, 1 claimed lines); s1-x86_64 PASS (PASS records 520 trajectories 0 frames 520, 1 claimed lines); s2-arm64 PASS (PASS records 520 trajectories 0 frames 520, 1 claimed lines); s2-x86_64 PASS (PASS records 520 trajectories 0 frames 520, 1 claimed lines); x-arm64 PASS (PASS records 784 trajectories 0 frames 784, 1 claimed lines); x-x86_64 PASS (PASS records 784 trajectories 0 frames 784, 1 claimed lines)
3. Controls: 66 mutants {'DETECTED': 64, 'SURVIVED': 2}; re-ran 5: float-sqrt-single SURVIVED->SURVIVED (from gc archive), arith-shr-vs-div SURVIVED->SURVIVED (from gc archive), nan-gt-unordered DETECTED->DETECTED (from gc archive), branch-day-arm DETECTED->DETECTED (from gc archive), arith-direction DETECTED->DETECTED (from gc archive)
   - equivalent `float-sqrt-single`: (float)Math.Sqrt((double)x) equals the correctly rounded float square root for every binary32 x (53 >= 2*24+2), so Float32.sqrt gives identical bits; checks/sqr — CHECK rc 0: float sqrt equivalence: 0 differing of 2^32
   - equivalent `arith-shr-vs-div`: the Faeling only compares its centre tile with 40 and maxTiles-40 (>= 40 in any world); (int)v >> 4 and (int)v / 16 differ only for negative v, where both are b — CHECK rc 0: shr/div threshold equivalence: 0 differing
   - tier `float`: met (66 controls, categories {'arith': 9, 'boundary': 13, 'branch': 13, 'callee': 3, 'compare': 17, 'constant': 15, 'flag': 2, 'float': 15, 'order': 4, 'state': 6}, arches ['arm64', 'x86_64'])
4. Scan: 0 hard hits; notes Float64 1; allowlisted 2

## Notes
- scan Float64: 1 (e.g. Lean4Terria/OriginalNpcAiStyle64.lean:350: if !day || Float.lt (ws + 10.0) (s.posY / k16).toFloat then)
