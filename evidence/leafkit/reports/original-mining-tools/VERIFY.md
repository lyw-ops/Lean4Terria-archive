# leafkit verify: .lake/original-mining-tools — **ACCEPT-WITH-NOTES**

format legacy+adapter, 2026-11-20T11:00:22, 87 s

1. Hashes: 62 checked (dependency/ok 29, evidence/ok 31, formal/ok 2); 2 unbound values; manifests RELEASE.json, evidence-sha256.json, source-sha256.json, SHA256SUMS-release-v2.txt, .lake/original-mining-tools/build/build-receipt.json.
2. Replay: main PASS (total 4544/4544 frames; frames whose entry RNG differs from the previous Lean exit (draws outside the module, , 25 claimed lines); goodworld PASS (total 680/680 frames; frames whose entry RNG differs from the previous Lean exit (draws outside the module, in, 5 claimed lines)
3. Controls: 15 mutants {'DETECTED': 13, 'SURVIVED': 1, 'HOLE': 1}; re-ran 5: single-hitobject SURVIVED->SURVIVED (rebuilt), sort-no-buffer-clear HOLE->SURVIVED (rebuilt), no-adddamage-draw DETECTED->DETECTED (rebuilt), reach-no-minus-one DETECTED->DETECTED (rebuilt), no-cursor-icon DETECTED->DETECTED (rebuilt)
   - equivalent `single-hitobject`: ActuallyUseMiningTool's HitObject(x,y,1) and PickTile_DetermineDamage's HitObject(x,y,1) are the same call with no change in between; HitObject is idempotent (f
4. Scan: 0 hard hits; notes comment-marker 1, default-value 1, Float64 2; allowlisted 1

## Declared coverage holes (survive; not equivalent)
- `sort-no-buffer-clear`: {'label': 'untestable', 'reason': "Not equivalent: SortSlots' buffer branch clears the new buffer slot order[500] only when all 501 HitTile slots hold entries. No capture reaches 501 live slots (at mo

## Notes
- scan comment-marker: 1 (e.g. Lean4Terria/OriginalMiningTools.lean:28: multiplayer client, dungeon/special tiles, axes and hammers) is reported in `Ou)
- scan default-value: 1 (e.g. Lean4Terria/OriginalMiningTools.lean:128: if x < 0 || y < 0 then default else (terrain.tile? x.toNat y.toNat).getD defau)
- scan Float64: 2 (e.g. Lean4Terria/OriginalMiningTools.lean:232: let yF := Float.ofInt y)
- leaf safeio.py refuses aliased paths and `.lake` is now a symlink/missing: rerun its scripts via ~/Documents/ChatGPT/Lean4Terria/.lake.nosync/original-mining-tools
