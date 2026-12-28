# leafkit verify: .lake/original-gnome — **ACCEPT-WITH-NOTES**

format leafkit/1, 2026-11-20T23:54:21, 14 s

1. Hashes: 529 checked (dependency/ok 44, evidence/archived 188, evidence/ok 290, formal/ok 2, toolchain/ok 5); 73 unbound values; manifests RELEASE.json, source-sha256.json, .lake/original-gnome/builds/b3/receipt.json.
   - gc: 67 file(s) packed in 1 chunk(s) (.lake/original-gnome/gc/GC-20261120-222204.json); 188 bound hash(es) matched through that manifest
   - gc: 314 file(s) packed in 1 chunk(s) (.lake/original-gnome/gc/GC-20261120-235352.json); 188 bound hash(es) matched through that manifest
2. Replay: spawn-arm64 PASS (PASS records 5000, birth defaults compared 81, checks 18773, day 3842, entry IL_74f1 not reached (earlier bran, 1 claimed lines); spawn-x86_64 PASS (PASS records 5000, birth defaults compared 81, checks 18773, day 3842, entry IL_74f1 not reached (earlier bran, 1 claimed lines); ai-arm64 PASS (PASS records 45, ai branches hit 32 of 32 coverable 1, ai frames 11070, ai scenarios 44, meta 1, statues 15, 1 claimed lines); ai-x86_64 PASS (PASS records 45, ai branches hit 32 of 32 coverable 1, ai frames 11070, ai scenarios 44, meta 1, statues 15, 1 claimed lines)
3. Controls: 39 mutants {'DETECTED': 39}; re-ran 3: living-tree-day-wall-rule-dropped DETECTED->DETECTED (from gc archive), ai-accel-step DETECTED->DETECTED (from gc archive), ai-order-stuck-first DETECTED->DETECTED (from gc archive)
   - tier `float`: met (39 controls, categories {'arith': 4, 'boundary': 6, 'branch': 4, 'callee': 3, 'compare': 6, 'constant': 14, 'flag': 3, 'float': 7, 'order': 3, 'state': 2}, arches ['arm64', 'x86_64'])
4. Scan: 0 hard hits; notes Float64 1, comment-marker 1; allowlisted 2

## Notes
- scan Float64: 1 (e.g. Lean4Terria/OriginalGnome.lean:65: if Float.ofInt c.y < low || Float.ofInt c.y > high then return false)
- scan comment-marker: 1 (e.g. Lean4Terria/OriginalGnome/Ai.lean:11: of `OriginalZombieVariants` (armed zombies), whose private helpers are restated he)
