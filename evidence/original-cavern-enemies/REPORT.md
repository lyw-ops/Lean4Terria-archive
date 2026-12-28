# Ordinary cavern enemies — report (stages 1–2: Cave Bat, Granite Elemental)

2026-11-20, Claude leaf session, Root assignment OriginalCavernEnemies (G02). New formal file only:
`Lean4Terria/OriginalCavernEnemies.lean`. No shared source, shared Lake, install, save or memory touched;
nothing committed. Private builds compile every dependency from `frozen-src/` (`cp -c -p` copies, hashes
in `frozen-src-sha256.txt` and RELEASE.json). Interface: `INTERFACE.md`.

## Priority (from the underground-spawn corpus)

`../original-underground-spawn/capture-pqyjnmem` with fixture-biased cases removed (spider walls,
marble / granite fixtures, pre-placed NPCs, boundary tiles, underworld rows), critters excluded:
- dirt layer (11,365 cases): red slime −8 3,159, blue slime 1 3,139, yellow slime −9 1,611, giant worm 10 163,
  pinky −4 45 (these slimes' update already exists in `OriginalGreenSlime`);
- cavern layer (9,066 cases): **Cave Bat 49 2,277**, black slime −6 1,752, mother slime 16 431, the world's
  cavern monsters 494‥497 (~680), the skeleton family 21 / 201 / 202 / 203 with small / big / armed forms
  (~1,200 together), undead miner 44 127, 217 121, skeleton merchant 453 67, giant worm 10 62.
Stage 1 is the Cave Bat; the black / mother slimes, skeletons and giant worm are the next stages.

## Original source

Desktop `d52c7ea7…3e0`, CIL dumped by `dump.py` / `Dump.cs` (Mono.Cecil on a physical private copy) into
`dump-axty8uro/il` (all of `NPC`, `Collision`, `Dust`, `Gore`, `Item`, `Main`, `CombatText`, the drop
rules). `tools/npc_reach.py` (constant propagation with `this` tracked: `F::type=49 F::aiStyle=14 …`,
integer arithmetic and `switch`) prunes each method to the bat's reachable instructions
(`reach-bat-*.txt`), which were read in full:
- `NPC.AI` IL_9cb0 … IL_bf57: `noGravity = true`; bounce on `collideX` / `collideY`; `TargetClosest`; the
  same steering block twice (IL_a8a1 and IL_afa7; the native run confirms both execute); `ai[1] += 1`; past
  200: reset on a clear `Collision.CanHit` to a dry target, reset past 1000, `ai[2]` swing ±1.5 vertical,
  ±4 horizontal beyond ±150, wrap at 300.
- `UpdateNPC` (no gravity step), `UpdateCollision` with `Collision_DecideFallThroughPlatforms` = true for
  `aiStyle` 14 (`TileCollision(fall, fall, …, hoik)`, `stairFall` kept), `FindFrame` IL_10f54 (sprite
  direction, rotation `0.1 vx`, 6 updates per frame over `npcFrameCount − 1` = 4 frames).
- `HitEffect` IL_129c7: alive `NewDust(…, 5, dir, −1)` while `i < dmg / lifeMax * 30`; dead 15 ×
  `NewDust(…, 5, 2 dir, −2)` and gore 82.
- `NPCLoot`: rules read natively (`GetRulesForNPCID(49, false)`): `NotRemixSeed` → Chain Knife 1325 1/250,
  Depth Meter 18 1/100, `DontStarveIsNotUp` → 5097 1/300; prefix pools from `GetRollablePrefixes` /
  `TryGetPrefixStatMultipliersForItem` (nothing rejected).

## Native evidence

`EnemyProbe.cs` (client mode, not dedServ) builds a declared cave arena (room, platforms, half blocks,
slopes, bumps; in "flight" mode full-height walls with a gap that block the line of sight), gives one
player a declared path, births the NPC through the real `Spawner.SpawnNPC` after `SetSpawnFlags`, calls the
real `NPC.UpdateNPC(i)` every frame, and at declared hits sets `life -= damage` and calls the real
`HitEffect` and, at death, `checkDead` (→ `NPCLoot`). Fixtures: `TownNPCProfiles` built once with
`dedServ` set; `ItemDropsDB` / `ItemDropSolver` / `BestiaryTracker` as `Initialize_AlmostEverything` builds
them; unloaded `TextureAssets.Npc[49]` / `Gore[82]` replaced by objects reporting the real XNB sizes
(`textures-bat.json`, 44 × 160 and 14 × 12). Every frame records all NPC fields, `NPC.gravity`,
`nearbyActiveNPCs` and `Main.rand`; every hit the new dust / gore / items and the stream.

`ReplayCavern.lean` rebuilds the arena, starts from the birth arguments and compares each frame and event:
- `capture-2x5zce8o` (mixed, 60 cases): 18,441 frames, 84 hits — 74,372 checks, **0 mismatches**;
- `capture-g0w7cfdn` (flight, 300 cases, 900‥1600 frames): 304,159 frames, 41,035 of them past 200
  (erratic flight), 4,237 wall and 1,598 floor bounces, 255 hits — 1,218,788 checks, **0 mismatches**;
- `capture-iqmethh0` (loot, 6,000 kills with luck 0 / ±0.3 / ±1): Chain Knife 23, Depth Meter 47, item 5097 21,
  all with natural prefixes — 78,000 checks, **0 mismatches**.

## Negative controls

`negatives.py`: 35 compiled mutants of the real source (bounce, steering, erratic flight, frames, rotation,
platforms, stats, dust, gore, loot rules / order / luck / amount draw / prefixes, line of sight), each run on
the three corpora. `controls/bat-first`: 34 detected, 1 build failure (my mutant text omitted an argument;
not counted); `controls/bat-fix`: that mutant corrected, detected. **35 / 35 detected, 0 survived.** All
attempts: `negative-attempts.ndjson`.

## Failure history (kept)

- `cap-bat-try1…try9.log`: probe fixture iterations (Item whoAmI, WorldItem fields, ItemDropsDB, rule reflection,
  banner API); none is a model failure.
- `replay-bat-first.log`: 31 stream mismatches, all one frame after a non-lethal hit: the replay driver did not
  carry the stream past `HitEffect`. Driver fixed (`replay-bat-second.log`, 0).

## Boundaries / caller facts

Liquids (`wet`) are `unsupported`. Remix / Don't Starve change the bat's rules. Combat text, the shared NPC /
dust / gore / item pools, banners, sounds playback, contact damage and actor scheduling are the caller's.

# Stage 2: Granite Elemental (NPC 483)

Root raised it to the top of this leaf: Main A's G02 natural case night_zombie_contact births a granite
elemental at update 38 (tile (3239, 518), `OriginalUndergroundSpawn` verified the birth) and stopped there.

## Original source

- `SetDefaults` IL_cb05 (483: 20 × 30, aiStyle 91, damage 24, defense 8, life 40, NPCHit7 / NPCDeath6,
  knock-back resist 0.6, value 1000, npcSlots 0.5).
- `NPC.AI` IL_418a6 … IL_4236e, pruned with `tools/npc_reach.py` (`granite-statics.txt`, `reach-granite-ai.txt`,
  1,422 reachable instructions, read in full): states -1 / 0 / 1 / 2 / 3 / 4; the only draw is the expert
  `Next(6)` after a hit. Quirks kept: state 0 reuses the horizontal gap's length for the vertical detour and
  checks that detour against the target's *position*; state 4 calls the same `CanHit` twice.
- FNA `Vector2` (`dump2-8wpc3sl0/il-fna`, FNA.dll sha in `sha256.txt`): `Length` / `Normalize` sum in `float`, then
  `(float)Math.Sqrt`; `Normalize` multiplies by `1 / length`; `op_Division(Vector2, float)` divides per component.
- `UpdateNPC` differs from the bat's only in the gravity step (taken when `noGravity` is false, with the
  `IsTileLoaded` = in-world test) and the `noTileCollide` move; `Collision_DecideFallThroughPlatforms` is false.
