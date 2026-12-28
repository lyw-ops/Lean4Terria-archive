# leafkit verify: .lake/original-rain-npcs — **ACCEPT-WITH-NOTES**

format leafkit/1, 2026-11-21T00:34:42, 13 s

1. Hashes: 399 checked (dependency/ok 46, evidence/ok 347, formal/ok 1, toolchain/ok 5); 60 unbound values; manifests RELEASE.json, source-sha256.json, .lake/original-rain-npcs/builds/b1/receipt.json.
2. Replay: arm64 PASS (PASS all: {"runs": 14, "frames": 2705, "updateSamples": 1124, "fieldChecks": 121840, "runStrikes": 13, "strike, 1 claimed lines); x86_64 PASS (PASS all: {"runs": 14, "frames": 2705, "updateSamples": 1124, "fieldChecks": 121840, "runStrikes": 13, "strike, 1 claimed lines)
3. Controls: 26 mutants {'DETECTED': 26}; re-ran 3: net-scale-small-0.95 DETECTED->DETECTED (rebuilt), umbrella-frame-height-48 DETECTED->DETECTED (rebuilt), contact-damage-plus-one DETECTED->DETECTED (rebuilt)
   - tier `float`: met (26 controls, categories {'arith': 2, 'boundary': 4, 'branch': 5, 'callee': 3, 'constant': 15, 'flag': 2, 'float': 10, 'order': 1, 'state': 2}, arches ['arm64', 'x86_64'])
4. Scan: 0 hard hits; notes catch-all-constant 2; allowlisted 4

## Notes
- scan catch-all-constant: 2 (e.g. Lean4Terria/OriginalRainNpcs.lean:64: | _ => none)
