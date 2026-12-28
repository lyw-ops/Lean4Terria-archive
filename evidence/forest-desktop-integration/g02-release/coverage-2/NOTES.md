# G02 coverage-2: closing the caller-negative holes of the frozen G02 package

Claude subagent of main A2, 2026-11-20/21. No Lean source was touched, nothing was built with lake, nothing was committed.
Frozen build `pickup-dust-client/g02-frozen-build` and the frozen replay `g02-release/replay/client-replay` were used unedited.
The original `g02-release/negatives.py` is unchanged.

**Result: caller negatives run 3: 11 / 13 detected, 0 build failures** (run 2: 9 / 13). The 2 survivors are
`s01-render-now-count-98` and `s03-reuse-slot-direction-dropped`. Both are argued EQUIVALENT below: inside the frozen
closure, no output can observe them.

## New scenarios (appended block at the end of `.lake/original-player-death-client/timeline.py`)

Before the edit, timeline.py had sha `33949c72…` and is copied to `timeline.py.before-coverage-2`. The new block is
headed `# ---- G02 coverage-2` and sits before `if __name__`. No existing scenario changed.

| scenario | what | capture dir (`.lake/original-player-death-client/`) | du -sk |
|---|---|---|---|
| `g02_cavern_spawn` | `g02_cavern(..., (2050, 880), 600)`: an idle immune player in the luck_surface dirt box, cavern layer (rockLayer 419) | `run-g02_cavern_spawn-og6h1i7b` | 251520 |
| `g02_cavern_spawn_chest` | the same at (2350, 880): Old Shaking Chest 685 birth at update 38 (simulated), then the cavern monster at 373 | `run-g02_cavern_spawn_chest-2cv2i15o` | 255000 |
| `g02_prefixed_stab` | Copper Shortsword stabs into the Angry Bones on the player (BONES_ON_PLAYER), a press every other update, 240 updates, five accessories with prefix 68 Lucky (+4 crit each), so GetWeaponCrit = 24 | `run-g02_prefixed_stab-nsr0xrv2` | 186136 |

Each capture was made with `python3 timeline.py <scenario> --audio` from inside the capture dir (logs:
`capture-g02_*.log`). They are "dated" in the same sense as the dated recaptures. The recaptures did not fix the
calendar: the current `TextFixture.cs` writes `nowTicks` / `halloween` / `xMas` into the textFixture event, and the
replay reads them. In all three, `halloween` is False (Nov 20 is outside Oct 10 – Nov 1).

Most of each du is the per-run `host/` copy (about 65 MB), which Root's host cleanup removes later. No `world.wld` or
evidence file was deleted.

### Why the stab hole is closed with accessory crit, not a prefixed shortsword
The frozen session has exactly one stab weapon: `OriginalStarterMelee.weaponOf?` maps 3507 Copper Shortsword to a stab
and 24 Wooden Sword to a swing. A prefixed shortsword cannot be declared, because the frozen replay builds inventory
stacks with `Stack.ofItem` (`death-runtime/DeathReplay.lean` `stackOf`/`setSlot`), so the prefix byte is always 0.
`GetWeaponCrit` is `item.crit + player.meleeCrit`, so `meleeCrit` from equipment changes it equally:

- The fixture's `armor` rows go through `Item.Prefix` in `TextFixture.cs` (refused or changed prefixes throw).
- The replay declares the same rows (`Slot.ofItem item prefix`).
- `OriginalPlayerEquipment.grantPrefix` 68 adds `crit 4`.
- `Stats.ofEffects` feeds `heldWeaponNumbers`, then `meleeCrit`, then `stabCrit`.

The mutant stores 4, so any stab roll `Next(1,101)` in 5..24 flips.

## Frozen replay (unedited frozen executable)

The full run is `client-replay-20261120-234435-38222/` (log `coverage-2/replays-frozen-coverage-2.log`, list
`coverage-2/captures-coverage-2.txt`): 85 old captures plus the 3 new ones. **87 / 88 exit 0.** The one other is
`death_lava_coins` at tick 15, the same declared gravestone-liquid boundary as in RELEASE.

