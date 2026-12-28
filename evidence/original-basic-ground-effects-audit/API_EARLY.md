# Early API / counterexample receipt (read-only audit)

No production source is owned or changed by this task. The released workbench files also remain untouched.

## Confirmed blocking counterexample

`Counterexample.lean` runs current production emit/runtime for tile IDs0,1,2,6,7,8,9. Every case returns `KillTile prefix: tile/style/paint`; `OriginalTileHitRuntime.blocked` becomes true. Root's new always-enabled client prefix therefore stops ordinary ground mining before applying terrain/drop. See counterexample.log. This is a real helper/caller regression, not merely a missing visual.

## API advice before native sampling completes

Keep `emit(tile,x,y,fail,context,pool,random)` and its Result stable. Expand its internal dust-selection contract to carry RNG: a fixed `dustType : Tile -> Option Nat` is insufficient when MakeTileDust chooses one dust per iteration or modifies the resulting particle. A suggested private step is `makeTileDust(tile,x,y,pool,random) -> pool,particle?,random,unsupported?`, called once per native dust amount. Sound selection likewise needs to distinguish ordinary dig0 from the snow/ice and vegetation branches.

Do not change ground fail merely to `changed.isNone` or `drop.isNone`. Current first copper hit on grass2 changes its ID to0 while cacheDamage35 and current inferredFail=true. Original KillTile IL05a7..0693 explicitly performs grass->dirt in its **fail=true** branch. PickTile IL0205..020a calls KillTile(true) below100 damage. Dynamic continuous PickTile sampling is next; an assertion that grass conversion must use fail=false is not established and appears inconsistent with this CIL. The caller should ultimately pass the actual native attempt/final-fail event rather than infer successful clearance from a terrain change.

Basic core first: unpainted0/1/2 and common ores6/7/8/9. Do not silently skip effects to bypass unsupported; preserve the old headless None contract while the client implementation is completed and validated.


## Native sample update

Capture3 executed268 complete KillTile calls across all58 source-ground/exposed IDs, with zero KillTile exceptions. Important: stone1/common ores6/7/8/9 use type21/style1 Tink, not type0 Dig. Legacy type21 selects Next(3) once and sets no random pitch; type0 selects variation and pitch (two draws). Snow147 selects Item48/49 using one WorldGen.genRand/Main.rand draw before SoundEngine; ice161 uses Item50. Grass2 uses per-particle Next(2) to choose dust0 or2, even when NewDust later rejects the particle.

The first35-power native PickTile on grass2 calls KillTile(true), creates3 requests, keeps active and converts2->0; subsequent dirt hit calls KillTile(false) and creates10 requests. So the current inferredFail=true is correct for this conversion. Capture3's success-clear PickTile tail hit an uninitialized achievement fixture; those runs are not accepted as full continuous trajectories. This is being corrected by initializing an actual private AchievementManager/condition, without modifying PickTile/achievement algorithms.