- `FindFrame` IL_11ac4, `HitEffect` IL_d97b (dust 240), `Dust.NewDust` frame wrap for types ≥ 100 (IL_0315,
  the only difference from type 5 in `reach-granite-newdust.txt`); drop rules read natively.

## Native evidence (`GraniteProbe.cs`, `ReplayGranite.lean`)

`GraniteProbe.cs` is `EnemyProbe.cs` plus: hits set `justHit` (as `StrikeNPC_Inner`), declared prefix pools,
`mode=natural` and `mode=expert`.

**Natural (Main A's case).** The probe loads Main A's world (`run-night_zombie_contact-5uufioe9/world.wld`) with the
game's own loader: `WorldFile.LoadFileFormatHeader`, `LoadHeader` (it stops in `WorldGen.clearWorld` →
`ClearCachedTileDraws`, a renderer cache, after reading the size; fresh tiles are allocated instead),
`LoadWorldFlags` (stops in `UpdateTimeRate` after `worldSurface` / `rockLayer`), `LoadWorldTiles` (after
`TileID.Sets.PostSetupContent`, which builds `SaveSlopes`; the tile section ends exactly at its offset). Main A's
recorded start cells are laid over it, the player is placed at A's recorded position of every tick, and the
elemental is born with the real `Spawner.SpawnNPC(51832, 8288, 483)`. Three runs from that birth
(`capture-0xwqjwxz`): untouched until `CheckActive` despawns it at frame 937; hits at 300 / 600 and a kill at
900; a hit at 120 and a kill at 450.
- Cross-check against A's own run: the elemental's position in all 35 of A's recorded ticks (38‥72, slot 1)
  equals the probe's bit for bit, in every run.