- `g02_cavern_spawn`: BOUNDARY-AFTER-COMPARE, "37 complete updates; update 38: spawner stream and births [496] equal,
  then: NPC 496 … has no opening update". The cavern monster birth (Giant Shelly 496 = `cavernMonsterType[1, b]` of
  worldID 75846583) and the SpawnNPC stream were compared.
- `g02_cavern_spawn_chest`: BOUNDARY-AFTER-COMPARE: 372 complete updates (including the simulated 685 actor), then
  births [496] equal at update 373.
- `g02_prefixed_stab`: PASS, 240 ticks. The original has 4 stab strikes on the Angry Bones: life 80→79 (t3), →78
  (t18), →76 (t101, crit text "2"), →75 (t213). The replay compares text slots, NPC life and the streams every tick.

Earlier single runs are kept as evidence:
- `client-replay-20261120-233603-29011`: stab, PASS.
- `client-replay-20261120-233950-32095`: the 4 search candidates. The (2150, 700) candidate stopped on a
  ZoneGlowshroom off-flag; the others gave BOUNDARY-AFTER-COMPARE.
- `client-replay-20261120-233934-31985` holds only `binary-receipt.json`. It came from an invocation whose zsh
  argument list did not split. Removing it was refused by the permission classifier, so it is left in place.

## Caller negatives run 3

The script is `coverage-2/negatives.py`: a copy of `negatives.py` with three changes only.
- The `__file__` assertion now expects `coverage-2/`, and OUT goes under `coverage-2/` (default
  `caller-negatives-run-3`). REPLAY, TRACES and frozen-only setups are unchanged, and the asserts are kept.
- `g02-world-id-zero` gets the scenarios `g02_cavern_spawn-` and `g02_cavern_spawn_chest-` appended.
- `s04-stab-crit-not-stored` gets `g02_prefixed_stab-` appended.

Invocation: `python3 .../coverage-2/negatives.py g02-frozen-build replay caller-negatives-run-3
client-replay-20261120-234435-38222`. Log `coverage-2/negatives-run-3.log`; results
`coverage-2/caller-negatives-run-3/results.json`. 1389 frozen files were verified unchanged before and after every case.

| case | run 3 | first difference |
|---|---|---|
| g02-underground-flag-inverted | detected | MISMATCH t65 SpawnNPC cursor/stream (luck_cave_scan) |
| **g02-world-id-zero** | **detected** (was survivor) | MISMATCH t38 births: Lean [501], original [496] (g02_cavern_spawn; the two old captures still pass). On the chest capture the same mutant gives MISMATCH t373 Lean [506] vs [496] (`extra-world-id-zero-on-chest.log`) |
| g02-offensive-to-tim-undecided | detected | Stop.unsupported t65 (luck_cave_scan) |
| g02-door-open-pitch-not-drawn | detected | MISMATCH t264 UpdateNPCs cursor 54/55 |
| s01-enter-map-delay-3 | detected | MISMATCH t1 Main.mapDelay |
| s01-render-now-count-98 | survived, EQUIVALENT | PASS (death_contact, weather_dry) |
| s02-hit-cache-damage-lost | detected | MISMATCH t23 tile active |
| s03-projectile-stream-not-threaded | detected | MISMATCH t3 UpdateProjectiles cursor |
| s03-reuse-slot-direction-dropped | survived, EQUIVALENT | PASS (death_respawn, death_contact, style_melee_bones) |
| s04-melee-damage-plus-one | detected | MISMATCH t3 text "5"/"4" (luck_melee_slime) |
| s04-melee-knockback-zero | detected | MISMATCH t3 NPC velocity |
| s04-melee-crit-always | detected | MISMATCH t3 crit text |
| **s04-stab-crit-not-stored** | **detected** (was survivor) | MISMATCH t101 text slot 0: Lean "1" no crit, original "2" crit (g02_prefixed_stab; the two old captures still pass) |

## s01-render-now-count-98: EQUIVALENT (unobservable in the frozen closure)

