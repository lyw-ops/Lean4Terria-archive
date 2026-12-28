# leafkit verify: .lake/original-world-gen-terrain — **ACCEPT-WITH-NOTES**

format leafkit/1, 2026-11-21T00:36:06, 146 s

1. Hashes: 261 checked (dependency/ok 1, evidence/archived 12, evidence/ok 242, formal/ok 1, toolchain/ok 5); 21 unbound values; manifests RELEASE.json, source-sha256.json, .lake/original-world-gen-terrain/builds/b1/receipt.json.
   - gc: 469 file(s) packed in 1 chunk(s) (.lake/original-world-gen-terrain/gc/GC-20261121-001425.json); 12 bound hash(es) matched through that manifest
2. Replay: arm64-main PASS (PASS records 1, checks 58087, 1 claimed lines); x86_64-main PASS (PASS records 1, checks 58087, 1 claimed lines); arm64-tenth PASS (PASS records 1, checks 201, 1 claimed lines); x86_64-tenth PASS (PASS records 1, checks 201, 1 claimed lines)
3. Controls: 40 mutants {'DETECTED': 40}; re-ran 3: tr-drunk-strength-scale DETECTED->DETECTED (from gc archive), tr-addTile-keeps-liquid DETECTED->DETECTED (from gc archive), te-gap-21 DETECTED->DETECTED (from gc archive)
   - tier `float`: met (40 controls, categories {'arith': 3, 'boundary': 10, 'branch': 15, 'callee': 5, 'compare': 3, 'constant': 12, 'flag': 4, 'float': 9, 'order': 1, 'state': 7}, arches ['arm64', 'x86_64'])
4. Scan: 0 hard hits; notes comment-marker 3, catch-all-constant 1; allowlisted 88

## Notes
- scan comment-marker: 3 (e.g. Lean4Terria/OriginalWorldGenTerrain.lean:9: ignoreTileType)` 100668338 — every branch: the drunk / remix / getGood stren)
- scan catch-all-constant: 1 (e.g. Lean4Terria/OriginalWorldGenTerrain.lean:652: | _, _ => none)
