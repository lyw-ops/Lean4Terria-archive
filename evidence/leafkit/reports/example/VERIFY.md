# leafkit verify: .lake/leafkit/example — **ACCEPT**

format leafkit/1, 2026-11-20T16:11:51, 1 s

1. Hashes: 117 checked (evidence/archived 8, evidence/ok 103, formal/ok 1, toolchain/ok 5); 15 unbound values; manifests RELEASE.json, source-sha256.json, .lake/leafkit/example/builds/b2/receipt.json.
   - gc: 31 file(s) packed in GC-20261120-122217.tar.gz (.lake/leafkit/example/gc/GC-20261120-122217.json); 8 bound hash(es) matched through that manifest
2. Replay: arm64 PASS (PASS clampInt 1500, clampSingle 1500, lerp 3000 (total 6000, NaN results 394), 1 claimed lines); x86_64 PASS (PASS clampInt 1500, clampSingle 1500, lerp 3000 (total 6000, NaN results 394), 1 claimed lines)
3. Controls: 15 mutants {'DETECTED': 14, 'SURVIVED': 1}; re-ran 4: lerp-in-double SURVIVED->SURVIVED, clamp-min-first DETECTED->DETECTED, lerp-reciprocal DETECTED->DETECTED, lerp-split-division DETECTED->DETECTED
   - equivalent `lerp-in-double`: the float32 differences divided in double and rounded once to float32 equal the float32 quotient: double rounding is innocuous for / since 53 >= 2*24+2
   - tier `float`: met (15 controls, categories {'arith': 2, 'boundary': 2, 'branch': 1, 'compare': 1, 'constant': 2, 'flag': 1, 'float': 7, 'order': 2}, arches ['arm64', 'x86_64'])
4. Scan: 0 hard hits; notes none