The edit changes the renderNow marker in `OriginalSession.State.drawLighting` (frozen source line 1823). The code is
`marked (pass (pass (marked state)))`, then the ordinary `lightTiles` pass.

1. **No Lean reader.** `MainStatics.renderCount` is only ever written:
   - `OriginalLightingEngine.processArea` (lines 297–314) assigns it a constant in every `_state` branch 0..3 (3, 3, 0, 1, 2). Any other state throws `Fault.lightingPassIndex`.
   - `exportToMiniMap` (line 207) does not read it.
   - `OriginalLightingRuntime.lightTiles`/`create` pass it through.
   - Session line 834 initialises it to 0. No other module reads `statics.renderCount`, including OriginalDesktop.
     The other `renderCount` in `OriginalDesktopLiquid` is the liquid renderer's own field.
2. **Always overwritten before the only comparison.** The replay compares `Main.renderCount` only in `compareLight`
   (`DeathReplay.lean` line 510). That compare is called only right after `drawLit` (lines 917/922 and 1215/1219).
   `drawLit` throws on any `lightingFault` (line 485) before any compare. Without a fault, the ordinary pass after the
   second `marked` always runs `processArea`, which overwrites renderCount with a constant that does not depend on
   98 or 99. With a fault, the replay stops with the fault text, and that text does not contain renderCount.
3. **Vanilla agrees on observability.** IL is in `coverage-2/il/`, with all references from
   `tools/field_refs.py` in `il/renderCount-refs.txt`.
   - DoDraw stores 99 at IL_0399/IL_03b4. It reads the value into local 1 at IL_03b9. Local 1 is used only at
     IL_1c49/IL_1c5f to choose `TimeLogger.TotalDrawRenderNow` or `TotalDrawByRenderCount[local1]`, which is timing
     only.
   - `RenderToTargets`, called at IL_03c7 while `renderNow` is still true, short-circuits on `renderNow` before
     reading `renderCount`.
   - The next writer is `LightingEngine.ProcessArea` at IL_0eac.
   - `LegacyLighting` and `TimeLogger.ABTest` are not on the new-lighting path.
   Neither the session nor the capture models TimeLogger, so no capture can detect the edit.

## s03-reuse-slot-direction-dropped: EQUIVALENT in the frozen closure (no capture made)

The edit changes `State.newProjectile` (OriginalCombat line 271): a Guide arrow placed into a reused `.other` slot
keeps its spawn default `direction` 1 instead of the previous occupant's direction (`reuseSlot`, line 143).
Within the frozen closure, that inherited value can never reach an output:

- **The arrow's first step overwrites it.** `OriginalForestGuideArrow.step` (lines 200–222) first stores
  `oldDirection := arrow.direction` (line 207). `oldDirection` has no reader anywhere in the frozen sources. Then it
  calls `changeDirection`, which sets the direction from the velocity sign (line 142), on both paths: collided, line
  214 (`kill`, no hit), and normal, line 215. That happens before `firstTarget`/`hitNpc`. `hitNpc` (line 168) is the
  only reader of `arrow.direction`, and its `Hit.direction` comes from it.
- **The early returns do not read it.** The `!withinWorld` return and the text-boundary return do not read direction.
- **No other place reads it.**
  - `OriginalForestGuideArrow.draw` ignores direction: `flipX false`, constant `spriteDirection`.
  - OriginalDesktop `drawGuideArrows` uses only `draw`.
  - `Projectile.direction` (Combat line 122) is read only by `reuseSlot`, which passes it into another Guide arrow's
    direction. That arrow's first step overwrites it again by the same argument.
  - The replay compares no projectile fields: only the projectile stream, sounds, strikes, texts, NPCs and dust.
- **Vanilla, for reference.** In `Projectile.Update` (`il/Projectile.Update.il`), `direction` is read at IL_11b8
  only to store `oldDirection` (net sync). The `AutomaticallyChangesDirection` block (IL_11c9..11ee) then rewrites it,
  after AI() (IL_0482) and before Damage() (IL_1513). `AI_001` reads direction only to set `spriteDirection` in
  type-specific branches (`il/Projectile.AI_001.il` lines 636 … 2841). Whether one of those branches is the Guide
  arrow's (type 1) was not verified. Even if it were, the Lean model has no spriteDirection state for type 1 to
  compare.

