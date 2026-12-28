# leafkit verify: .lake/leafkit/example — **ACCEPT**

format leafkit/1, 2026-11-20T12:22:33, 1 s

1. Hashes: 87 checked (evidence/archived 8, evidence/ok 73, formal/ok 1, toolchain/ok 5); 15 unbound values; manifests RELEASE.json, source-sha256.json, .lake/leafkit/example/builds/b2/receipt.json.
   - gc: 31 file(s) packed in GC-20261120-122217.tar.gz (.lake/leafkit/example/gc/GC-20261120-122217.json); 8 bound hash(es) matched through that manifest
2. Replay: arm64 PASS (PASS clampInt 1500, clampSingle 1500, lerp 3000 (total 6000, NaN results 394), 1 claimed lines); x86_64 PASS (PASS clampInt 1500, clampSingle 1500, lerp 3000 (total 6000, NaN results 394), 1 claimed lines)
3. Controls: 9 mutants {'DETECTED': 8, 'SURVIVED': 1}; re-ran 4: lerp-in-double SURVIVED->SURVIVED (from gc archive), clamp-min-first DETECTED->DETECTED (from gc archive), lerp-le-branch DETECTED->DETECTED (from gc archive), lerp-reciprocal DETECTED->DETECTED (from gc archive)
   - equivalent `lerp-in-double`: the float32 differences divided in double and rounded once to float32 equal the float32 quotient: double rounding is innocuous for / since 53 >= 2*24+2
4. Scan: 0 hard hits; notes none
