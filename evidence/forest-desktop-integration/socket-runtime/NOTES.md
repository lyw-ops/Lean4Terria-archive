# S01 — lighting runtime wired into Session / Desktop (main A, 2026-11-20)

Module: `Lean4Terria/OriginalLightingRuntime.lean` (+ `Statics.lean`, B's, unchanged). Interface
`.lake/main-b/lighting/INTERFACE.md`.

## What changed

* `OriginalSession.State.sceneClock` (OriginalSceneMetricsClock) is gone; the import too. The engine `_state`
  inside `State.lighting : OriginalLightingRuntime.Runtime` is the only phase counter. `Main.mapDelay` /
  `Main.renderCount` live in `lighting.statics`.
* `State.lightTiles camera draw tileColor` = `lightTilesAt`; `.ok (rt, o)` stores rt and runs
  `mainUpdateSceneMetrics camera` when `o.updateSceneMetrics`; `.error f` sets `State.lightingFault` (fatal:
  `stepWith` and further `lightTiles` return unchanged; Desktop throws, the replay throws).
* `State.drawLighting camera (draw : LightingDraw)`: renderNow passes write `statics.renderCount := 99` around two
  calls that read the previous draw's `Main.tileColor` (`State.tileColor`), then the ordinary pass with this draw's.
* `enterClient`: `lighting.statics.mapDelay := 2`.
* `cameraTeleport` (BlackFadeCameraTeleport): now runs `Lighting.Clear()` (`OriginalLightingEngine.clear`, `_state` kept)
  — the old clock's `clear` was the identity, the real engine clears maps and per-frame lights.
* `stepWith`: at the start `tileGlows.update` (DoUpdate IL_0873) and `stepTimeForVisualEffects` (IL_08cc); after the
  Dust phase `addLightAt` for every `heldItemLights` entry, then `addLight` for every `dustLights` entry
  (gamePaused false, netMode 0).
* Desktop: `lightAt` deleted. A per-draw `DrawLight` snapshot is read right after `drawLighting` from
  `packedColor` / `packedValue` over the engine's `_activeProcessedArea` (outside value read through the same calls);
  every former `lightAt` site reads `scene.light.color x y` (0xRRGGBBAA), rain `packed` and water-dust
  `packedLight` read `scene.light.value x y` (PackedValue, no byte shuffle). A Fault throws an IO error. The snapshot
  exists because several consumers are pure closures (liquid/waterfall renderers, DrawRain, water dust, dust
  draws); the active map cannot change between the draw's LightTiles calls and its rendering.
  Fullbright: tiles keep `actuated` → 0xbcbcbcff, `fullbrightBlock` → white; walls keep `fullbrightWall` → white.
  (The old `lightAt` also whitened walls and NPC tints on fullbright *blocks*; that approximation is gone.)
* Desktop computes `skyFrame` before the lighting (it reads only the clock, header and previous atmosphere).

## Seed policy (`OriginalSession.LightingSeeds`)

Natively three `Guid.NewGuid().GetHashCode()` (scanner `_random`, active map, working map) and the worker-thread
`Main.rand` (TickCount-seeded, scheduling dependent): not reproducible. `start`/`startWithLiquids`/`startArchive`
take `lightingSeeds` explicitly (no default).
* Desktop: three `windHash` (IO.getRandomBytes) values; worker stream seed = `IO.monoMsNow` as Int32.
* Headless / replay: `LightingSeeds.declared` (all 0). Replays compare only the phase counters, never light values.

## Globals: producer or declared value

| field | producer / declared value |
|---|---|
| tileColor | Desktop: `tileColorOfSkies` of `skyFrame.lighting.beforeAtmosphere` (BOUNDARY: during rain/eclipse/blood moon `skyFrame` is a preview colour). renderNow passes: `State.tileColor` (previous draw); a renderNow *scan* before any world draw is a recorded boundary (cannot happen on the first draw: states 0/1) |
| mouseTextColor, discoR/G/B | Desktop `waterfallRenderer` (`Renderer.update` per game update) |
| globalTimeWrappedHourly | Desktop `OriginalItemIcon.globalTimeOfTicks gameTimeTicks` (latest DoUpdate) |
| liquidAlpha | Desktop `liquidRenderer.alpha` (previous draw's `fadeLiquidAlpha`; this draw's fade follows the lighting) |
| decay.waterStyle | Desktop `scene.waterScene.waterStyle` (previous draw's; this draw's is computed after the lighting) |
| frameOf | Desktop `foregroundFrame` (stored frame, frame patch, `terrainFrame`, variant) |
| demonTorch | Session `tileGlows` (`Statics.TileGlows.update` per update). BOUNDARY: starts at `.cctor` 1/dir 1, menu updates before world entry not counted |
| timeForVisualEffects | Session (`Statics.stepTimeForVisualEffects` per update). BOUNDARY: starts at 0, menu updates not counted |
| dayTime, time | `forest.clock` (UpdateTime caller writes it back), header without forest |
| raining | `forest.raining header` (time caller rain), header without forest |
| sundial/moondialCooldown | `timeCaller.phase.sundialCooldown/moondialCooldown`, saved `header.timeFlags` without a time caller |
| gameUpdateCount | `65536 + state.updateCount` (Hooks.OnWorldLoad + DoUpdateInWorld_Inner) |
| netMode, myPlayer | 0, 0 (single player) |
| isCapturing | false (no capture) |
| mapEnabled | true (Main static; no map option in the session) |
| shimmerDarken | BOUNDARY 0 (clearWorld value; `Statics.Shimmer` inputs — monolith state, ZoneShimmer, shader, shimmering — untracked) |
| jellyfishCageMode | BOUNDARY all 0 (`.cctor`; writer `AnimateTiles_CritterCages` has no owner; jars 316–318 wrong) |
| echoMonolith | BOUNDARY false (not in the session's SceneMetrics scan) |
| canSeeInvisibleBlocks | BOUNDARY `some false` (perspective player's flag untracked) |
| localPlayerBlind, decay.nightVision/blind/blackout/headcovered | BOUNDARY false (UpdateBuffs / equipment flags untracked) |
| decay.airLightDecay/solidLightDecay | BOUNDARY 1 (SceneState ctor value; writers not traced) |
| sceneArea | BOUNDARY whole world (MapHelper.sceneArea producer not located; bounds only minimap exports, which have no writer) |

Replay driver (`DeathReplay.lean`, `replayLightingDraw`): declared renderer statics (white sky tile colour,
mouse 255, disco 255/0/0, global time 0, liquidAlpha [1,0…], water style 0, `terrainFrame` framing). Not compared natively.

Also open: `OriginalHeldItemLight.Ambient.demonTorch` in `emitHeldItemLight` is still 0 (B's note: native `.cctor`
1f); it could now read `state.tileGlows.demonTorch` — not changed here (outside S01).

## Regression

* Builds: `lake build Lean4Terria.OriginalDesktop`, `scripts/build-macos.sh` (inside `dev-replay.sh`) and the dev
  replay `.lake/forest-desktop-integration/death-runtime/dev/replay` all succeed.
* Dev regression over `weather-runtime/captures.txt` (log `dev-s01.log`): **80 of 85 pass / boundary-pass**. The five
  non-passing captures are exactly the known ones, with unchanged ticks and texts: death_lava_coins (tick 15 gravestone
  liquid boundary), night_zombie_contact (tick 38, SetSpawnFlagsForChosenTile IL_0319), night_surface_spawn and
  time_dusk (tick 49, SpawnAnNPC IL_462b), luck_contact_bones_long (MISMATCH tick 264 UpdateNPCs cursor 52 vs 55).
  No lighting fault and no phase-counter mismatch in any capture. (85 − 5 known = 80; the "81" of the request
  does not add up with its own list of five.)
* Runtime with real lighting: 10 min 18 s for all 85 (≈7 s per capture; client_pick_ice 9.1 s for 162 ticks).
* Full test: `lake build lean4terria_test` (462 jobs) and `lake exe lean4terria_test` pass (log `full-test-s01.log`).

---

# S02 — item action dispatch: pickaxes and QuickHeal / QuickMana (main A, 2026-11-20)

Module: `Lean4Terria/OriginalPlayerActions.lean` (B's, unchanged). Interface `.lake/main-b/actions/INTERFACE.md`.

## Hit tables

* `State.miningHits` (HitCache) and `State.hammerHits` (HitTile) are gone; `State.hits : OriginalHammerForeground.HitTile`
  is the ONE `Player.hitTile` (tile entries type 1, wall entries type 2). Pickaxes through MiningTools and the hammer
  (OriginalHammerForeground) work on it directly; the hammer's ClearMiningCacheAt/prunes now reach pickaxe entries
  natively (the old cross-table emulation `miningHits.forget/prune` is removed).
* `State.swapHits` is NOT merged: natively it is `Player.hitReplace`, a separate HitTile (block replacement). It stays
  the block-swap owner's HitCache; MiningTools gets it as `hitReplace` through the adapter and returns it the same way;
  the hammer's ClearMiningCacheAt still clears its cell.
* Owners still written against `OriginalMining.HitCache` (copper pick + chest/bank routing, gravestone mining, copper
  axe, the block-swap drop) read `hitCacheOf state.hits` (live tile entries) and write back with `adoptHitCache`
  (dropped → `Clear`, changed → damage/ttl, re-recorded ttl 60 → `SortSlots`, new → `HitObject` + `SortSlots`, oldest
  first; walls untouched). BOUNDARY: the slot order those owners imply is approximated; damage/ttl exact.
* The copper pick's old "prune hammerHits when a hit starts" is kept as `pruneWallHits` (walls only; its tile
  entries are pruned by the legacy owner itself).
* Desktop cracks draw the tile entries of `state.hits` (+ `swapHits` as before).

## Pickaxes (`useSelected` → `State.usePickaxe`)

* `actionOf item = .pickaxe p` and item ≠ 3509 → `OriginalPlayerActions.usePickaxe` (iron 1, gold 3521, nightmare 103).
  Before this change these items did nothing in the session.
* Copper pick 3509 stays on its existing session path: its targets outside the leaf's plain-block scope (chests, banks,
  gravestones, trees, ice/snow of the only two pick captures) need the legacy owners, and no session capture exercises
  copper on the leaf's plain targets, so switching would replace a capture-verified path by one verified only at leaf
  level. Not switched, not tested switched.
* Order: `emitToolSwing` (ItemCheck_StartActualUse sound, as copper) → usePickaxe on the same `itemRandom`. Sounds/dust
  come back inside the shared `tileHitEffects` (no redraw); terrain via `adoptTerrain` with the copper path's
  `reframeAfterRemoval` for removed cells; items, random, hits, hitReplace, frame numbers, poundRelease, timing
  (itemTime stored directly, itemTimeMax untouched) taken from the outcome.
* `outcome.unsupported` (before any change or partway) → nothing accepted; the existing owners are copper-parametrized
  (power 35, 23 frames), so for these pickaxes the update records `combat.npcBoundary` "pickaxe N: …".
* Declared/BOUNDARY: tileTarget = target cell, else cursor tile, else boundary; noBuilding false; notTheBees/noTraps
  false (only tile 137, outside scope); getGoodWorld = header.forTheWorthy; pickSpeed = equipment effects (1 before the
  first update); Nightmare swing dust (8 draws) not modelled → live Nightmare swing is a boundary;
  cursorItemIconEnabled not consumed (as copper).

## QuickHeal / QuickMana (`updatePlayer` → `State.quickKeys`)

* State: `releaseQuickHeal`/`releaseQuickMana` (Player..ctor does not write them: false), `potionDelay`/
  `manaPotionDelay` (0), per-update `quickSoundRequests`/`quickSounds`.
* IL_0a7a..0aa8 delay countdown before the dead branch; IL_0d87 gates after the dead branch, before the session's
  resetEffects/Select/dropItemCheck (health flags still the previous UpdateBuffs'); UpdateBuffs IL_3f89 mirror of a
  live buff 21 into potionDelay (t − 1).
* The two gates run as two `quickKeys` calls (one key's control each, independent latches). A call whose first
  effect is the use sound and the window has audio: the pitch `Next(-6,7)` (LegacySoundPlayer type 2, styles 2/3) is
  drawn first and the call re-evaluated from the stream after it (the leaf draws nothing before its sound); one
  SoundStyle sample (`pendingStyleSamples`). Text via the session's CombatText channel (`playerTextRng`/
  `acceptTextRng`). Achievement effect → boundary. Other sound styles/volume/pitch → boundary.
* Player assembly: health, statManaMax2, delays, inventory 0–57 + cursor slot 58, Void Vault as bank4, manaHeat, body.
  BOUNDARY: pStone false, pending false, CC flags/manaSick from live buffs (a buff that ran out last update is missed).
* Desktop: `controlQuickHeal/controlQuickMana` = bridge bits 22/23 (H/B presses). OPEN: native/desktop.c has no
  Item_2/Item_3 voice (its backend raises an error for them), so the resolved `quickSounds` are not submitted.
* Replay: `controlQuickHeal/Mana := held "QuickHeal"/"QuickMana"`; no current capture declares them.

## S02 results

* Builds: `lake build Lean4Terria.OriginalSession/OriginalDesktop`, `scripts/build-macos.sh` (inside dev-replay.sh), dev replay.
* Dev regression (`dev-s02.log`): **80 of 85**, the same five known non-passing captures with unchanged ticks/texts
  (death_lava_coins t15, night_zombie_contact t38, night_surface_spawn t49, time_dusk t49, luck_contact_bones_long
  t264 cursor 52 vs 55). 10 min 15 s.
* Full test (`full-test-s02.log`): `lean4terria_test` build (484 jobs) + run pass; `tests-player` build + run:
  12 checks passed.
* No session-level native evidence yet for the new pickaxes or the quick keys (no capture holds iron/gold/nightmare
  pickaxes or declares QuickHeal/QuickMana); their correctness rests on B's leaf corpora through the same entries.

---

# S05 — player armor / hair / body layers (main A, 2026-11-20) + S02 open item (potion voices)

Module: `Lean4Terria/OriginalPlayerDrawRuntime.lean` (B's, unchanged). Interface `.lake/main-b/playerdraw/INTERFACE.md`.

## Desktop (`OriginalDesktop.lean`)

* `drawPlayer` (living player) first runs `drawArmorLayers`: `OriginalPlayerDrawRuntime.drawArmor (context
  scene.state.lighting screenPosition eyelid) equipment player drawPosition 0` and renders `leggings ++ torso ++ head`
  in `DrawDataCache` order with `posedSpriteRegion` (texture → loaded asset, source rect, colour, rotation, origin,
  scale, FlipHorizontally as mirror), premultiplied alpha like the corpse.
* drawPosition = `position + (0, gfxOffY)` and shadow 0: `LegacyPlayerRenderer.DrawPlayerFull` IL_0876..08d5 (IL dumped
  with B's FieldScan tool, `.lake/main-b/lighting/il/scan-f8tx81ix/il/`); invisibility (buff 10) skips the draw
  (IL_08b2); stoned (156) is `DrawPlayerStoned` → fallback.
* `eyelidTexture` = the size of `Player_{skin}_15` as the native loader actually loaded it: new native query
  `terria_original_loaded_texture_size` (`native/desktop.c`, B-ZONE playerdraw-texture-size: `original_texture(name)`'s
  width/height, 0 when not loaded → `none`).
* Fallback (the old simplified route) with a recorded boundary (`Scene.playerDrawBoundary`, printed to stderr when it
  changes) for: leaf `OutOfScope`; armor dye in dye slots 0–2; any accessory in armor slots 3–9 / 13–19 (their draw
  slots face/front/hand/shoe/coat are not mapped); stoned; shimmering (353); a layer without/with an invalid source
  rect, a vertical flip, a shader other than 0 (hair 1000/1001 = undyed hair packing), a texture that did not load, or
  a source rect outside the loaded texture. Every layer is validated before any is drawn.
* Declared/BOUNDARY: pose = existing frame animation (bodyFrame row 0, legFrame row `walking`), positions/rotations 0;
  `eyeFrameToShow` 0 (no blink); `immuneAlpha` 0 — while the immune blink would show, the draw still uses the layers
  and records "drawn with immuneAlpha 0"; buff visual flags from a declared buff-id list (20, 70, 69, 24, 39, 323, 44,
  324, 67, 153, 197, 119, 120, 195, 196, 48, 103, 320) → leaf OutOfScope → fallback; no hair/skin dye (not in the
  character model).
* Unchanged on the existing path: dead player (corpse), held items / tool swing, no mounts / arms / afterimage
  (the session has none of them).
* Visual check: one private run of the built app on the seed-42 world (in-app frame capture, no input): the player is
  drawn by the layers, lit by the S01 runtime, no boundary logged.

## Potion voices (S02 open item)

* `native/desktop.c` (B-ZONE quick-potion-voices): `Item_2` / `Item_3` loaded from the original `Sounds/` like the other
  item sounds; `terria_original_tile_hit_sound` plays type 2 style 2/3 (variation 0) with `replace_original_voice`
  (LegacySoundPlayer stops the previous instance of styles 2/3, IL_0590..05dd).
* Desktop submits `state.quickSounds` after the update (B-ZONE actions-quick-sounds).

## S05 results

* Builds: `lake build Lean4Terria.OriginalDesktop`, `scripts/build-macos.sh` (inside dev-replay.sh; native/desktop.c compiled
  without warnings), dev replay.
* Dev regression (`dev-s05.log`, run with the coordinator's parallel OriginalCombat/OriginalForest/OriginalForestSpawn edits
  in the build): **82 of 85**. Not passing: death_lava_coins (tick 15, unchanged), night_zombie_contact (now
  "SpawnAnNPC: Main.halloween unknown"), luck_cave_scan (tick 65, `OriginalForestSpawn.Stop.unsupported "Spawner::SpawnAnNPC:
  Main.halloween unknown (no season from the caller)"`). night_surface_spawn, time_dusk and luck_contact_bones_long now pass.
  luck_cave_scan's new stop comes from the new IL_45d5 underground branch in OriginalForestSpawn.lean:1069 (`w.night`
  required), i.e. the coordinator's spawner change; S05 touched no Session/Forest code and the replay does not link the
  Desktop drawing.
* Full test (`full-test-s05.log`): `lean4terria_test` (496 jobs) build + run pass; `tests-player` 12 checks passed.

---

# S03 — unified projectile pool + bow (main A, 2026-11-20)

Modules: `Lean4Terria/OriginalProjectiles.lean`, `OriginalPlayerActions.useBow` (B's, unchanged). Interface
`.lake/main-b/projectiles/INTERFACE.md`.

## Pool (`OriginalCombat.lean`)

* `Combat.State.projectiles : OriginalProjectiles.Pool Projectile` replaces the old `Array Projectile`. Every session
  kind (stab, Guide arrow, gravestone, and the new `woodenArrow`) lives as `.other (Projectile.info p) p`
  (`active`, `netImportant` false, `timeLeft`). `projectileAt` / `setProjectile` / `projectileList` access it.
* `NewProjectile` = `State.newProjectile`: `OriginalPlayerArrows.allocate` (first inactive slot, else
  `FindOldestProjectile`; 1000 when all netImportant) + `Pool.newProjectile` (key and `slotGenerations` ++, never
  reset). The old behaviour that `SetDefaults` keeps `Projectile.direction` (`reuseSlot`, Guide arrow) is kept by
  reading the slot's previous occupant first; a previous `unowned` occupant → `projectileBoundary`.
  Differences to the old array: a full pool now takes the oldest slot instead of dropping the spawn (not reached by
  any capture).
* `projectileBoundary` (new): unowned reuse, an unresolved wooden-arrow strike sound on a client.

## One loop (`OriginalSession.advanceProjectiles`)

* `Main.UpdateProjectiles` = ONE `Pool.update` over slots 0..999 ascending. Every slot is `.other`; its
  `World.updateOther` callback is `advanceProjectileSlot` on the whole session (the former loop body: gravestone landing
  through the session — terrain, items, Dig sound, collision draw — else `OriginalCombat.advanceProjectile`), with the
  `UpdateProjectiles` stream threaded through `combat.projectileRandom`. A text boundary makes later slots no-ops (as the
  old `return`). After the loop: `Event.unowned` or `projectileBoundary` → `combat.npcBoundary`.
* Design choice: B's pool steps `.woodenArrow` entries itself with its own threaded dust pool and CombatText state,
  which would diverge from the session's when a Guide arrow / stab acts in the same loop (both write
  `combat.guideDust` / `combat.texts`). The launched arrow is therefore re-entered in its slot (same slot and generation)
  as `OriginalCombat.Projectile.woodenArrow` and stepped in the callback by the same `OriginalPlayerArrows.step` with the
  session's NPC targets, dust pool and text channel; its hit is applied like the Guide arrow's (credited to the player,
  `recordNpcStrike … true`, loot boundary, gore, `applyHit`, drops). `World.targets/applyHit` are unused.
* Shooter: `rangedCrit` from the equipment effects (4 before the first update), `luck` = `state.luck`.

## Bow (`useSelected` → `State.useBowItem`)

* `actionOf = .bow b` → `OriginalPlayerActions.useBow` on the UpdatePlayers stream (`itemRandom`) with the session pool
  (myPlayer 0); a prefixed bow through `bowFor` (a rejected prefix that would re-roll → boundary).
* `releaseUseItem` = the latch the previous ItemCheck left (captured in `updateSelectedItem` before its own override);
  timing, direction, itemRotation, lastItemUseAttemptSuccess, `revolverCritChanceBonus` (new State field, ctor 0) and
  the consumed ammo slot written back.
* Boundaries (`combat.npcBoundary`): `unsupportedSpawn` (Flaming Arrow; slot still allocated as `unowned`), no
  camera/cursor, audible use sound (Item5: its `Main.rand` pitch sample falls between the leaf's draws; the window has no
  Item_5 voice). Declared: reuseDelay 0, pendingItemReuse/channel false, attackCD 0, ammo flags false (no producers).
* Desktop draws the player's Wooden Arrows with the Guide arrow's `Projectile_1` geometry.
* Sanity run (headless, seed-42, interpreted driver in the scratchpad): first press does nothing (new Player's
  `releaseUseItem` false), the next press shoots, ammo 5 → 4, arrow in slot 0 generation 1 flies 7 ticks and ends on a tile.

## S03 results

* Builds: `lake build` Combat/Session/Desktop, `scripts/build-macos.sh` (inside dev-replay.sh), dev replay (03:36).
* Regression over `g02-runtime/captures-2.txt` (`dev-s03.log`, 03:46): **84 of 85**; only death_lava_coins (tick 15
  gravestone-liquid boundary) as in the baseline. The death_* gravestone, Guide-arrow, stab and style_* captures pass
  unchanged through the one Pool.update loop: no field differed, so no conflict with the pool's native order was found.
* Full test (`full-test-s03.log`, 10:5x, sources unchanged since 03:35): `lean4terria_test` (496 jobs) build + run pass;
  `tests-player` 12 checks passed.
* Note: the run was interrupted by an API rate limit between the regression and the full test; around 10:50 the repo's
  `.lake` symlink had been renamed to `.lake 2` (iCloud); `.lake -> .lake.nosync` was recreated (also by the coordinator)
  before any further build. `.lake 2` (a duplicate symlink) was left in place, not deleted.

---

# S04 — WeaponStats into the held items and damage (main A, 2026-11-20)

* `OriginalSession.State.heldWeaponNumbers stack` (B-ZONE weapons-numbers): item instance = `OriginalPlayerActions.weaponItem
  type prefixByte` (SetDefaults + Item.Prefix with the inventory's prefix byte from the player file);
  `weaponNumbers (Stats.ofEffects equipmentEffects) item`.
* Rejected prefix: natively `Item.Prefix` re-rolls when the player file is loaded (`Player.LoadPlayer` at the character
  list), drawing from the menu thread's global `Main.rand` — not UpdatePlayers, not a world stream; its state there is
  process history the session does not have. The session therefore never re-rolls: a prefix whose realisation would
  draw (the returned rng differs) is a boundary (`npcBoundary` "weapon numbers: … rejected at load"). The bow (S03) does
  the same through `bowFor`.
* Melee (B-ZONE weapons-melee, weapons-use-crit, weapons-stab-crit): for the starter weapons (3507, 24) the leaf gets
  `damage := weaponDamage` with `meleeDamage` 1 (its own `(int)(d * meleeDamage + 5e-6f)` then returns `d`),
  `knockBack := weaponKnockback` with multiplier 1, and `meleeCrit := weaponCrit` (also stored as `Combat.stabCrit`
  for the stab's `CritChance`, previously the constant 4). For the plain starter items these are 5/4/4.0 and 7/4/5.0,
  bit-identical to the old constants (checked: `Item.base 3507/24` vs `copperShortsword/woodenSword`).
* Stats: `Stats.ofEffects` only (melee/ranged/magic/minion damage, the three crits). Buff/glove/stealth fields keep their
  ResetEffects values; a live buff from the declared list `weaponStatBuffs` (7, 16, 25, 26, 29, 114, 115, 117, 206, 207)
  is a boundary.
* LIMIT (Root note): magic/ranged crit from equipment (effects-minion-crit) is a coverage hole of the equipment leaf. It is
  NOT treated as verified: magic crit has no consumer; ranged crit reaches the bow's arrows (S03 `Shooter.rangedCrit`,
  `BowUse.Frame.stats`) and, when it differs from 4, is listed in `equipmentBoundaries` as "not covered natively".
  `equipmentBoundaries` no longer lists melee/ranged damage or melee crit as unconsumed.

## S04 results

* Builds: Session/Combat, `scripts/build-macos.sh` (inside dev-replay.sh), dev replay.
* Regression `g02-runtime/captures-2.txt` (`dev-s04.log`): **84 of 85**, only death_lava_coins (tick 15). The melee captures
  death_contact_swing, style_melee_bones, style_swing_air, night_zombie_melee, night_eye_melee, luck_melee_slime,
  luck_melee_slimes all pass exactly: weaponNumbers agrees with them (no differing field).
* Full test (`full-test-s04.log`): `lean4terria_test` (496 jobs) build + run pass; `tests-player` 12 checks passed.
