# Forest critters, vanilla 1.4.5.8: the Guide-path bunny (type 46) frame by frame, a dry walking sample, bird births

The anchor is the first critter of the continuous seed-42 run with the Guide kept
(`../../original-forest-spawn/1.4.5.8`, `fw_desktop` fixture). `NPC.SpawnNPC` creates a bunny in frame 148 into slot 2,
bottom (34888, 5392). This folder follows it from its first `UpdateNPC` (frame 148, the same frame `NPC.NewNPC` created it)
up to and including frame 533: 386 frames, with the terrain, collision, `ai`, activity and slot contribution, frame and
shared random stream of the same run.

## Results

| check | result |
| --- | --- |
| host: NPC stage run as is vs the same stage replayed step by step (`compare.txt`) | 386 / 386 frames identical; continued to frame 1090: 943 / 943 |
| CIL interpreter running the installed `NPC.UpdateNPC` IL vs the host (`interp.txt`): every captured NPC field (≈755) and the stream table | Guide run 386 / 386, edge sample 320 / 320, Guide run to frame 1090 943 / 943 |
| **Lean** `OriginalForestCritter.update`, state chained from `spawn` and never reloaded, vs the host (`results.txt`): every listed field, the `"UpdateNPCs"` stream table after the update, `player.nearbyActiveNPCs` | Guide run **386 / 386**, edge sample **320 / 320** (stream chained through Lean as well), Guide run to frame 1090 **943 / 943**, danger scan samples **120 + 120 + 80 + 80 / 400**; `NewNPC` state identical in all |
| Lean `spawnCritter` vs the five bird births of the Guide run (74, 297, 297, 297, 74) | 5 / 5 identical in all 74 listed fields |
| `critterTexture` vs `Content/Images/NPC_{46,74,297,298}.xnb` and `Main.npcFrameCount` | 4 / 4 agree |
| negative controls (`negative-control.txt`): one stream draw dropped at the first frame; desktop-style splash dust draws; desktop frame height | all detected: 63 and 320 frames differ; 2 frames (both splashes); 340 and 245 frames |
| danger-scan gate controls (mutated module copies under `mutant/`, each built privately): line of sight ignored; distance gate removed; both removed; flee direction flipped | all detected: `danger_wall` 120 / 120 differ; `danger_far` 80 / 80; the production run to 1090 diverges at frame 643; `danger_clear` and `danger_idle` from frame 1 |

Rerun: `./replay.sh` (build privately into `build/` and replay; about a minute), `./replay.sh --mutant` (negative controls),
`./capture.sh` (re-capture through the private Mono host; Steam install and real saves read-only; about 20 min),
`./capture.sh --replay` (rebuild every derived file from `probe/work/*.json`), `./disasm.sh` (re-disassemble the IL read).

## Lean: `Lean4Terria/OriginalForestCritter.lean`

It imports `OriginalCollision` (shared `TileCollision`, `SlopeCollision`, `WalkDownSlope`; read only) and
`OriginalGreenSlime` (only for its `Rng`, so one stream value can pass through every slot of the NPC stage).

* `update world players others rng critter : Step` is one `NPC.UpdateNPC(i)`. `Step` carries the critter, the stream after
  the update, `NPC.gravity`, the `nearbyActiveNPCs` increments per player, `noSpawnCycle` (despawn), the splash
  `DustRequest`s / `SoundRequest`s, and `unsupported` naming the first path that is not transcribed (the critter and the
  stream are then returned unchanged).
* `updateCore` is the same step as `Except String Step`.
* `spawnCritter world type slot x y ai0..ai3 target` / `spawn` are `NPC.NewNPC` (no draws) for 46 / 74 / 297 / 298.
  `critterDefaults`, `critterTexture` and `desktopFrameHeight` hold the per-type constants (bunny 40, birds 24 on desktop).
* Pieces usable on their own: `stepUp` (`Collision.StepUp`), `wetCollision`, `drownCollision`, `solidTiles`,
  `solidTilesVersatile`, `gravityFor`, `targetClosest`, `ai007`, `updateCollision`, `findFrame`, `checkActive`.
* Tiles are read by coordinate only, through `OriginalCollision.Grid.tileAt`; nothing is snapshotted.

### Stage contract (as in vanilla)

Frame: `UpdatePlayers` → spawn stage (stream `"SpawnNPC"`; `NewNPC` here) → NPC stage → … The NPC stage
(`Main.UpdateWorld_NPCs`) runs these steps in order:

1. Set `player.nearbyActiveNPCs = 0`.
2. `CheckBossIndexes`, anchors, `ClearFoundActiveNPCs` / `UpdateFoundActiveNPCs`, …
3. `UpdateNPC(i)` for i = 0 … 199, all on one `Main.rand` (stream `"UpdateNPCs"`).