- `ReplayGranite` decodes the same world with `OriginalWorld.decode` (+ A's start cells): all 18,200 cells of the
  region (3170‥3309 × 470‥599) equal the real loader's (type, active, shape, actuation, wall, liquid); every
  tile type's `tileSolid` / `tileSolidTop` equals `OriginalTileRules.collision`; world size / surface /
  rock layer equal. Then the model runs from the birth: **27,529 checks, 0 mismatches**, including 105 frames
  compared directly with A's recording, the natural despawn, two kills and their drops.

**Arena corpora** (same arena as stage 1): `capture-6s24x0bx` mixed 80 cases / 25,122 frames (101,368 checks),
`capture-s1mhfl0u` flight 300 cases / 285,332 frames, 34,115 in the detour state and 43,980 bouncing
(1,143,970 checks), `capture-m8idl6dd` loot 6,000 kills (4036 ×120, 3109 ×231, 4400 ×347, 6167 ×65 with
prefixes, 3086 every kill; 78,000 checks), `capture-z2_bf7sh` expert 120 cases / 149,703 frames, 38,897 in the
shell, 15 expert kills (608,898 checks; `ScaleStats` stats taken from the native birth). **All 0 mismatches.**

NaN: in one frame of the mixed and one of the flight corpus the elemental reaches its detour point exactly;
`Normalize` of the zero vector gives NaN on both sides and `CheckActive` removes it. The probe runtime is
x86-64 (Rosetta; default NaN `0xFFC00000`), the replay arm64 (`0x7FC00000`); the replay compares any NaN as NaN
(first run: these two frames were the only mismatches, `replay-granite-*-first.log`), everything else bit for
bit.

## Focus capture (closes `g-detour-800`)

`GraniteProbe.cs mode=focus` (`cap-granite-focus.log`, `capture-gtegmpz8`, 100 cases, 100,612 frames): a room 80‥120 tiles wide
and 22‥29 high with one wall whose 3-tile gap is in the top rows; the elemental is born 12‥24 tiles from the wall at the gap's row
and the player stands on the floor 36‥52 tiles (576‥832 px) away beyond the wall, so the straight line is blocked while the level
ray through the gap is clear: the horizontal detour point is 600‥800 px away. `runs-stage2/detour_stats.py`: 53,783 frames in the
detour state, 1,154 of them with the point 600‥700 px away and 78 with 700‥800 px (the earlier corpora had none). Replay:
100 cases, 403,256 checks, **0 mismatches**. Trial captures (12 and 16 cases) made while tuning the geometry were deleted
(`DATA-ASSESSMENT.md`).

## Negative controls

83 compiled mutants of the real source (`negatives.json`: the stage-1 bat 35 + the granite 48, taken from `negatives.py`), built by
`lk negatives . n1` through the private shared-link pipeline and run on all nine corpora of the one replay executable
(`replay/Replay.lean` dispatches to the leaf's two original drivers `replay/Bat.lean` and `replay/Granite.lean`, which are
`ReplayCavern.lean` / `ReplayGranite.lean` with only `main` renamed and a namespace added). **83 / 83 detected, 0 survived, 0 build
failures, 0 not applied** (`negatives/n1/results.json`). `g-detour-800` (detour gives up at 600 instead of 800 px) is detected only
by the focus corpus (`MISMATCH case 0 frame 1 npc`); all the other corpora still pass it. Earlier legacy runs
(`controls/bat-first`, `bat-fix`, `bat-stage2`, `granite-first`, `granite-focus`) used the old builder (`negatives.py`) and are kept as
history: bat 35 / 35, granite 47 / 48 with that one survivor, then the survivor detected with the focus corpus.

## Release (leafkit/1) and tier

`leaf.json` declares **tier float** (the source uses Float32). `lk build . b1` / `lk replay . b1`: all nine replays 0 mismatches
(counts in RELEASE.json). The native corpora were captured by the leaf's own `capture.py` (tModLoader's .NET 8 runtime, x86_64
under Rosetta); there is **no arm64 native capture** of these probes (the .NET host in the install is x86_64 only), so the
float tier's two-architecture rule is only half met: the replay executable is arm64 and compares against x86_64 native values
(the default-NaN sign is the one known CPU difference). `capture.json` in each capture directory was written afterwards from the
run's own `input-integrity.json`, probe copy and corpus hash (`arch: x86_64`). Stage-1 `RELEASE.json` is kept in `release-history/`.

## Failure history (stage 2, kept)

- `cap-granite-try1…try7.log`: world-loading fixture iterations (System.IO.Packaging in `GetAllMetadata`,
  `clearWorld`, `UpdateTimeRate`, `SaveSlopes`, A's slot index); `capture-6pf2k049` / `capture-1p7c61mx` are
  early runs (tiles not loaded / wrong slot cross-check), superseded.
- `build-g1.log`: shadowed mutable, `Header.surface`; fixed.
- `replay-granite-{mixed,flight}-first.log`: one NaN-sign mismatch each (above).
