# Snow Block 147 / Ice Block 161: KillTile sound and dust, and dust 51 / 80

2026-11-19, Claude session (bounded assignment from Root). New files only:
`Lean4Terria/OriginalSnowIceEffects.lean`, `Lean4Terria/OriginalSnowIceDust.lean` and this
directory. No existing source, `.lake/build`, evidence directory, installation or save was
changed; nothing was committed. Caller contract: `INTERFACE.md`.

Original: desktop `Terraria.exe` 1.4.5.8, SHA256
`d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`, always a physical private copy
inside a run directory under a write-jail sandbox; each run directory has `input-integrity.json`
with the installed hashes before and after (unchanged in every run).

## Rules established from IL (then checked natively)

- `KillTile` IL_008a..00bd: `KillTile_PlaySounds` runs unless `effectOnly`, `stopDrops`,
  `Main.dedServ`, world generation or `Main.gameMenu` (the `SpotProtected` return between them is the
  caller's guard and needs `noItem = false`).
- `KillTile_PlaySounds` IL_0040..009c: tile 147 (and 224) draws `WorldGen.genRand.Next(2)` and asks
  for `SoundID.Item48` on 0, `Item49` otherwise; IL_00a1..00ee: tile 161 (and 163, 164, 200, 541,
  736) asks for `Item50`. `WorldGen.get_genRand` returns `Main.rand`. `fail` is not read here.
- `SoundEngine.PlaySound(LegacySoundStyle, x, y, 0f, 1f)` → `PlaySound(2, x, y, style, 1f, 0f)`:
  the three styles are `LegacySoundStyle(2, 48 / 49 / 50)` with `Variations = 1` and pitch variance 0.
- `LegacySoundPlayer.PlaySound`: common head IL_0000..0185 (dedicated, volume 0, generation,
  `netMode 2`, distance to `Main.Camera.Center`, pan, attenuation, `soundVolume`); type 2 branch
  IL_045b..07b1: styles 48–50 have no volume factor, stop the old instance, create a new one, set
  volume and pan, pitch `Main.rand.Next(-6, 7) * 0.01f`; tail IL_251e..2559 adds `pitchOffset`,
  clamps, multiplies by `volumeScale`.
- `KillTile_MakeTileDust`: 147 → dust 51, 161 → dust 80, no selector draw, no paint effect;
  10 requests, 3 with `fail`. `Dust.NewDust` IL_0776..0785 sets alpha 50 for type 80.
- `Dust.UpdateDust`, `Dust.GetAlpha`, `Main.DrawDust`: no equality test against 51 or 80, the range
  tests on the type cover 59–65, 86–92 and 110–114 only, and the three `switch` statements are on
  `type - 299` (two) and on a loop index (one). So both types take the ordinary path.

## Native comparisons (zero tolerance, nothing native fed back)

Both replays are built by `build_replay.py`: every Lean4Terria module of the import closure is
elaborated from the working tree with `LEAN_PATH` pointing only at the build's own `lib`, compiled
to C, to an object and linked. Receipts: `build/prefix/build-receipt.json`,
`build/dust/build-receipt.json`.

### 1. KillTile prefix — `prefix-wl5psa3y/native.json`, `prefix-replay.log`

Real complete `WorldGen.KillTile` calls. **104 prefixes, 503 births, 56 resolved `SoundItem`
instances** match.

- 56 single calls: 147 and 161 × `fail` false / true × 14 modes — client, mute, audioOff, dedicated,
  net2, menu, generating, paused, effectOnly, stopDrops, far, full pool, mixed pool (four free slots),
  pressure (4300 occupied, density 0.5). Each from its own declared seed.
- 4 continuous chains of 12 calls (48 calls): one declared seed and an empty pool per chain; pool and
  random are threaded through all 12 `emit` calls, with cells at six columns (pan and volume vary),
  paint 0 / 1 / 31, both tiles and both `fail` values. Chains: audio on at volume 0.7, audio off,
  volume 0.25, and `Main.maxDustToDraw = 40` (creation pressure and refusals inside the chain).

The same binary also replays the 16 snow / ice rows of the earlier audited capture
`.lake/original-basic-ground-effects-audit/ground-prefix-6wnj5s82/native.json` (another run, other
seeds, paint 0 / 1 / 31, client and audio off): **16 prefixes, 104 births, 12 resolved instances**
match (`prefix-replay-audited-ground.log`).

Compared per call: the snow selector (bound, value, the full RNG table before it), the request
(type, position, style, volume scale, pitch offset), whether an instance resolved, its `SoundItem`
index, volume, pan and pitch bits; every particle (slot, type, alpha, gravity flag, position,
velocity, scale, rotation, atlas frame, colour, flags); slot reservations, density, `enabled`; the
56-cell RNG table and cursor at the end of the prefix and, in the chains, after the whole `KillTile`.

### 2. Dust 51 / 80 lifecycle and drawing — `dust-bnvv9i44/native.json`, `dust-replay.log`

**32 continuous scenarios: 4,170 `UpdateDust`, 4,104 `DrawDust`, 46,911 sprites, 682 births plus
65 births made between update and draw, 84 `GetAlpha` / `GetColor` pairs** match; `Lighting.AddLight` is hooked and is never called.

- 17 scenarios with direct `Dust.NewDust` births (the audited ground-dust scenario set with types
  51 and 80): single type, mixed with slot reuse, `maxDustToDraw = 8`, floor, wind, moving camera,
  short screen, forced `noGravity`, black light, light turning black, far camera, 0 / 2 draws per
  update, no draws, tinted with alpha 75, alpha 255 under black light.
- 9 scenarios added after the first control run left five draw mutants undetected: the draw camera
  moved (after the update) so that the particles straddle the left, right, top and bottom edge of
  the draw rectangle, and one fully outside; a light map with a different colour in every tile
  (the replay reads the declared table at the tile `drawParticles` asks for), also with a moving
  camera; births between `UpdateDust` and `DrawDust` with `maxDustToDraw` 8 and 30 (17 of them in
  slots at or above the budget, which the draw must skip).
- 6 joint scenarios: 58 real `WorldGen.KillTile` calls of 147 / 161 placed inside the same timeline
  (`OriginalSnowIceEffects.emit` in the replay), followed by `UpdateDust` and `DrawDust` every
  update: mixed, `maxDustToDraw = 24`, 0 / 2 draws, the game paused during the kills on odd updates, snow only, ice only.

Compared every update: all live particles before, after the births, after `UpdateDust`, after each
draw (bits of position, velocity, scale, rotation; alpha, colour, gravity, frame, default fields),
density, RNG table and cursor, every sprite (source, destination, origin, rotation sine / cosine,
colour, effects), survivors of each draw, and `GetAlpha` / `GetColor` of every live particle under
two or three lights.

## Negative controls

`controls.py`, `controls/results.json`, `controls.log`: **44 single text edits of the two formal modules
(26 in `OriginalSnowIceEffects`, 18 in `OriginalSnowIceDust`); all 44 elaborate, compile to C, compile
to objects and link into both replays; 43 are then rejected at run time by the native records**
(29 by the prefix replay, 27 by the dust replay). A build failure would be listed as such and is never
counted as a detection; there is none.

Covered: selector bound, inverted selector, a selector for ice, selector tied to audio, Dig's pitch
range, pitch scale, an extra variation draw, pitch drawn by an inaudible or far call, `netMode 2`
playing, every missing sound gate (menu, dedicated, `effectOnly`, `stopDrops`), `variation`, volume
setting, pan width, dust counts, dust types, pause and `netMode 2` dust gates, `enabled` not restored,
the dust loop reading the initial random state, the sound's draw not carried on; ice alpha, update
budget and type dispatch, the four draw margins, both black-cull rules, overlay, origin, light tile,
draw order, draw budget, particles kept outside the rectangle.

The linked mutant executables (about 100 MB each) were deleted after their runs to free 17 GB; their
hashes are in `controls/results.json`, their sources, build logs and run logs remain, and
`controls.py NAME` rebuilds one.

Not detected, 1: `overlay-without-colour` (drop the `color != 0` test before the overlay sprite). It is
equivalent: with colour 0 `DustParticle.drawColors` returns overlay 0 (each channel is
`0 + base - 255` in natural numbers), so the remaining `overlay != 0` test already excludes it.

## Failures kept

- `prefix-replay-first.log`: first replay stopped at `147-False-client … RNG cursor: Lean 6,
  native 7`. Cause: the dust loop of my module read the function's initial random state instead of
  the accumulated one. Fixed in the module; the control `dust-from-first-state` re-creates it.
- `superseded/dust-c7wzghnq-map-queue-exception/` and `dust-capture2-map-queue-exception.log`: first joint capture; every `KillTile`
  threw `NullReferenceException` in `MapUpdateQueue.Add` after the prefix because the fixture left the
  map enabled without a queue. Not used. The fixture now sets `Main.mapEnabled = false`, as the audited
  prefix probe does; the accepted capture has `failure = null` for all 58 calls and the replay asserts it.
- `superseded/dust-_39umira/` (17 scenarios) and `superseded/dust-wzasf6po/` (23 scenarios): earlier
  captures, all passing, replaced by the 32-scenario capture.
- `superseded/controls-first-37-of-42*`: the first control run. 37 of 42 detected; the five
  undetected ones were four real gaps in the scenarios (draw margins, light tile, budget at draw time),
  closed by the nine added scenarios, and one equivalent mutant (below).
- First control run: `link failed` for a mutant, because the mutated file lost its module name. It was
  reported as a build failure, not as a detection; mutated sources now sit in a mirror tree (`--root`).

## Seams and boundaries of the native side

- Method level: the real `WorldGen.KillTile` (whole method), `KillTile_PlaySounds`,
  `KillTile_MakeTileDust`, `SoundEngine.PlaySound`, `LegacySoundPlayer.PlaySound`, `Dust.NewDust`,
  `Dust.UpdateDust`, `Dust.GetAlpha`, `Dust.GetColor`, `Main.DrawDust` run from the private copy.
  Recorders are inserted at method entries / returns and around the `UnifiedRandom.Next` calls of the
  two `KillTile_*` helpers (the recorder calls the real `Next`). No exception is swallowed: a throwing
  call is recorded as `failure` and the replays require `failure = null`.
- Initial resources: an uninitialised `Main` instance, real `Initialize_TileAndNPCData1/2`,
  `Lighting.Initialize`, a 120 × 260 tile array, `Main.mapEnabled = false`.
- Audio (prefix probe): `LegacySoundPlayer` with fixture `SoundEffect` assets; FNA's
  `SoundEffect.CreateInstance` returns an instance whose Volume / Pan / Pitch are plain fields and whose
  Play / Stop are empty. Device output, asset loading and `SoundInstanceGarbageCollector` are not exercised.
  The dust probe has no audio backend (`IsAudioSupported = false`).
- Drawing (dust probe): a recording `SpriteBatch` receives the real `Main.DrawDust` calls;
  `EffectPass.Apply` is a counter (GPU boundary); the light map holds a declared colour.

## Not covered

- Audible output, the native backend's handling of type 2, and whether the Lean app loads
  `Item_48/49/50` — Root.
- `Player.PickTile` on snow and ice (damage, hit cache, `AddDamage` draw), their drops, framing and the
  falling behaviour of neighbouring tiles; only the prefix is here.
- The other tiles of the same sound branches (224 with snow; 163, 164, 200, 541, 736 with ice): their
  dust types were not examined.
- `SoundStyle._random` (see `INTERFACE.md`).
- Dust 51 / 80 with a shader, custom data, `fadeIn > 0` or changed `noLight` flags: not produced by
  `KillTile` and not tested. Lighting is an input (`lightAt`).
- Runtime dispatch, mixed-pool scheduling, full regression, GUI, save / reload and package acceptance
  are Root's and were not run.
