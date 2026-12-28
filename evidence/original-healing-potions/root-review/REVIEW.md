# Root review: OriginalHealingPotions
Verdict: ACCEPT-WITH-NOTES
- Hashes: repo Lean4Terria/OriginalHealingPotions.lean == RELEASE moduleSha256 165e5dbd...; Replay.lean, PotionProbe.cs, PotionPatch.cs, scenarios.json, native.json all match RELEASE. All 19 modules in build-receipt.json: repo source sha matches; olean/object present. Replay exe sha ab1fbf07... matches build-receipt (RELEASE.json itself does not name exe/olean/object hashes; only receipt does).
- Replay rerun (cwd = repo root, isolated HOME): `.lake/original-healing-potions/build/bin/healing-potions-replay <native.json>` -> PASS item table (17 items)/Main.debuff 76/static delays; PASS 467 scenarios, 2308 state comparisons, 1879 ordered effects, 484 tick snapshots. rc 0. Log: replay.log.
- Controls: results.json 25/26 detected. Reran Mutant00, 07, 23: rejected; Mutant19 (survivor): passes. Mutant exe hashes recorded in results.json.
- Survivor addbuff-search-from-zero: equivalent. `first` is the first slot with !isDebuff (empty counts as non-debuff), so every slot < first has nonzero type; searching for type 0 from 0 or from first yields the same slot. Truly semantics-preserving.
- Fidelity: no sorry/axiom/opaque/unsafe/partial; no Float (Float32 used; one Float32.ofInt in delay path). Scope matches QuickHeal/QuickMana/GetItemToUse/ApplyPotionDelay/AddBuff chain/tick slice. Spot check of AddBuff additive cap (94 -> 600) and ActuallyTryToAddTheBuff restart loop is consistent with native replay (found by replay failure); not independently decompiled.
Notes:
- STATUS.md is stale (says WIP/no release, lists a failing replay) and contradicts RELEASE/INTERFACE; update or delete.
- Not covered: mounts, multiplayer, audible pitch draws, buffs with tick side effects, expert scaling (documented). Tick uses a potion-relevant slice only.
- Effect order, ApplyManaPotionManaHeat no-caller are documented; fine.
