# Gnome stage 2 — native probe notes (fork, 2026-11-20 23:05)

## Captures (`lk capture . ai`, cases `cases-ai.ndjson` from `gen_cases_ai.py`, 1 meta + 40 ai records)
| dir | records | corpus sha256 (plain) | gz sha256 | integrity |
|---|---|---|---|---|
| `captures/ai-arm64-20261120-224725` | 41 | 4b279a1c6629d43d7c0860fc49043db0f3d721e0ce687838bc46b6a646fb4b21 | 9aab50f3183b6833… | unchanged, exit 0, host removed |
| `captures/ai-x86_64-20261120-225316` | 41 | 4b279a1c6629d43d7c0860fc49043db0f3d721e0ce687838bc46b6a646fb4b21 | 9aab50f3183b6833… | unchanged, exit 0, host removed |
Corpora byte-identical across arches. No record throws. Dev capture `captures/aidev-arm64-20261120-224519` (10 records, cases
`cases-ai-dev.ndjson`, older field layout for some cases) is NOT referenced by leaf.json any more: delete it at cleanup (scratch).
The capture dirs still hold the patch toolchain copies (vanilla-Terraria.exe clone, Mono.Cecil.dll, Patch.dll, dotnet-home…) like
the stage-1 spawn captures did before cleanup — rebuildable, for the 6.5 assessment.

## Probe (Probe.cs kinds "meta"/"ai"; kind "spawn" untouched, copy before the edit: `stage2/Probe-stage1-before-ai.cs`)
- Init once per process (after stage-1 `Ready()`): dust/gore/item/combatText arrays filled, `TileObjectData.Initialize()` (CanPlace /
  PlaceTile 567 NRE otherwise), `ContentSamples.Initialize()` (bestiary credit ids for RegisterKill), Main.BestiaryDB = EMPTY
  BestiaryDatabase (RegisterKill → TryGrantingBestiary100PercentAchievement → GetBestiaryProgressReport iterates it; the full
  populator throws without NPC names and is not needed).
- Per case: whole 512×600 world rebuilt, NPC/dust/gore/item/combatText/player arrays fresh, BannerSystem.killCount zeroed, fresh
  BestiaryTracker, Main.rand = UnifiedRandom(seed) right before NewNPC(624) at (npcX, npcY).
- Texture: NPC_624.xnb is 32×462 (sha 58c111a3…22ac), read outside the sandbox with `stage2/xnb/XnbSize.cs` (zombie tool, leafkit
  dotnet) → `stage2/xnb/npc-624.json`; the probe installs that metadata (the capture sandbox denies Steam reads, Content/ is not
  cloned). `Main.npcFrameCount[624]` = 11 → frame height 42.
- killCount lives in `GameContent.BannerSystem.killCount[NPCtoBanner(BannerID())]` in 1.4.5.8 (not NPC.killCount).

## Facts for the Lean port
- allowsWind (WallID.Sets.AllowsWind true, 367 walls): 0, 106, 107, 138, 139, 140, 141, 145, 150, 152, 245, 315, 317.
  Wall 1 (used by `day-under-wall`, `day-then-night`) blocks wind. Meta also: bannerId 624, tileSolid[567] false,
  tileFrameImportant[567] true, tileCut[4] false, tileSolid[4] false.
- CanPlace-fail: terrain `torch` (type 4 at (npcX/16, floor-1)). `bslope` (slope 3 under the gnome) does NOT fail CanPlace.
- Statue 567 footprint: 1×2 at (cx, by-2) and (cx, by-1), frameX = 28·style (style = Next(5); seen 28, 56, 84, 112),
  frameY 0 (top) / 20 (bottom). PlaceTile also re-frames neighbours: in the window the ground cells (cx-1..cx+1, by) get
  frameX 18 (dirt, previously unframed 0) and a sloped tile gets frameY 72 (bslope also re-frames (cx, by+1)). The `tl` window is
  only x±2, y-4..+1: framing outside it (if any) is not recorded.
- Stone tick: the AI `ret`s at IL_024f but UpdateNPC continues in the same call: the inactive NPC still gets the post-AI part
  (gravity/collision: collideY, oldPosition/oldVelocity, stairFall true, position moves by velocity, FindFrame frameCounter, netUpdate
  false; spriteDirection 0 in `day-ground-27`). From the next tick on nothing changes (UpdateNPC skips inactive NPCs).
- RNG: no Main.rand draw at all while walking (no ambient Next(1000)); draws only from Dust.NewDust (6 per grounded stone attempt,
  1 per airborne day tick) and the statue style Next(5). Dust is culled outside the screen rectangle (remix-stone at floor 280:
  0 dusts, ri 0 → 1 = only Next(5)).
