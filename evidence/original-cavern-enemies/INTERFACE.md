# OriginalCavernEnemies — caller interface (stages 1–2: Cave Bat, Granite Elemental)

Formal file: `Lean4Terria/OriginalCavernEnemies.lean` (new). Namespace `Lean4Terria.OriginalCavernEnemies`.
Imports only released / existing modules (read, not changed): `OriginalGreenSlime` (the shared NPC body
`Slime`, `World`, `Player`, `Step`, `targetClosest`, `gravityFor`, `checkActive`), `OriginalForestCritter`
(`canHit` tile walk), `OriginalCombat.Loot` (`rollLuck`, `dropMoneyAt`, `dropHealsAt`, `dropPosition`),
`OriginalCombat.Dust` (`DustPool`). Desktop 1.4.5.8 `d52c7ea7…3e0`. Evidence: `REPORT.md`, `RELEASE.json`.

Stage 1 covers the Cave Bat (NPC 49), the most common cavern enemy (25 % of ordinary cavern births in
the underground-spawn corpus). Stage 2 covers the Granite Elemental (NPC 483), the actor Main A's
night_zombie_contact case births at update 38. Later stages of this leaf add the black / mother slimes, the
skeleton family and the giant worm, in the same style.

## Shared entries

| entry | original |
|---|---|
| `Enemy` | `{ npcType, body : Slime, noGravity, noTileCollide, lastInteraction }` |
| `canHit grid pos w h pos2 w2 h2` | `Collision.CanHit(Vector2, int, int, Vector2, int, int)` |
| `updateCollision grid gravity fall n` | `NPC.UpdateCollision` for a dry NPC (`fall` = `Collision_DecideFallThroughPlatforms`) |
| `newGore grid occupied type pos vel scale random` | `Gore.NewGore` (first free of 600, `Next(10,31)` then `Next(-20,21)`) |
| `naturalPrefix pool rejected random` | `Item.Prefix(-1)` with a declared prefix pool |
| `commonDrop env pos item denominator pool rejected loot` | one `CommonDrop(item, 1/denominator)` incl. `Item.NewItem` |
| `commonDropRange env pos item denominator low high pool rejected loot` | `CommonDrop(item, 1/denominator, low, high)`: `RollLuck`, `Next(low, high + 1)`, prefix, `NewItem` |
| `wrapDustFrame d` | the `NewDust` frame of a type ≥ 100 (`DustPool.create` returns `10 · type`) |

## `CaveBat`

