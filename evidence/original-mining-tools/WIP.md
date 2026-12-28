> **Superseded (2026-11-19 late): see REPORT.md / INTERFACE.md / RELEASE.json. The text below is the earlier WIP handoff, kept as is.**

# OriginalMiningTools — WIP handoff (2026-11-19, stopped at usage limit)

Status: **WIP, not released.** No `RELEASE.json` / `INTERFACE.md`: no Lean comparison exists yet.
`Lean4Terria/OriginalMiningTools.lean` has **not** been created. No shared file was touched; nothing committed.

## Done
- `tools/ildump.py` + `tools/ILDump.cs`: Cecil disassembler run on the read-only desktop exe
  (sha d52c7ea7…03e0). `il/` holds every method in scope: UseMiningTools, ActuallyUseMiningTool,
  TryPoundingTile, PickTile, PickTile_DetermineDamage, GetPickaxeDamage, DoesPickTargetTransformOnKill,
  ClearMiningCacheAt, HitTile.* (HitObject/AddDamage/SortSlots/Clear/TryFinding/Prune), KillTile and its
  helpers, CheckTileBreakability*, CanKillTile, SquareTileFrame/TileFrame/TileFrameCosmetic, reach
  (GetTileRegion/GetRanges/InTileBounds), ItemCheck, and OwnerOnlyCode.
- `native/`: private desktop host. `capture.py` copies the exe into a sandbox jail with a private HOME,
  patches it with `MiningPatch.cs`, which adds record-only hooks, then runs `MiningProbe.cs`. The probe calls
  the real `Player.ItemCheck()` once per frame on an in-memory world. The run directory records
  `input-integrity.json`. `scenarios.py` holds fixtures (only `smoke` is defined; `ALL` is still TODO).
  `show.py` prints a summary.
- The smoke run `native/capture-lxupccng/native.json` passes. With the copper pickaxe it hits copper ore at
  t3, t18 and t33, and the third hit breaks the ore. That frame records the Tink sound, the 3/10 dust, the
  Item 12 drop and SquareTileFrame. Every event carries the full RNG table.
  Earlier failed runs are kept as `native/capture-*`.

## Facts established from the IL and the smoke run
- With a pickaxe (hammer = 0), each frame does the following:
  1. A swing is live when toolTime==0, anim>0 and controlUseItem. If the swing is live and the target is
     inactive or not an IsAHammerTarget, poundRelease = false.
  2. Out of range: return. In range: set cursorIcon.
  3. On a live swing, run ActuallyUseMiningTool.
  4. If releaseUseItem, poundRelease = true.
  5. The wall path does nothing.
- ActuallyUseMiningTool:
  1. HitObject(x,y,1) (the first call).
  2. If the tile is not tileAxe/tileHammer, run PickTile.
  3. If pick>0, `itemTime=(int)(useTime*pickSpeed)`. This is a direct store: **itemTimeMax is not
     written**. It also happens when damage is 0.
  4. TryPoundingTile sets poundRelease=false.
- PickTile:
  1. Type 504 returns.
  2. DetermineDamage runs HitObject (the second call), GetPickaxeDamage, CanKillTile and the transform
     check. The transform check calls AddDamage(update=false), which draws no sample.
  3. AddDamage(update=true) draws one Main.rand NextFloat and runs SortSlots.
  4. At ≥100: ClearMiningCacheAt, then KillTile. Otherwise KillTile(fail).
  5. If damage≠0, Prune.
- KillTile(fail) on an ordinary block:
  1. Sound, then dust (TileHitRuntime.emit already covers ores 6/7/8/9/166-169/22/204/37/56/58).
  2. SquareTileFrame(x,y,true), which re-rolls the centre with **1 genRand sample**. OriginalBankMining
     skips this for anything other than 147/161.
- KillTile on success:
  1. Drop through `OriginalItems.spawnStack` (16×16 rectangle, 2 samples).
  2. Clear: frame -1, frameNumber 0.
  3. Hellstone below UnderworldLayer gets lava 128.
  4. SquareTileFrame. Its TileFrame calls Liquid.AddWater on cells with liquid.
- Camera centre is screenPosition + (960,540); this matches the sound pan. The probe's `start.camera`
  read is wrong, so ignore it. tileRangeX/Y = 5/3.
- Host notes:
  - The probe sets `lastVisualizedSelectedItem` and installs real item texture sizes, which it reads
    from the XNB through FNA's LzxDecoder.
  - It builds a SpriteViewMatrix override.
  - It loads achievements, then removes the OnTileDestroyed listeners (otherwise a chat UI NRE occurs).

## Left
1. Fill in `scenarios.py` ALL with four pickaxes × these cases: legal reach, out of reach, insufficient
   power, accumulated taps with decay, and ore breaks. Item IDs to confirm: gold = 3?, nightmare = 103.
2. Write the Lean leaf:
   - reuse `OriginalHammerForeground.HitTile`/`prune`/`canKillTile`/`isAHammerTarget` and
     `OriginalTileHitRuntime.emit`;
   - port the HitTile ops, GetPickaxeDamage, PickTile, ActuallyUseMiningTool and UseMiningTools;
   - port the ordinary-block KillTile/SquareTileFrame;
   - report anything else as an `unsupported` boundary.
3. Build the private replay. It injects the native RNG at mineEntry, then compares timing, HitTile, the
   ordered events, dust, items, box tiles and frameNumber. Add negative controls, then write RELEASE and
   INTERFACE.