So a Guide-arrow capture (Guide 22 shooting into a slot freed by stab projectiles) would pass under the mutant too.
None was made. Root can declare the case EQUIVALENT, or, if the model later reads arrow direction before
`changeDirection` (e.g. a type-1 spriteDirection), revisit it with such a capture.

## Search for the cavern capture (`coverage-2/search/`)

The underground spawner is deterministic per position (SpawnNPC stream seed 42), so positions were searched.
`tools/capture_variant.py` runs one capture the same way timeline's `__main__` does; `tools/cavern_batch.py` runs 6 in
parallel. 13 trials of 600–900 updates were run. Results are in `search/summary.jsonl` and the `search/*.log` files.

- First births included wall creepers 164/165 (spider cave), bats 49, mice 300, ice 184 and others.
- (2150, 700) stopped on ZoneGlowshroom.
- (1950, 880) and (2450, 880) crashed in vanilla `Gore.Update` (unloaded gore asset).
- Candidates (first non-simulated birth in 494..506) were (2050, 880), (2150, 880), (2350, 880) and (2150, 700).

`tools/cavern_types.py` computes `NPC.SetWorldSpecificMonstersByWorldID` in Python. For worldID 75846583 (read from
the header of `post-skeletron.wld`) it gives [[501, 502, 505], [496, 496, 496]]. For worldID 0 it gives
[[496, 497, 497], [501, 506, 500]], which differs at every (a, b). The mutant runs confirmed this.

All 7 search run dirs were removed after use. For each one, scenario.json, input-integrity.json and a
`deleted-manifest.json` (path, size, sha256) are kept in `search/<run>/`. Apparent size freed: 1,776,512,229 bytes.
Rebuild: `capture_variant.py cavern X Y TICKS`. The two chosen positions were recaptured with timeline.py, with
identical births.

## Infrastructure note: host template restored

The first capture attempts failed: Root's `clean_host_buildr.py` had deleted the capture host template
`.lake/original-forest-spawn/1.4.5.8/probe/host` at 2026-11-20 21:39. I rebuilt it with that leaf's
`tools/setup_host.sh .lake/original-forest-spawn/1.4.5.8/probe`. All 8 files are sha256-equal to
`probe/host.deleted-manifest.json`. The two runs that failed before the rebuild are recorded in `failed-runs/`
(scenario + reason; the empty run dirs were removed).

## Disk

- `coverage-2/`: du -sk 1,895,288 at the end. Of that, `caller-negatives-run-3/` is 1,890,604: 13 mutant dirs, each
  about 150 MB, mostly the linked mutant `replay` executable and .o/.c/.olean files. These are rebuildable with
  `ONLY=<case> coverage-2/negatives.py`; run 2's cleanup deleted the same kind of products.
- New capture dirs: 251,520 / 255,000 / 186,136 KiB.
- New replay dir `client-replay-20261120-234435-38222`: 156,336 KiB.

Nothing of run 3 was deleted. Root can apply the usual control-product cleanup: keep `results.json`, logs, `src/`,
`Replay.rsp` and setup JSONs; delete the .o/.c/.olean files and mutant executables after writing a manifest.

## Files
- `coverage-2/NOTES.md` (this file), `negatives.py`, `negatives-run-3.log`, `caller-negatives-run-3/`,
  `replays-frozen-coverage-2.log`, `captures-coverage-2.txt`, `extra-world-id-zero-on-chest.log`.
- `coverage-2/tools/`: `capture_variant.py`, `cavern_batch.py`, `cavern_types.py`, `field_refs.py`,
  `remove_search_runs.py`.
- `coverage-2/il/`: `Main.DoDraw.il`, `Main.RenderToTargets.il`, `renderCount-refs.txt`, `Projectile.Update.il`,
  `Projectile.AI_001.il`.
- `coverage-2/search/`, `coverage-2/failed-runs/`, `coverage-2/timeline.py.before-coverage-2`.
