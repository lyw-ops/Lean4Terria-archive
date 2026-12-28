# Night enemies at run time — caller integration of the released `OriginalNightEnemies` (Claude, 2026-11-19)

**STATUS: DEV — integrated and replayed against the live build only; not frozen, no caller negatives yet.**
No commit, nothing deleted.

Released input (unchanged): `Lean4Terria/OriginalNightEnemies.lean` `c5c893a6…`
(`.lake/original-night-enemies/RELEASE.json`, scoped to base Zombie 3 / Demon Eye 2). The natural night
selector is the other session's `OriginalSurfaceNightSpawn` and is not used or written here.

## What the callers do now

- `OriginalCombat.Actor.nightEnemy`: slot actor with `active` / `typeId` / `toCombatNpc` / `applyHit`
  (active kept through HitEffect, cleared after the death path) / `contactSource` (ordinary contact path,
  shared CombatText channel and the full Hurt / death pipeline).
- NPC phase: `updateWithAudio` on a client (groan, door Dig, water Splash, resolved at their AI sites on the
  `UpdateNPCs` stream; played instances go to `npcSounds`), `update` headless; dust in the shared pool;
  `graveyard` = the local player's `ZoneGraveyard` of this update's scan, `eclipse` from the header.
- Strikes (melee, stab, the Guide's arrows): `hitEffects` with the real 600-slot Gore occupancy. The strike
  callback (`OriginalStarterMelee.OnStrike`) now returns `StrikeEffects` with the Gore it created;
  `State.absorbGore` puts them in the first free slots in `NewGore` order.
- Gore phase: one pool for every type — `OriginalCombat.advanceGorePool` / `goreSprite` dispatch to the
  released transcription of each type (151..153 `OriginalGore`, 1..5 `OriginalNightEnemies`).
- Death path: `dropLoot` (with `EyeOfCthulhuDefeatedAndNoAltarsInWorld`), banners 3 / 2 (loaded from and saved
  to the world header like the dungeon banners), strike sounds through the plain NPC sound table.
- Spawns: `OriginalForest.applySpawns` places net IDs 3 and 2 (other night net IDs stop as before).
- Window: `drawNightEnemies` (`npcSprite`, lit at the NPC centre), Gore 1..5 through `drawGores`.

## Boundaries (explicit, `npcBoundary`)

- **Player.luck ≠ 0** at a player strike (`DamageVar(damage, luck)`, `ProcessHitAgainstNPC` IL_02f5 /
  `Damage_PVE_Inner` IL_0cea) or an NPC kill (`RollLuck` in every drop rule, `NPCLoot_DropMoney`,
  `NPCLoot_DropHeals`): ported at luck 0 only. IL in `../death-runtime/il/` (`Main.DamageVar`, `Luck.RollLuck`,
  `CommonDrop.TryDroppingItem`, `NPC.NPCLoot_Drop*`, `DamageVar-and-RollLuck-callers.txt`). Applies to every
  NPC, not only these two. Next package.
- Demon Eye kill after the Eye of Cthulhu is down: `Skyblock.noAltars` = no tile 26 at the last
  `Skyblock.Calculate` scan (IL in `../death-runtime/il/Skyblock.Calculate.il`), not tracked.
- A night enemy's Splash on a client: the physical `Splash_0` playing state is not tracked.
- Gore pool full during a hit effect (the effects are rolled against the pool as the phase began).

## Native captures (`.lake/original-player-death-client/`, desktop `Terraria.exe` `d52c7ea7…`)

Recorder supplement: every active `Main.gore` slot and every active NPC slot (netID, position, velocity,
life) after the whole update; harness: unloaded `Asset` objects for Gore 1..5 like 151..153 (the original
crashed in `Gore.Update` without them, `failed-attempts/night-gore-assets-missing/`); fixture `actorLife`
(declared NPC life after SetDefaults, applied on both sides).

| capture | dev result |
|---|---|
| night_zombie_melee (Zombie, declared life 5; 3 strikes, kill at 63 in the stab's projectile phase: NPC_Killed_2, 5 Gore, coins + pickup) | pass, 150 updates; 236 end-of-update NPC checks, 440 Gore slot checks |
| night_eye_melee (Demon Eye, declared life 3, killed by one strike: 2 Gore) | pass, 150 updates; 292 Gore slot checks |
| night_zombie_contact_left (contact Hurt, knockback right) | pass, 72 updates, 1 Hurt with its sound |
| night_zombie_contact (from the right, knockback left) | equal to update 37; update 38 stops on the released spawner's boundary `SetSpawnFlagsForChosenTile IL_0319: spawn tile below the rock layer` |

Superseded and failed captures kept: `failed-attempts/night-scenarios-after-main/`,
`night-melee-held-button/` (non-auto-reuse shortsword held: one use only), `night-gore-assets-missing/`,
`night-before-gore-assets/`, `night-before-end-slots/` (rows record NPC slots after UpdateNPCs, before the
projectile phase that kills).

## Not covered yet

Zombie groan / door knock / water entry in a capture (the sites are wired, not observed here), the
Guide's arrows against these two, the natural night birth (selector owner), drawing order against other NPCs
(drawn per kind, not by slot), frozen build and caller negatives.

## Natural night births (later the same day) — released `OriginalSurfaceNightSpawn` `e84a84eb…`

- `OriginalForestSpawn.spawnAnNPC` (released `55676f1a…`, integration owner returned to me): the
  `GetZombieSettings` draw (IL_0009) keeps its value; at IL_4635 by night the leaf runs with `Ops` on
  this attempt's own stream and `Player.luck`, births collected in request order;
  `NPC.AnyHelpfulFairies` (fairy, unreachable on the surface) is a boundary; a birth with ai2 /
  TargetClosest is a boundary. New `World.night : Option NightInputs` (moon phase, `fireFlyChance`,
  `Main.halloween` / `xMas`, base `statLifeMax`); `none` keeps the old boundary.
- `TileID.Sets.IcesSnow` = {147, 161, 163, 164, 200}: read from the running original
  (`tile_sets_survey`, `tile-sets-icessnow.json`); the byte pattern also occurs once in the binary.
- Seasons: `Main.checkHalloween` / `checkXMas` / `isHalloweenDateNow` IL (`../death-runtime/il/`):
  Halloween 10 Oct – 1 Nov, Christmas 15 – 31 Dec, or the world's force flags. Called at `LoadWorld`
  and `UpdateTime_StartDay`; the session computes them from the window's local date on its first update
  and again after each dawn (`OriginalForest.seasonAt`). Load-time vs first-update date can differ only
  across midnight at load.
- `OriginalWorld` header: the bytes it skipped are now read (no position change), `SaveWorldFlags`
  IL_0649..066a lantern night (cooldown, genuine, manual, next night) and IL_0680 / 068b / 07e1 / 07ec
  the four season force flags.

| capture | dev result |
|---|---|
| night_surface_spawn (night, surface box at 1950, idle, 1500 updates) | equal through update 48, including the natural base Zombie born at 38 and its updates; update 49: the original births a slime on a tile below the surface at night — the night cavern path is not transcribed (`IL_462b` boundary) |

Superseded: x 2600 was snow (`failed-attempts/night-surface-snow-zone/`), x 2250 had a Sunflower (buff 146
Happy! and its spawn effect are not modelled: `failed-attempts/night-surface-sunflower/`).

Open from this: Sunflower (scene tile 27 → Happy! → `Player.sunflower` in the spawner), the night path
below the surface, every night variant (small / big / other families, other Demon Eyes, fireflies,
gnomes) without an actor yet.
