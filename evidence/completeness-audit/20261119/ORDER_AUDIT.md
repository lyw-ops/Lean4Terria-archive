# Encumbering latch versus zero-stack cleanup

Actual desktop image d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0 was copied physically and dumped in this audit's private directory. `native-cil-2i4hjpuq/source-guard.json` confirms original bytes unchanged. No gameplay run or shared build was needed.

`native-cil-2i4hjpuq/il/Player.Update-2446.il` exact order:

| CIL dump line | original offset | operation |
| ---: | --- | --- |
|2867|IL2006|ResetEffects clears preventAllItemPickups.|
|3305|IL248f|UpdateEquips scans inventory types and latches EncumberingStone4346.|
|3367–3376|IL2545..255b|Increment gemCount; skip inventory cleanup when count<10.|
|3406|IL25ab|In periodic inventory loop, TurnToAir if type0 or stack0.|
|3456|IL263a|Loop bound (the complete listing retains the exact test).|
|9561|IL6b2e|GrabItems sees the already-latched prevent flag.|

Thus given inventory(type4346,stack0) on the cleanup tick, original equipment refresh first sets prevent=true, cleanup clears the item, and GrabItems still uses true. Snapshot Session did refreshInventory immediately before grabItems and derived the flag afterward (`source/Lean4Terria/OriginalSession.lean:688`, `:1453`), which loses that conditional state. Root received the finding and changed the caller to latch before cleanup; that later source is separately listed in workspace-drift.json and is not silently attributed to the earlier replay receipt.

Normal reachability is separate. The inspected common vanilla DropSelectedItem replaces the source with a new Item; PickupItemIntoMouse replaces a source when stack<=0; LeftClick mouse merges normalize an empty mouse item. Encumbering toggle changes4346/5391 type. The current original recipe catalog contains no4346 occurrence. These observations do not establish a normal gameplay sequence that carries a zero-stack4346 into the next UpdateEquips. **No naturally reached counterexample was claimed, and absolute unreachability was not proved.** The ordering fact is exact for the declared object state and matters to fidelity at input boundaries; it should not be inflated into a reproduced normal-player bug.

This directory is the only new write area. Previous pickup release evidence was not changed.