So the caller hands `update` the stream exactly as the lower slots left it and passes the result on to the next slot. A
critter created in the spawn stage gets its first `update` in the same frame. In the Guide run the Old Man (slot 0) and the
Guide (slot 1) draw 0 to 17 numbers before the bunny's turn in every frame (column 2 of `trajectory.txt`). The bunny's own
draws are `Next(300) = 249`, `Next(200, 400) = 374` and `Next(80) = 4`, all in frame 148, and none after that. In the
edge sample it draws in 61 of 320 frames (walk → idle: `Next(300)`, `Next(100)`; then one idle `Next(80)` per frame
while within 25 tiles of its home tile).

Inputs the integrator must supply per frame: the players (position, size, active / dead / ghost, aggro, item animation,
`npcTypeNoAggro[type]`, `talkNPC`, stinky, `tankPet`) and the other active slots (type, friendly, damage, stinky,
hitbox). `World` takes the world and camera statics: `worldSurface`, `bottomWorld`, day / weather flags, active ranges,
`NPC.sWidth` / `sHeight`, frame height, `tileDungeon`, `IgnoredByNpcStepUp`, and `effects` (see dust below).

## The Guide-path bunny (frames 148 … 533)

* Frame 148: `TargetClosest` (target 255 → player 1), `direction` toward the player's x (−1), `UpdateHomeTileState`
  (`homeTileX = 2180`, `homeTileY = -1`), and the walk roll. Bottom (34888, 5392).
* It walks left (`velocity.x` −0.07 per frame up to −1). Over the next frames it drops about 18 tiles (terminal
  `velocity.y` 10) into an underground pool.
* Frame 210: `WetCollision` hits, `wet`, `wetCount = 10`, 30 splash dusts and a splash sound are requested. Then gravity
  0.2 / max fall 7 and `Collision_MoveWhileWet` (×0.5) apply. `DrownCollision` keeps `ai[1] = 90` (walk prediction
  "keep walking") from frame 211 on. It leaves the water once and re-enters at frame 285 (second splash).
