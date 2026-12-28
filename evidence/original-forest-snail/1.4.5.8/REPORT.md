# Natural Snail (type 359, aiStyle 67), vanilla 1.4.5.8

The snail of the continuous seed-42 Guide run (the desktop fixture of `../../original-forest-spawn/1.4.5.8`). It is
born in the spawn stage of frame 3832 into NPC slot 11, `NewNPC` bottom (32552, 5648), and gets its first
`UpdateNPC(11)` in the NPC stage of the same frame. The comparison runs through frame 3980, against the raw archive
`../../forest-desktop-integration/snail-native/snail.json` and against this workspace's own captures. Two arena samples
cover the paths the natural frames never reach.

## Results

| check | result |
| --- | --- |
| this workspace's capture vs the raw archive trace (`archive-check.txt`): the 38 archived fields after the NPC stage | frames 3832–3980 identical (149 × 38 values) |
| host: NPC stage run as is vs replayed step by step (`compare.txt`) | 153 / 153 frames identical |
| CIL interpreter running the installed `NPC.UpdateNPC` IL vs the host (`interp.txt`): every captured NPC field (≈755) and the stream table | natural 153 / 153, box 600 / 600, drop 520 / 520 |
| **Lean** `OriginalForestSnail.update`, state chained from `spawn` and never reloaded, vs the host (`results.txt`): every listed field, the `"UpdateNPCs"` stream table after the update, `player.nearbyActiveNPCs` | natural **149 / 149**, box **600 / 600**, drop **520 / 520**; `NewNPC` state identical in all three |
| first draws at the snail's turn in frame 3832, through the Lean `Rng` | `Next(80, 111) = 81`, then `Next(7200) = 352` |
| negative controls (`negative-control.txt`) | all detected (see below) |

The archive differs only in frames 3828–3831, before the birth. There the archive's slot still holds an inactive
leftover (type 297, the Blue Jay born in frame 2311). In this workspace's run slot 11 has never been used. `NPC.NewNPC`
overwrites the slot, and from the birth on every archived value is identical.

Rerun: `./replay.sh` (build privately into `build/` and replay), `./replay.sh --mutant` (negative controls),
`./capture.sh` (re-capture through the private Mono host; Steam install, real saves and the archive read-only),
`./capture.sh --replay` (derived files only), `./disasm.sh` (re-disassemble; `il.SHA256SUMS`).

## Lean: `Lean4Terria/OriginalForestSnail.lean`

The module imports `OriginalForestCritter`, which brings `OriginalCollision`. From there it reuses `Rng` (the shared
NPC-stage stream), `World`, `Player`, `Other`, `Rect`, and `TileCollision` / `SlopeCollision` / `WalkDownSlope`. The
float rules match the bunny port: `float` operations in `Float32`, double compares where the IL converts.

* `update world dedicatedServer players others rng snail : Step` is one `NPC.UpdateNPC(i)`. `Step` carries the snail,
  the stream after the update, `NPC.gravity`, the `nearbyActiveNPCs` increments (0.5 per player in range),
  `noSpawnCycle` on despawn, and `unsupported` naming the first untranscribed path (the snail and stream are then
  returned unchanged). `updateCore` is the same step as `Except`.
* `spawn world slot x y ai0..ai3 target` is `NPC.NewNPC(…, 359, …)`, with no draws.
* `frameHeight dedicatedServer` is 1 on the server and 120 / 6 = 20 on desktop (`NPC_359.xnb` is 30 × 120,
  `npcFrameCount[359]` is 6).
* Pieces: `ai067`, `updateCollision` (the style-67 path, ending in `Collision_MoveSnailOnSlopes`), `findFrame`,
  `checkActive`, `targetClosest`, `gravityFor`.
* Stage contract as for the bunny: inside the NPC stage, slots in order on one stream, handed on to the next slot.
  The snail's first update is in its birth frame.

## What vanilla does (and the port reproduces)

IL: `NPC.AI` `IL_32fde` … `IL_3398c`. That is `original-forest-bird/NPC.AI.il` lines 78166 … 79105; the rotation easing
tail and the final velocity write sit after line 79050. `probe/il/N.AI.style67.il` holds this block, identical to that
dump.

* **Scale and hitbox:** `ai[3]` is the scale. On the first update it is rolled as `Next(80, 111) × 0.01` (here 0.81),
  and every later update sets `scale = ai[3]` and resizes the hitbox to `(int)(12 × scale)` = 9. The bottom stays put
  and `x` moves by `width / 2 − new − 2`: frame 3833, x 32546.30 → 32541.60 after the 0.3 step.
* **Facing:** the first update runs `TargetClosest` (target player 1, `direction` +1, `spriteDirection` 1), then sets
  `ai[0] = 1` and `directionY = 1`.
* **Stream:** while `ai[2] == 0` it rolls `Next(7200)` every update; a 0 would drop it. That is exactly one draw per
  frame after the birth frame's two, and none while falling.
* **Motion:** with `noGravity` it moves 0.3 px per frame along `(direction, directionY)`. `ai[1]` says whether it
  follows a horizontal (0) or vertical (1) surface; `ai[0] = 2` means touching. Losing contact flips the other axis.