- Dust 43: alpha 254, colour (255,255,255,255), noGravity false, frame (430, 0|10|20), velocity already ×0.2, scale 0.5×(1+r).
- Jumps: −8 then +0.3 gravity in the same tick (vy −7.7) seen in player-above, los-near, wall-jump, remix-los-near, cliff;
  the 624 turn (vx = 3·dir) in `cave-wander` tick 159; the directionY<0 gap jump (vx×1.5 → 3.75) in `cliff-left`; −5 (step/half
  branch) in 7 scenarios. ai3 = 60 (LOS blocked) in 12 scenarios; ai0 counter flips in los-near/player-above/wall-jump.
- `cave-turn` (player inside the cave) turns by targetClosest, not by the 624 rule; the 624 turn is `cave-wander`.

## Decoded frames
### stone on the ground at tick 0 (Next(5) style, 6 dusts, statue, inactive) — `day-ground-27`
```
tick 0: ri 37 rs 1996271087 dust 6
  b: {"active": false, "collideY": true, "life": 0, "netUpdate": false, "oldDirectionY": 1, "oldPosition": [3913.0, 2370.0], "oldVelocity": [0.0, 0.30000001192092896], "spriteDirection": 0, "stairFall": true}
  nd: [0, 43, 3925.0, 2393.0, 0.12000000476837158, -0.14000000059604645, 0.4300000071525574, 254, [255, 255, 255, 255], False, 430, 10]
  nd: [1, 43, 3917.0, 2399.0, -0.14000000059604645, -0.2200000137090683, 0.5099999904632568, 254, [255, 255, 255, 255], False, 430, 0]
  nd: [2, 43, 3918.0, 2387.0, 0.320000022649765, 0.320000022649765, 0.550000011920929, 254, [255, 255, 255, 255], False, 430, 0]
  nd: [3, 43, 3921.0, 2393.0, -0.08000000566244125, -0.020000001415610313, 0.4950000047683716, 254, [255, 255, 255, 255], False, 430, 10]
  nd: [4, 43, 3920.0, 2397.0, -0.2800000011920929, -0.06000000238418579, 0.5649999976158142, 254, [255, 255, 255, 255], False, 430, 0]
  nd: [5, 43, 3918.0, 2388.0, -0.2800000011920929, 0.14000000059604645, 0.5899999737739563, 254, [255, 255, 255, 255], False, 430, 0]
  tl: [[244, 150, True, 0, 18, 0, 0, False, 0, 0], [245, 148, True, 567, 28, 0, 0, False, 0, 0], [245, 149, True, 567, 28, 20, 0, False, 0, 0], [245, 150, True, 0, 18, 0, 0, False, 0, 0], [246, 150, True, 0, 18, 0, 0, False, 0, 0]]
tick 1: ri 37 rs 1996271087 dust 6
  b: {}
```
### LOS blocked, player > 500 px: ai3 = 60, vx*0.95 -> |vx|<0.1 -> 0, early return — `los-far`
```
tick 0: ri 0 rs 3719736339 dust 0
  b: {"collideY": true, "direction": 1, "directionY": -1, "frameCounter": 0.07000000029802322, "netUpdate": false, "oldDirection": 1, "oldDirectionY": 1, "oldPosition": [3193.0, 2370.0], "oldVelocity": [0.07000000029802322, 0.30000001192092896], "position": [3193.070068359375, 2370.0], "spriteDirection": 1, "target": 0, "targetRect": [4300, 2358, 20, 42], "timeLeft": 936, "velocity": [0.07000000029802322, 0.0]}
tick 1: ri 0 rs 3719736339 dust 0
  b: {"ai": [0.0, 0.0, 0.0, 60.0], "frameCounter": 0.0, "oldDirectionY": -1, "oldPosition": [3193.070068359375, 2370.0], "oldTarget": 0, "oldVelocity": [0.0, 0.30000001192092896], "timeLeft": 935, "velocity": [0.0, 0.0]}
tick 2: ri 0 rs 3719736339 dust 0
  b: {"timeLeft": 934}
```
### 624 wall jump -8 + turn under the roof (IL_daa3..db1d), tick 159 — `cave-wander`
```
tick 158: ri 0 rs 3539041242 dust 0
  b: {"frame": [0, 168, 32, 42], "frameCounter": 2.1000073477625847, "oldPosition": [3944.599853515625, 2370.0], "position": [3947.099853515625, 2370.0]}
tick 159: ri 0 rs 3539041242 dust 0
  b: {"collideY": false, "direction": -1, "frame": [0, 378, 32, 42], "frameCounter": 0.0, "oldDirection": -1, "oldPosition": [3947.099853515625, 2370.0], "oldVelocity": [-3.0, -7.699999809265137], "position": [3944.099853515625, 2362.300048828125], "spriteDirection": -1, "velocity": [-3.0, -7.699999809265137]}
tick 160: ri 0 rs 3539041242 dust 0
  b: {"oldPosition": [3944.099853515625, 2362.300048828125], "oldVelocity": [-3.0, -7.399999618530273], "position": [3941.099853515625, 2354.900146484375], "velocity": [-3.0, -7.399999618530273]}
```
