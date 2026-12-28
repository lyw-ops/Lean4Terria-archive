# leafkit verify: .lake/original-wiring-switches — **ACCEPT-WITH-NOTES**

format legacy+adapter, 2026-11-20T10:58:57, 35 s

1. Hashes: 56 checked (dependency/ok 29, evidence/ok 25, formal/ok 2); 2 unbound values; manifests RELEASE.json, evidence-sha256.json, source-sha256.json, SHA256SUMS-release-v2.txt, .lake/original-wiring-switches/build/build-receipt.json.
2. Replay: main PASS (total 17/17 presses; 1965 native events compared, 8 claimed lines)
3. Controls: 15 mutants {'DETECTED': 15}; re-ran 3: neighbour-order-up-first DETECTED->DETECTED (rebuilt), deactive-ignores-tile-above DETECTED->DETECTED (rebuilt), tileframe-bound-4 DETECTED->DETECTED (rebuilt)
4. Scan: 0 hard hits; notes comment-marker 2, default-value 1; allowlisted 2

## Detected only by timeout (weak evidence)
- `no-dedup-counts`

## Notes
- scan comment-marker: 2 (e.g. Lean4Terria/OriginalWiringSwitches.lean:31: `Outcome.unsupported` before any state change of that hit.)
- scan default-value: 1 (e.g. Lean4Terria/OriginalWiringSwitches.lean:78: if x < 0 || y < 0 then default else (terrain.tile? x.toNat y.toNat).getD def)
- leaf safeio.py refuses aliased paths and `.lake` is now a symlink/missing: rerun its scripts via ~/Documents/ChatGPT/Lean4Terria/.lake.nosync/original-wiring-switches