* **Wall rotation:** the surface asks for 0 (floor), 1.57 (wall on its left), 3.14 (ceiling) or 4.71 (wall on its
  right), and also sets `spriteDirection`. `rotation` eases toward it by 0.1 per frame the short way round.
  * Natural run: at frame 3948 it runs off the end of its ledge (`collideY` false). At 3949 it has turned onto the
    ledge's face (`direction` −1, `collideX`, `ai[1] = 1`). Rotation goes 0.1, 0.2, … to 1.57 at frame 3965 and it
    crawls down the face to frame 3980.
  * Box sample: frame 141 right wall (4.71), 215 ceiling (3.14), 350 left wall (1.57), 423 floor (0). On the ceiling
    vanilla flips `direction` for one frame at every tile seam, and the port does too.
* **Falling:** `ai[2] = 2` comes from the `Next(7200)` hit, six untouched updates, or `Collision_MoveSnailOnSlopes`. It
  turns gravity on, spins by ±0.1 while faster than 0.3, and counts down on floor contact.
  * Drop sample: it drops after six untouched updates at frame 6, lands at 37, and resumes crawling at 39.
  * Frame 355: `SlopeCollision` lifts it at the slope tile, so it drops again, and lands at 439.
* **No water:** style 67 clears `wetCount` and skips `WetCollision` altogether, so a snail is never `wet`.
* **Animation:** `FindFrame` counts to 60 while moving: `frame.Y` steps 0, 1, 2, 3, 2, 1 frame heights every 10 frames.
  Falling faster than 1 px per frame shows frames 4 and 5, with the counter at 6 / 11.
* **Activity:** `CheckActive` adds 0.5 to `nearbyActiveNPCs`. In the natural run `timeLeft` runs down from 937
  (936 → 788) because the player is outside the 1920 × 1200 refresh rectangle. In the arena samples the player is close
  and it stays 749.
* **Neighbours:** two Green Slimes (slots 7, 10) are active during the natural frames. `GetHurtByOtherNPCs` tests their
  hitboxes every frame; they never touch the snail.

## Negative controls

| control | trace | result |
| --- | --- | --- |
| one draw dropped at the first update | natural | 1 / 149 frames differ. The natural stream is re-read each frame, and the shifted stream happened to give 81 again |
| one draw dropped at every update | natural | 149 / 149 |
| one draw dropped at the first update | box (stream chained) | 600 / 600 |
| desktop frame height 20 | natural | 122 / 149 |
| rotation step 0.2 (mutated module copy) | box | 77 / 600 |
| no `−2` in the resize shift | natural | 148 / 149 |
| slope contact does not drop the snail | drop | 166 / 520 |
| falling frame 4 held one frame longer | drop | 2 / 520 |

## Boundaries

* **Desktop vs server:** the captures are the dedicated-server process in desktop update order, as the archive is (its
  `frame.Y` steps by 1). On desktop only the frame height changes (20; see `frameHeight`). The snail makes no dust,
  sound or light on the shared stream: no critter sound for 359, and lights only for 360 / 655.
* **Transcribed but not exercised.** `style67-branches.txt` lists every style-67 branch side that no trace reaches.
  Apart from type checks (360 / 655 lights and speed) and the netMode / shimmer gates, these are:
  * the `Next(7200) == 0` drop itself (the other ways into the drop are covered);
  * hitting a wall while falling (reattach, skip the easing);
  * the stuck counter while falling (`localAI[1]` / `localAI[2]`);
  * a bottom-sloped tile ahead while falling;
  * a rotation above 6.28 being wrapped;
  * the `direction` flip inside `Collision_MoveSnailOnSlopes` (its conditions are evaluated, the flip never fires);
  * `FindFrame` with zero velocity.
* **Not transcribed (the step reports `unsupported`):**
  * shimmer under the snail;
  * other types (360, 655, …);
  * a `wet` snail, and lava next to it (a conservative box around its scan);
  * buffs, `life < lifeMax`, hostile contact (`BeHurtByOtherNPC`), and hostile NPC types ≥ 400 with their enlarged melee
    boxes;
  * pressure plates and mines next to it;
  * `releaseOwner`, statues, the bees flags, multiplayer.
* **Arena samples:** in the box and drop samples the snail is the only NPC, and only its slot is updated. The arena
  is carved into a private copy of the same world, near the surface.

## Files

* `capture.sh`, `replay.sh`, `build.sh`, `disasm.sh` (+ `il.SHA256SUMS`), `SHA256SUMS`.
* `results.txt`, `negative-control.txt` (+ `mutant/<name>/mutation.diff`), `compare.txt`, `interp.txt`,
  `archive-check.txt`, `style67-branches.txt`.
* `il-coverage/` (natural), `il-coverage-snail_box/`, `il-coverage-snail_drop/`: the executed IL per method, with
  branch counts.
* `trajectory-natural.txt`, `trajectory-box.txt`, `trajectory-drop.txt`: one line per frame.
* `cases/natural.txt`, `cases/box.txt`, `cases/drop.txt` (`probe/snail_tolean.py`), `replay/Snail.lean`.
* `probe/`: `snail_capture.py` (the critter capture with frames 3828 … 3980), `edge_capture.py` (scenarios
  `snail_box`, `snail_drop`), `bird_capture.py` (the birth-slot lookup), `archive_check.py`, the comparison /
  interpreter / coverage / trajectory tools, raw captures in `probe/work/`.
