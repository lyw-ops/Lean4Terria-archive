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
Evidence: `RELEASE.json`, `formal-replay.log` (5000 native SpawnAnNPC calls, 18313 checks, 0 mismatches; 65 gnome births), `controls/` (18/19; survivor equivalent).
NOT covered (stage 2, see `COORDINATION.md`): gnome AI (AI_003_Fighters with the 624 branches, turn to stone), FindFrame, contact damage, hit, death, drops.