* Frame 238: `catchableNPCTempImmunityCounter` (90 from `NewNPC`) reaches 0, and `friendly` becomes false (only the
  bunny's own flag; nothing hostile is near).
* Frame 257: it hits a wall and turns (`direction` −1 → 1). Then it walks right on the pool floor to x 34945.85 at frame 533.
* `CheckActive`: the player is inside the 4032 × 2520 active range, so `nearbyActiveNPCs` goes 0 → 1 every frame. The
  player is outside the 1920 × 1200 `sWidth × sHeight` rectangle, so `timeLeft` is never refreshed and falls from 937
  (`NewNPC`: `activeTime × 1.25`) to 551.

## Danger scan (AI_007 `IL_13f8` … `IL_1a8f`)

The first version stopped with `unsupported` whenever any hostile NPC existed. In the production run that blocked
tick 534, where a Green Slime (netID −3, type 1, damage 6) spawns into slot 3 about 719 px from the bunny, almost
straight above it. The scan is now transcribed from the IL.

The bunny's `DangerDetectRange` is −1, so the range is 200. The `AttackType` widening needs local 5, which is false
for non-town NPCs. For each slot `k = 0 … 199` in order, an NPC counts only if it passes every gate:

1. It is active, not `CritterThatCanTurnOnPlayers`, not type 690, and either hostile with damage (`!friendly && damage > 0`)
   or stinky.
2. `k != whoAmI`. The bunny itself never counts, even after `friendly` turns off at frame 238.
3. Distance: `npc[k].Distance(this.Center) < 200`. That is `Vector2.Distance` between the centres: squared length in
   `float`, `Math.Sqrt` in `double`, back to `float`.
4. Line of sight, unless that NPC is `noTileCollide`: `Collision.CanHit(this.Center, 0, 0, npc[k].Center, 0, 0)`. Both
   points go through `Utils.ToPoint`, and the `Point` overload walks the tiles along the longer axis. A full solid block on
   both sides of a step, or a solid non-top block on the stepped tile, blocks the line.
5. The distance test again (`< 200`).

A counted NPC sets the flee flag (local 22) and keeps the nearest x offset on each side (locals 25 / 26).
`CanBeChasedBy` also runs here, but it only feeds locals 28 / 29, which the idle / walk paths never read.

If nothing counted, active living stinky players within 200 px are scanned the same way, without a line-of-sight test.

With the flag set:
* The flee direction is `+1` when there is no threat on the left, `−1` when there is none on the right, and otherwise
  `ToDirectionInt(right < −left)`. The nearest distance is the smaller positive side.
* `NPCID.Sets.PrettySafe[46]` is −1, so that cut-off never applies.
* A walking bunny turns to `−direction`.
* An idle bunny starts walking at once: `ai[0] = 1`, `ai[1] = 120 + Next(120)`, `localAI[3] = 0`, facing `−direction`. The
  walk code then runs in the same frame.
* While the flag is set, a friendly bunny's speed cap is 1.5 + 0.9 × (1 − life / lifeMax), with acceleration 0.1. The
  stuck turn is suppressed. A wall that would make it turn instead stops it: `velocity.x = 0`, `ai[0] = 8`,
  `ai[1] = 240`. That `ai[0] = 8` state is not transcribed and reports `unsupported` on the next frame.

Original traces (vanilla host):

| trace | setting | what vanilla does | Lean |
| --- | --- | --- | --- |
| `bunny-1090.txt` | the production Guide run continued to frame 1090 | slime at 650–720 px the whole time: no flee; turns at 643 / 1032 are ordinary wall turns | 943 / 943 |
| `danger_clear.txt` | Blue Slime 128 px to the right, clear sight | frame 1: direction 0 → −1, flees left at the 1.5 cap | 120 / 120 |
| `danger_wall.txt` | same slime behind a 10-tile wall | `CanHit` false: walks right, turns at the wall at frame 49 (distance 86.65, still blocked) | 120 / 120 |
| `danger_far.txt` | slime 240 px to the right | walks toward it and flips at frame 48, the first frame the float distance is under 200 (199.651) | 80 / 80 |
| `danger_idle.txt` | idle bunny, slime 64 px to the left | frame 1: idle → walk with `Next(120)`, flees right | 80 / 80 |

In the arena traces the slime sits in slot 1 and is not updated (only the bunny's slot runs), so it is a fixed input.

The production slime is excluded by both gates. A mutant without only the distance gate still matches the long trace,
because terrain blocks the line of sight to the slime. With both gates removed, Lean flees at once and diverges at frame
643 (cornered → `ai[0] = 8`).

The longer trace also reaches two other paths that would have stopped the step:
* the water exit splash at frame 928 (`wetCount = 0` when leaving water: `wetCount = 10`, the same 30 water dusts and
  sound 19 as the entry), now transcribed;
* the bunny's despawn in frame 1084 (`timeLeft` reaches 0, `active = false`, `noSpawnCycle`), which matches as well.

## Dry walking / platform-edge sample (`cases/edge.txt`, `probe/edge_capture.py`)

An arena carved in the same world copy: a stone floor, a 3-tile wood platform 3 tiles up, a 1-tile step, a 2-tile wall,
a tall wall, and the player standing to the right. `NPC.NewNPC(…, 46, 0, ai0 = 1, ai1 = 260)` starts the bunny mid-walk
on the platform. `Main.rand` is a fresh `UnifiedRandom(20261117)`. Per frame only `nearbyActiveNPCs = 0` and
`UpdateNPC(0)` run, so the stream is the bunny's alone, and the Lean replay chains it.

| frame | what happens |
| --- | --- |
| 1 | `TargetClosest`, facing the player (+1), home tile |
| ~45 | walks off the platform edge, falls 3 tiles |
| 102 | `Collision.StepUp` onto the step: `gfxOffY = 16` then the `UpdateNPC` easing |
| 170 | AI_007 jump at the 2-tile wall: `velocity.y = -5`, then × 1.2 (TownCritter) |
| 226 | turn at the tall wall |
| 250 | jump back onto the 2-tile wall |
| 260 | `ai[1] ≤ 0`: walk → idle with `Next(300)`, `Next(100)` |
| 261 … 320 | idle, one `Next(80)` per frame |

The player stands on screen here, so `CheckActive` refreshes `timeLeft` to 750 every frame (749 after its own −1). No idle turn
(`Next(80) == 0`) happens in these 60 frames.

## Birds (74, 297): initial states in spawn order, checked against the XNB sizes

| frame | slot | type | `NewNPC` bottom |
| --- | --- | --- | --- |
| 1069 | 4 | 74 | (32456, 4848) |
| 2156 | 6 | 297 | (34952, 4960) |
| 2311 | 8 | 297 | (32600, 4736) |
| 2890 | 9 | 297 | (32536, 4736) |
| 5473 | 13 | 74 | (32296, 4720) |

These are captured with `probe/bird_capture.py` in the same continuous run, and agree with the forest-spawn events. All
five share one template apart from `type`, `catchItem` (74: 2015, 297: 2016) and position. The template: aiStyle 24,
14 × 14, `npcSlots` 0.4, `knockBackResist` 0.8, life 5, damage 0, friendly, immunity counter 90, `timeLeft` 937,
`target` 255, `direction` 0, `spriteDirection` −1, home (−1, −1). `Main.npcFrameCount` is 5 and `NPC_74/297/298.xnb` is
30 × 120, so the desktop frame height is 24 (the bunny: 48 × 280, 7 frames, height 40).

Their first `UpdateNPC` (aiStyle 24, **not transcribed**) does the same thing for each bird: target the player, face it,
stay on the ground (`velocity` 0) and set `frame.Y = 4 × frameHeight`. `update` reports `unsupported` for these types.

## Not applicable / caveats

* **Dust and sound on the shared stream.** On this host `Main.gameMenu` is true (dedicated-server process), so each
  `Dust.NewDust` returns the spare index 6000 at its first instruction, and `PlaySound` is silent: neither draws. On the
  desktop client the 30 splash dusts at each water entry draw several `Main.rand` numbers each, but only when the dust
  rectangle meets the screen rectangle (`screenPosition`, `screenWidth/Height`, zoom) and the dust pool has room. The
  splash sound may draw too. `Main.rand` there is the `"UpdateNPCs"` stream. `World.effects.newDust` / `playSound` is the
  hook; the default draws nothing (the captured host). The `--mutant dust-draw` control shows the stream then differs at
  exactly the two splash frames.
* `NPC.sWidth` / `sHeight` (1920 × 1200 on this host) follow the window and zoom on desktop. `FindFrame` uses frame
  height 1 on the server and 40 (bunny) / 24 (birds) on desktop.
* `CheckDialogue` calls `ConditionalDialogue.TryGetPendingDialogue` every 10 frames; it has no effect for type 46.
  `targetSetFrame = Main.EverLastingTicker` is not modelled.
* The Lean step stops with `unsupported` on:
  * Lava, honey, shimmer (entry and exit), and the idle-in-water drown check.
  * Night, eclipse, rain, storm, slime rain, expert / master mode.
  * Buffs, `life < lifeMax`, hostile contact (`GetHurtByOtherNPCs`), players talking to the critter.
  * `ai[0]` other than 0 / 1, including the `ai[0] = 8` stop a cornered fleeing critter switches to; `ai[3] = 1`.
  * Doors, pressure plates and mines (`SwitchTiles`), conveyor belts, stair falls from far above the home tile.
  * `releaseOwner != 255`, statue spawns, multiplayer smoothing, the bottom of the world, and other NPC types.
  * The lava / switch / conveyor checks are conservative boxes around the critter. They stop the step if such a tile is
    merely near, rather than reproduce those systems.
* Every inactive tile in both captured boxes has type 0, so `OriginalWorld.Tile`'s `Option` id loses nothing here.
* The Guide-run replays feed the stream at the bunny's turn from the capture (other slots draw first). The arena replays
  (edge, danger) chain the stream through the Lean updates from one seeded table.
* `World.prettySafe` and `World.critterThatCanTurnOnPlayers` come from the capture here (−1; the vanilla set); `Other`
  needs `damage`, size and `noTileCollide` for hostile slots.

## Files

* `capture.sh`, `replay.sh`, `build.sh`, `disasm.sh` (with `il.SHA256SUMS`), `SHA256SUMS` (this folder's outputs).
* `results.txt`, `negative-control.txt` (with `mutant/<gate>/mutation.diff`), `compare.txt`, `interp.txt`.
* `il-coverage/` + `il-coverage.txt`: the IL the bunny executed in the 386 frames, per method, with branch counts.
* `trajectory.txt`, `trajectory-1090.txt`, `trajectory-edge.txt`, `trajectory-danger_*.txt`: one line per frame with position, velocity, `ai`, `localAI[3]`, direction, wet,
  collisions, frame, `timeLeft`, friendly, immunity, the draws before and by the critter, and `nearbyActiveNPCs`.
* `cases/bunny.txt`, `cases/bunny-1090.txt`, `cases/edge.txt`, `cases/danger_{clear,wall,far,idle}.txt`, `cases/birds.txt` (`probe/critter_tolean.py`, `probe/birds_tolean.py`);
  `replay/Bunny.lean`.
* `probe/`: `critter_capture.py`, `edge_capture.py` (scenarios `edge`, `danger_*`), `bird_capture.py`, `critter_compare.py`, `critter_interp.py`,
  `critter_coverage.py`, `critter_trajectory.py`, `tools/spawninterp.py` (CIL interpreter, extended this round),
  `tools/autoneeds2.py`, raw captures in `probe/work/`.