| entry | original call / when |
|---|---|
| `spawn world x y` | `Spawner.SpawnNPC(x, y, 49, …)` → `NPC.NewNPC`; `(x, y)` is the Bottom; draws nothing |
| `update world players rng n (targetWet := false)` | one `NPC.UpdateNPC(i)` in the NPC phase; `world.frameHeight` = `desktopFrameHeight` (32) on the desktop client; returns `Step` (body, rng unchanged, `NPC.gravity`, `nearbyActiveNPCs` increments). A wet bat returns `unsupported` (liquid path not transcribed). `targetWet` = `Main.player[target].wet` (read only after 200 updates without sight). |
| `toEnemy n` | `Enemy` with `noGravity = true` for `OriginalStarterMelee` (`StrikeNPC` damage / knock-back: noGravity uses 0.5) |
| `hitEffect grid pool goreOccupied n direction dealt random` | `NPC.HitEffect(direction, dealt)` called by `StrikeNPC_Inner` after `life -= damage`: dust (`DustPool`, the viewport is the caller's screen) and gore 82 on death; returns the new pools and stream |
| `dropLoot env n random` | `NPCLoot` from `checkDead` (after `HitEffect`, hit sound, death sound): Chain Knife 1325 (1/250), Depth Meter 18 (1/100), item 5097 (1/300), coins (value 90), hearts / stars; all luck rolls use `env.luck` |
| `hitSound` / `deathSound` | `(3, 1)` NPCHit1, `(4, 4)` NPCDeath4 (LegacySoundStyle SoundId / Style) |
| `bannerId` | `NPC.BannerID()` = 49 (kill counting belongs to the caller's BannerSystem) |
| `typeId`, `frameCount` (5), `desktopFrameHeight` (32) | `NPC_49` is 44 × 160 |

Contact damage is the generic one (`body.damage` 13, `OriginalAngryBones.contactNpc` as the night enemies use).

Order inside one frame (as `NPC.UpdateNPC`): gravity static → `soundDelay` → life ≤ 0 → old target /
direction → `gfxOffY` → bat AI (bounce, `TargetClosest`, two steering blocks, `ai[1]` / `ai[2]` erratic
flight) → `immune` → small `vx` cleared (no gravity step) → `UpdateCollision(fall = true)` → `FindFrame` →
`CheckActive`. None of it draws from `Main.rand`.

## Boundaries and caller facts

- Liquids (`wet`), lava, honey, shimmer: `unsupported`.
- Remix and Don't Starve worlds change the bat's drop rules: `dropLoot` is for ordinary worlds only.
- `StrikeNPC_Inner` also creates combat text (`CombatText.NewText` draws `Main.rand`); that stays with the
  caller's combat-text owner (`OriginalNpcCombatText`).

## `GraniteElemental`

State: `Granite` = `{ body : Slime, localAI0, noGravity, noTileCollide, dontTakeDamage }` (the `NPC` fields
the elemental's AI writes that `Slime` lacks).

| entry | original call / when |
|---|---|
| `spawn world x y` | `Spawner.SpawnNPC(x, y, 483, …)` → `NPC.NewNPC`, `Bottom = (x, y)`; classic stats (20 × 30, life 40, damage 24, defense 8, knock-back resist 0.6, value 1000, npcSlots 0.5); draws nothing. Main A's update-38 birth is `spawn world 51832 8288`. |
| `update world players rng g (expert := false)` | one `NPC.UpdateNPC(i)`; returns the new `Granite` and the `Step` (`NPC.gravity`, `nearbyActiveNPCs`, `rng`). `world.frameHeight` = `desktopFrameHeight` (60). Classic: draws nothing. `expert` = `Main.expertMode`: after a hit (`body.justHit`, set by `StrikeNPC`) the AI draws `Main.rand.Next(6)` and on 0 curls up (`ai[0] = -1`, gravity on, `dontTakeDamage`). A wet elemental returns `unsupported`. |
| `ai grid players expert rng g` | the `aiStyle` 91 branch alone |
| `findFrame frameHeight n` | its `FindFrame` branch |
| `toEnemy g` | `Enemy` for `OriginalStarterMelee` (`noGravity` from the AI) |
| `hitEffect pool n direction dealt random` | `HitEffect`: alive one dust 240 per positive hit (`i < dmg / (lifeMax · 50)`), dead 30 × dust 240 `(2.5 dir, -2.5)`; no gore |
| `dropLoot env n random (fromStatue := false)` | `NPCLoot`: 4036 1/50 (not from a statue), Granite Block 3086 × 5‥10 (still one `RollLuck(1)`), 6167 1/80 (prefixes 62‥80), Night Vision Helmet 3109 1/30, 4400 1/20, coins (value), hearts / stars; luck from `env.luck` |
| `hitSound` / `deathSound` | `(3, 7)` NPCHit7, `(4, 6)` NPCDeath6 |
| `bannerId`, `typeId` 483, `frameCount` 22, `desktopFrameHeight` 60 | `NPC_483` is 60 × 1320 |

Order inside one frame: gravity static → `soundDelay` → life ≤ 0 → `preAI` → AI (sets `noGravity = true`,
`noTileCollide = false`; state machine) → `immune` → gravity step only when `noGravity` is false (shell),
with the world-bounds `IsTileLoaded` test → small `vx` cleared → `UpdateCollision` (platforms are solid:
`Collision_DecideFallThroughPlatforms` is false) or, with `noTileCollide`, a plain move → `FindFrame` →
`CheckActive` (a far elemental despawns after `timeLeft` = 937 updates, as in Main A's case at frame 937).

Caller facts:
- Expert `SetDefaults` stats (`ScaleStats`: life 80, damage 48, value 2500, knock-back resist 0.54 here) are
  not in `spawn`; an expert caller supplies them. The expert AI path itself is verified.
- Reaching a detour point exactly makes `Normalize` of a zero vector: the position becomes NaN and
  `CheckActive` removes the elemental that frame (the original does the same). The NaN's sign is the CPU's
  default NaN (x86-64 `0xFFC00000`, arm64 `0x7FC00000`).
- State 2 (through tiles) is transcribed but this AI never enters it.
