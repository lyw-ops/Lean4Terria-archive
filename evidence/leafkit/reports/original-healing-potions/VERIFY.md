# leafkit verify: .lake/original-healing-potions — **ACCEPT-WITH-NOTES**

format legacy+adapter, 2026-11-20T11:03:42, 3 s

1. Hashes: 32 checked (dependency/ok 18, evidence/ok 13, formal/ok 1); 63 unbound values; manifests RELEASE.json, .lake/original-healing-potions/build-receipt.json.
2. Replay: native PASS (PASS 467 scenarios: 2308 full state comparisons, 1879 ordered effect requests, 484 checked tick snapshots, 2 claimed lines)
3. Controls: 26 mutants {'DETECTED': 25, 'SURVIVED': 1}; re-ran 4: Mutant19 SURVIVED->SURVIVED, Mutant00 DETECTED->DETECTED, Mutant12 DETECTED->DETECTED, Mutant25 DETECTED->DETECTED
   - equivalent `Mutant19`: addbuff-search-from-zero: every slot below `first` is non-empty, so searching for type 0 from 0 or from first finds the same slot (RELEASE controls.survivedEqui
4. Scan: 0 hard hits; notes comment-marker 4

## Notes
- scan comment-marker: 4 (e.g. Lean4Terria/OriginalHealingPotions.lean:33: Not modelled (outside this leaf, recorded in INTERFACE.md): mounts that dism)
- leaf safeio.py refuses aliased paths and `.lake` is now a symlink/missing: rerun its scripts via ~/Documents/ChatGPT/Lean4Terria/.lake.nosync/original-healing-potions
