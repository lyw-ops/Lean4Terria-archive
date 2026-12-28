# OriginalNpcAiStyle64 — report

Terraria 1.4.5.8 `NPC.AI()` for `aiStyle = 64` — Firefly 355, Lightning Bug 358, Lavafly 654, Faeling 677 — transcribed from the IL
in [`il/`](il/il-Terraria.NPC.AI.txt) (IL_31fd6…IL_32c25, an inline branch of `NPC.AI`, there is no `AI_064_*` method) into
[`Lean4Terria/OriginalNpcAiStyle64.lean`](../../Lean4Terria/OriginalNpcAiStyle64.lean), bit-for-bit against the private Mono host on
arm64 and x86_64 (Rosetta). Interface and preconditions: [INTERFACE.md](INTERFACE.md).

## What is covered

| | |
| --- | --- |
| original methods | the `aiStyle == 64` branch of `NPC::AI`; ported inside the module (pure code): `Utils.Distance(Rectangle, Vector2)` with `FloatIntersect`, `Entity.DirectionFrom`, `Vector2.Normalize/Distance/Length` (FNA), `Utils.SafeNormalize`, `Utils.ToTileCoordinates`, `WorldGen.InWorld(x, y, fluff)` |
| members | npc 355 Firefly, 358 Lightning Bug, 654 Lavafly (the registry members) and 677 Faeling (the fourth `aiStyle 64` type: it is the one with the map-edge push and the avoidance scan) |
| callees (not re-ported) | `NPC.TargetClosest` (verified elsewhere), `Main.netMode/dayTime/worldSurface/maxTilesX/maxTilesY/maxNPCs/tileSolid`, `Main.tile[x, y]`, `Main.player[i]`, `Main.npc[i]`, `Lighting.AddLight` (request) |

