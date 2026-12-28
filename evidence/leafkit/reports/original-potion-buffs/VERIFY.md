# leafkit verify: .lake/original-potion-buffs — **INCOMPLETE**

format legacy, 2026-11-20T02:15:11, 0 s

1. Hashes: 44 checked (dependency/ok 23, evidence/missing 13, evidence/ok 7, formal/ok 1); 205 unbound hash values.
   - missing [evidence] .lake/original-potion-buffs/libInit.a (.lake/original-potion-buffs/build-r8/receipt.json.toolchainLibSha256.libInit.a)
   - missing [evidence] .lake/original-potion-buffs/libLake.a (.lake/original-potion-buffs/build-r8/receipt.json.toolchainLibSha256.libLake.a)
   - missing [evidence] .lake/original-potion-buffs/libLean.a (.lake/original-potion-buffs/build-r8/receipt.json.toolchainLibSha256.libLean.a)
   - missing [evidence] .lake/original-potion-buffs/libLeanChecker.a (.lake/original-potion-buffs/build-r8/receipt.json.toolchainLibSha256.libLeanChecker.a)
   - missing [evidence] .lake/original-potion-buffs/libLeanExport.a (.lake/original-potion-buffs/build-r8/receipt.json.toolchainLibSha256.libLeanExport.a)
   - missing [evidence] .lake/original-potion-buffs/libLeanIR.a (.lake/original-potion-buffs/build-r8/receipt.json.toolchainLibSha256.libLeanIR.a)
   - missing [evidence] .lake/original-potion-buffs/libLeanc.a (.lake/original-potion-buffs/build-r8/receipt.json.toolchainLibSha256.libLeanc.a)
   - missing [evidence] .lake/original-potion-buffs/libStd.a (.lake/original-potion-buffs/build-r8/receipt.json.toolchainLibSha256.libStd.a)
2. Replay: not run
3. Controls: not re-run
4. Scan: 0 hard hits; notes comment-marker 2, constant-provider 1, catch-all-constant 1

## Notes
- 13 legacy hash key(s) could not be mapped to a file (heuristic binding; add 'bind' to the adapter): .lake/original-potion-buffs/build-r8/receipt.json.toolchainLibSha256.libInit.a, .lake/original-potion-buffs/build-r8/receipt.json.toolchainLibSha256.libLake.a, .lake/original-potion-buffs/build-r8/receipt.json.toolchainLibSha256.libLean.a, .lake/original-potion-buffs/build-r8/receipt.json.toolchainLibSha256.libLeanChecker.a
- no leafkit adapter; replay/controls not re-run: .lake/leafkit/legacy/original-potion-buffs.json
- scan comment-marker: 2 (e.g. Lean4Terria/OriginalPotionBuffs.lean:36: Not modelled (explicit `OutOfScope` or documented caller duties): multiplayer, )
- scan constant-provider: 1 (e.g. Lean4Terria/OriginalPotionBuffs.lean:104: buffImmune : Nat → Bool := fun _ => false)
- scan catch-all-constant: 1 (e.g. Lean4Terria/OriginalPotionBuffs.lean:306: | _ => none)
