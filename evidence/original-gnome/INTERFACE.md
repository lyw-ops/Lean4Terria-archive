# OriginalGnome — interface (STAGE 1)

`Lean4Terria/OriginalGnome.lean` (imports `OriginalSurfaceNightSpawn` for `Ops`/`Birth`).

```lean
structure Context { x y wallAtTile worldSurface dayTime waterTile livingTree zoneCorrupt zoneCrimson gnomeChance(10) eclipse bloodMoon remixWorld }
livingTreeGnome  : Ops m → Context → m (Option Birth)   -- SpawnAnNPC IL_74f1..758a
checkGnomes      : Ops m → Context → (allowed : Bool) → m Bool   -- Spawner.CheckToSpawnUndergroundGnomes
undergroundGnome : Ops m → Context → m (Option Birth)   -- IL_758b..75e3
gnomeSelection   : Ops m → Context → m (Option Birth)   -- both, CIL order
defaults (expert : Bool) : Defaults                     -- NPC.NewNPC(624) fields
```
Call `gnomeSelection` where the caller reaches IL_74f1 (after the fairy check) with the live stream — by day or by night. By day a tile with no wall never gets a gnome
(IL_750d / IL_00a6) but the `RollLuck` and `Next(3)` draws of the underground check still happen. A birth is requested through `Ops.spawn` at `(x*16+8, y*16)` (Bottom).
`OriginalForestSpawn` currently stops at its `IL_7527: living-tree gnome` boundary and spawns the underground gnome through its own copy of this code; wiring `livingTreeGnome` there removes that boundary.
Defaults: Classic life 25 / damage 10 / knockback resist 1.0; Expert life 50 / damage 20 / 0.9; 14×30, aiStyle 3, defense 0, rarity 1, spriteDirection −1, target 255, timeLeft 937.
Evidence (leafkit/1, 2026-11-20 re-release): `RELEASE.json`; captures `captures/spawn-{arm64,x86_64}-*` (5000 real SpawnAnNPC calls each on the shipped Mono, corpora byte-identical; 4564 reach IL_74f1, 81 gnome births, Classic and Expert); replay `builds/b1` 18773 checks PASS on both; negatives `negatives/n1` 18/18 DETECTED. The stage-1 legacy evidence (.NET 8 host, `gnome-3uiri054/`, `controls/`) is kept and listed in `legacy/`.
NOT covered (stage 2, see `COORDINATION.md`): gnome AI (AI_003_Fighters with the 624 branches, turn to stone), FindFrame, contact damage, hit, death, drops.

# OriginalGnome — interface (STAGE 2: the gnome as an actor)

`Lean4Terria/OriginalGnome/Ai.lean` (namespace `Lean4Terria.OriginalGnome.Ai`; imports `OriginalNightEnemies`, `OriginalForestCritter`).

```lean
structure Env { world : OriginalGreenSlime.World, remixWorld, allowsWind (WallID.Sets.AllowsWind), frameHeight (42) }
structure Callees { canPlaceStatue x y direction : Bool   -- TileObject.CanPlace(x, y, 567, 0, direction, …)
                    placeStatue x y style : Bool }        -- WorldGen.PlaceTile(x, y, 567, …, style); the tile edit is the callee's
update : Callees → Env → Array Player → Rng → Enemy → DustPool → Except String Step   -- one NPC.UpdateNPC of NPC 624
Step { enemy, rng, nearby, dustPool, dust, sounds, statue : Option (x, y, style), killCredit, trace }
shouldTurnToStone / inAPlaceWithWind / findFrame / allowsWindWalls / allBranches / uncoverable
```
- Wiring: call `update` once per frame for an active gnome (Classic, single player) with the live `Main.rand` (`Rng`) and the shared dust pool.
  Birth comes from stage 1 (`gnomeSelection` → `Ops.spawn` → `defaults`), `Enemy` as in `OriginalNightEnemies`.
- Stone (daylight in a windy place, or below `maxTilesY-350` in a remix world): one dust 43 per airborne day tick; on ground
  six dusts, then `canPlaceStatue (cx) (by-1) direction`; `Next(5)` style; `placeStatue`; the step then has `statue = some (cx, by-1, style)`
  (the 1×2 statue occupies (cx, by-2) and (cx, by-1), frameX 28·style), `killCredit` (caller: `BestiaryTracker.Kills.RegisterKill`,
  `CountKillForBannersAndDropThem`, achievement 24) and an inactive body that still got the UpdateNPC tail (gravity, collision, FindFrame; no CheckActive).
- A gnome that cannot see its target and is more than 500 px away slows (×0.95) and skips the rest of the AI; it never knocks on doors,
  is never despawn-encouraged by day, tops out at 2.5 px/tick, jumps −8 at a wall and turns around under a roof 8 tiles above its feet.
- Sounds: none of its own in this path (no ambient draw); hit/death/loot are not ported (stage 3).
Evidence: `RELEASE.json`; captures `captures/ai-{arm64,x86_64}-*` (44 scenarios, 11070 frames, corpora identical), replay entries `ai-arm64` / `ai-x86_64`.
NOT covered: Expert/Master (IL_973d / IL_dc85 expert blocks), contact damage, StrikeNPC/HitEffect, death, NPCLoot, shimmer, statue spawns,
door handling (624 never knocks), wet physics beyond the ordinary water transition (not in the corpus).