What the branch does, in order: (1) unless `netMode == 1`: `localAI[0] -= 1`; `ai[3]` (the random scale 0.75…1.10) is drawn while it is 0;
when the wander timer `localAI[0]` is `<= 0`: `TargetClosest(true)`, a new timer `Next(60,180)`, and a new drift target `(ai[0], ai[1])` —
the **far first move** (player more than 700 px away horizontally while `localAI[3] == 0`: speed 0.5…1.5, 1.0…1.5 beyond 850 px,
1.5…2.0 beyond 1000 px, direction × 100…250 px, and a further 100…250 px upward when the critter is below the player's top − 100) or the
**near drift** (`localAI[3] := 1`, a random unit vector times 0.05…1.5); (2) `scale := ai[3]`; (3) the Faeling: an inward push of the drift
target 0.5 per call within 40 tiles of an edge (capped ±3, except at the top where it caps `velocity.Y`), otherwise every 15 frames an
avoidance scan (hostile `Main.npc` with damage within 100 px, every `Main.player` within 150 px) whose averaged unit vectors ×2 are added
to the velocity (speed limit 8) and arm a 10-frame wander delay; the other three: the glow timer `localAI[2]` (`Lighting.AddLight` with the
type's colour × scale while it is above 3) and its re-arm after a `Next(30,180)` cooldown (at night, or deep underground by day, `Next(10,30)`);
(4) the velocity eases to the drift target over 80 frames, flips the vertical drift on solid tile or liquid below (up to four rows) and
when there is no solid tile within 30 rows above, flips the drift away from a wall (`velocity.X *= -0.2`), sets the Faeling's rotation
and `direction`.

## Evidence

Both architectures: the corpora are byte-identical for `main` and `x`; `s1`/`s2` differ only in the sign of three NaN results (CPU default
NaN, see limits). Every row is a real original `NPC.AI()` call recorded by Cecil hooks; the replay (a Lean program, linked dynamically
against the toolchain; `linkcheck` statically linked and compared) answers the callees from the record and compares every modelled field
by bits, the TargetClosest inputs and count, every `AddLight` request, the 30 untouched-field names and the `Main.rand` position.

| capture | records | content | frames per architecture |
| --- | ---: | --- | ---: |
| `main` | 68 | trajectories: `NewNPC` birth + the real `UpdateNPC` loop (original physics, `TargetClosest`, despawn), 660 frames (4 are 300/40-frame variants) | 43,440 |
| `s1`, `s2` | 520 + 520 | single `AI()` calls with arbitrary field combinations (all floats as bits, incl. NaN/inf in velocity, `ai[]`, `localAI[]`, `scale`), the world as fixture scene flat/house/cave/pool, day/night, `netMode` 0/1 | 1,040 |
| `x` | 784 | exact boundaries (700/850/1000 px, ±1; top − 100; glow timer 3; map-edge tile 39/40/41, 159/160/161, 109/110/111), scan ranges to the pixel (hostile 99/100/101, player 149/150/151 in four directions), last player slot 254, last NPC slot 199 / 150 / 5, a friendly NPC with damage (Guide), dead NPC slot and inactive player right next to the critter, `InWorld` edges (tiles 1, 2, 197, 198, rows 144…148), `Main.tileSolid` without wood | 784 |

Every member has its own birth-to-660-frame trajectories (each with its own seed and spawn, all from the original `NPC.NewNPC` birth): flat
(night and day), house (walls), cave (deep underground by day and night), pool (water below), wall pressing, three far starts (46, 55, 66 tiles
away: > 700 / > 850 / > 1000 px), a second player and hostile NPCs appearing and disappearing, a 300-frame hostile-NPC run, four map-edge runs (x < 40, x >
maxTilesX − 40, y < 40, y > maxTilesY − 40), a house run with wood made non-solid; with scripted player teleports, day flips and real
`StrikeNPCNoInteraction` hits (the critter is given 1000 life for the hit so NPCLoot, which needs a client player, is not reached).

Per member (arm64; x86_64 identical, [stats-arm64.md](stats-arm64.md), generated by [stats.py](stats.py)):

| type | traj | long (>=600) | traj frames | singles | frames | far first move | near move | TargetClosest | lights | collideX | turns | scripted hits | scan armed | edge x/y frames | glow armed | day frames | errors |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 355 | 17 | 16 | 10860 | 377 | 11237 | 106 | 95 | 293 | 1434 | 97 | 249 | 17 | 0 | 0/0 | 150 | 2921 | 0 |
| 358 | 17 | 16 | 10860 | 377 | 11237 | 103 | 96 | 311 | 1555 | 102 | 269 | 17 | 0 | 0/0 | 148 | 3074 | 0 |
| 654 | 17 | 16 | 10860 | 377 | 11237 | 87 | 82 | 295 | 1546 | 84 | 266 | 17 | 0 | 0/0 | 158 | 1854 | 0 |
| 677 | 17 | 16 | 10860 | 693 | 11553 | 63 | 76 | 265 | 0 | 57 | 348 | 17 | 1163 | 393/299 | 0 | 2058 | 0 |

Columns: far first move / near move = wander-timer frames taking the far or near branch; lights = `AddLight` requests; collideX = frames entering with the
last collision flag set; turns = changes of `direction`; scan armed = Faeling frames that ran the avoidance scan; edge x/y = Faeling frames with the centre tile
outside 40…maxTiles−40; glow armed = glow timer re-arms.

Negative controls (`negatives/n1`, tier `float`): **64/66 DETECTED, 2 declared equivalent** (each with an exhaustive check that `lk verify` re-runs), 0 not applied, over the categories
compare 17, constant 15, float 15, boundary 13, branch 13, arith 9, state 6, order 4, callee 3, flag 2 (ten categories). They include NaN ordering (four
`.un`-sense mutants), one-ulp constants (0.01f, 0.9f, 0.3f, −0.2f and the three glow colours), the double-vs-float square root rounding is the declared equivalent,
`Vector2.Normalize` axis, true division vs reciprocal multiply for the averaged direction, evaluation order of the 80-frame ease, every threshold of the far start /
glow timer / wander timer / map edges / scan ranges at its exact boundary, the top-edge `velocity.Y` quirk, draw ranges and draw order, `TargetClosest(false)`,
`AddLight` argument and tile order, the tile loops' lengths, `InWorld` fluff, `tileSolid`, the scan's `active`/`damage`/`friendly` filters. The first run (before the corpus exercised
netMode 0 singles, wood-free solid sets, dead NPC slots and the exact-range placements) left nine survivors: two are the declared equivalents above, the other seven were killed by extending the corpus (no holes declared).

## Original quirks (kept)

* **Top-edge cap writes `velocity.Y`**: at the top map edge `if (num2 > 3) velocity.Y = 3`, not the drift target `num2` (the other three edges cap `num`/`num2`).
* **`scale := ai[3]` after the wander block**, so a call that draws `ai[3]` (it was 0) already uses the new scale for the glow colours.
* **The far start never sets `localAI[3]`**: a critter that is still more than 700 px away keeps taking the far path at every wander timer until it takes a near one.
* **Obstacle loop flips per tile**: while falling, every solid or liquid tile in the 4 rows below flips the drift target again (and damps `velocity.Y` by 0.9), so an even count cancels.
* **Velocity limit uses `SafeNormalize`**: a NaN velocity is not rescaled (`Length > 8` is false).
* **`DirectionFrom` of a coincident centre is NaN** (Normalize of the zero vector; read from the IL and the module, not separately exercised by a coincident-centre case).
* The avoidance code computes `Center + direction * 10` and discards it.
* The left/right edge pushes add 0.5 to the drift target *before* testing the ±3 cap (so the target can sit at exactly ±3).
* `Vector2 / float` divides each component (no reciprocal multiply) while `Vector2.Normalize` multiplies by `1 / sqrt`; `Vector2.Length`, `Distance`, `Normalize` take the
  double square root of the float sum and round to float.

## Limits

* `Patch.cs` replaces the bodies of `NPC.FindFrame`, `CombatText.NewText(string)` and `Dust.NewDust` by no-ops, and `Lighting.AddLight` by a recorder (sprite frames, damage-number fonts,
  the client dust pool and the light engine are absent headless and not read by the branch); the branch's own `AddLight` requests are compared, the engine is not modelled.
* Mono quirk: the probe runs the `TownNPCProfiles` static constructor once with `Main.dedServ = true` before the first `NewNPC`; `GiveTownUniqueDataToNPCsThatNeedIt` then runs unpatched.
* `Main.tileSolid` is set by the probe (dirt, stone, grass, wood = 0, 1, 2, 30; `x` and one trajectory per member drop wood); the headless host does not run the tile-property initialiser.
  Other tile types are not exercised.
* Scripted hits unprotect the critter (`dontTakeDamage`) only for the hit; hostile NPCs the script spawns would otherwise kill it on contact.
* arm64 and x86_64 corpora differ only in the sign of NaN results (0x7FC00000 vs 0xFFC00000) in a few single calls with NaN inputs; the replay compares NaN = NaN. Positions are kept finite
  (float→int conversion of NaN/inf differs per architecture).
* Captured with `netMode` 0 (and 1 for 15% of the single calls, which skip the wander block); `netMode` 2 runs the same code as 0.
* Hostile NPCs are type 1 (hostile, damage 7) and 22 (friendly, damage 10); players are the standard player plus one more in slot 1 or 254.
* The Lean `Main.rand` is checked by position: between two calls the replay burns the draws the original's other code made (`rawBefore`), then compares the next draw after the call.

## Reproduce

`python3 gen_cases.py` (seeded) → `lk capture . main|s1|s2|x` → `lk build . b4` → `lk replay . b4` → `python3 make_negatives.py` → `lk negatives . n1 -j 3` → `lk release . --build b4 --negatives n1` → `lk verify .`.
