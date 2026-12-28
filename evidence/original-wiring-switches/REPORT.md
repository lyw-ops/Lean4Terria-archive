# OriginalWiringSwitches — report (desktop Terraria 1.4.5.8 Classic, single player)

New files only:
- `Lean4Terria/OriginalWiringSwitches.lean`;
- `Lean4Terria/OriginalWiringSwitches/Tables.lean`, generated from the native capture;
- this private directory.

No shared source, lakefile, Main, Tests or native file was touched. The shared Lake was not run, and nothing was committed.

## 1. Result

| Check | Result |
|---|---|
| Native comparison | 7 circuits, every switch pressed at least twice: **17/17 presses, 1965 native events** identical (`replay/replay-final.log`) |
| Native repeatability | two complete captures of the final fixture give identical `results`, sha256 `8b82edeb…be62` |
| Installed binaries | Terraria.exe `d52c7ea7…03e0`, TerrariaServer.exe, FNA.dll: unchanged before and after every capture |
| Tables | `Tables.lean` regenerated from the final capture is byte-identical |
| Negative controls | **15/15 detected** in round 4 (`controls-r4/results.json`); earlier rounds kept, see §4 |

### Compared on every press

Nothing is injected after the scenario start: the terrain and `Main.rand` are carried by Lean across all presses. The
starting `Main.rand` is checked against `UnifiedRandom.seed`.

For each press, these are compared:
- **Ordered events:**
  - `HitSwitch`;
  - the Mech sound request, plus its resolved volume, pan and pitch bits, or silence;
  - `TripWire` and each `HitWire` (colour and number of start cells);
  - **every `HitWireSingle` visit** (582);
  - `ActuateForced`, `ReActive`, `DeActive` (60, including refusals);
  - `SquareTileFrame` (106) and **every `TileFrame` entry** (959);
  - `AddWater`.
- **RNG:** the complete table plus `inext` after the press.
- **Every box cell:** active, type, `inActive`, actuator, wire bits, wall, liquid, half and slope. FrameX/frameY are
  compared for frame-important tiles: switch, lever, chest.

## 2. Native host

- **Host.** `native/capture.py` runs in a sandbox-exec write jail with a private HOME, with the real save folders
  unreadable. It copies `Terraria.exe` physically and checks its sha, then patches the copy with `WiringPatch.cs`,
  which adds record-only entry hooks:
  - `Wiring.HitSwitch`, `TripWire`, `HitWire`, `HitWireSingle`, `ActuateForced`, `Actuate`, `ReActive`, `DeActive`,
    `SkipWire`;
  - `WorldGen.SquareTileFrame`, `TileFrame`, `KillTile`;
  - `Liquid.AddWater`;
  - `SoundEngine.PlaySound(int…)`, entry and return.
- **Audio seam.** The FNA seam records volume, pan and pitch. `SoundEffectInstance.State` returns `Stopped`, which
  models the previous Mech instance having finished between presses. The `Sound.mechPlaying` input covers the
  opposite case.
- **Probe.** `WiringProbe.cs` calls `Wiring.Initialize`, then the real `Wiring.HitSwitch` on an in-memory 200×200
  world (worldSurface 60).
- **Scenarios** (`native/scenarios.py`):
  1. `single_red_row`: a single colour, with a branch and an inactive block re-activating.
  2. `crossing_red_blue`: red and blue cross. The block on both colours is toggled twice per round, and a green-only
     block is never reached.
  3. `red_loop`: a ring reached from two sides, a T-junction, and a 2-wide band (`_toProcess` dedup).
  4. `lever_skips`:
     - a 2×2 lever with every cell wired, one cell carrying two colours;
     - refusals: Lihzahrd brick below the surface, and a block under a chest (`PreventsActuationUnder` / `CanKillTile`).
  5. `edge_four_colours_far`:
     - all four colours from one lever; red reaches x = 0, and cells with x < 2 are never entered;
     - another switch and another lever on the blue wire are visited but not toggled;
     - a re-frame at x = 5 next to a lever stays inside `TileFrame`'s bound;
     - the camera is 3000 px away, so the sound is silent and draws nothing.
  6. `junctions_square`: a switch with wired neighbours on all four sides (start count 4), a side entry into a vertical
     line (neighbour order), and a fully wired 3×3 square with an actuated centre (count 3).
  7. `start_cluster`: the switch and its upper neighbour both have four wired neighbours. The neighbour's count reaches 0,
     and only start count 4 keeps the switch from being queued a second time. A Python BFS model was used beforehand to
     check that this fixture separates start count 4 from 3. The first version of scenario 7 (switch with 3 wired
     neighbours) did not, so control round 3 kept `start-count-3` as a survivor.

## 3. Vanilla behaviour confirmed

- **Order.** `HitSwitch` toggles the frame, then plays the sound, then calls `TripWire`. For a lever, its own
  `TileFrame(top-left)` comes before the sound. `TripWire` scans colours in the order red, blue, green, yellow; for
  each colour, the start cells are the rectangle's wired cells, column by column.
- **`HitWire`.** It is a FIFO BFS.
  - Start cells go into the skip set and are never hit.
  - The `_toProcess` count is 4 for start cells and 3 for newly queued cells. Each arrival from another side
    decrements the count, and the cell is removed at 0.
  - Neighbour order is down (y+1), up, right, left. Cells within 2 of the world edge are not entered.
  - The skip set and counts are cleared after each colour, so a cell on two colours is hit once per colour.
- **`HitWireSingle`.** For tiles without a branch of their own, it only does `if actuator: ActuateForced`.
- **`DeActive`.** It refuses when:
  - the tile is not solid (`tileSolid && !NotReallySolid`), or is one of 314 / 379 / 386–389 / 476;
  - it is Lihzahrd brick below the surface before Plantera;
  - the tile above has `PreventsActuationUnder`, or `CanKillTile` is false.

  Otherwise `ReActive` and `DeActive` set `inActive`, then call `SquareTileFrame(x, y, false)`, i.e. 9 `TileFrame`
  calls with no re-roll and no random draw.
- **Mech sound (type 28).** It uses the common positional prefix and does not scale with ambient volume. When audible,
  and when the previous instance has stopped, it draws one `Next(-10, 11)` for pitch. Pressing a switch is the only
  `Main.rand` draw in scope.
- **Excluded as unsupported:**
  - **Dirt** (`TileID.Sets.Dirt`). In `TileFrameCosmetic` it re-frames dirt-merging neighbours recursively. The first
    run of the original fixture had dirt under gray brick and showed 3 extra `TileFrame` calls (`replay/replay-run1.log`).
  - **Platforms.** They are `tileSolid`, so they do deactivate, and then their frame-important re-framing changed the
    frame from 0 to 90 (also run 1).

  The module reports both as unsupported, so it never produces a partial or incorrect result for them.

## 4. Negative controls

`controls.py` compiles each mutant in a mirror tree, shares the rest of the closure, links the unchanged replay, and
runs it on the final input.

**Round 1** (5-scenario fixture, kept in `controls-round1/`):
- 10 mutants were detected.
- `colour-order-reversed` failed to build: the mutant was badly formed.
- `neighbour-order-up-first`, `start-count-3`, `new-cell-count-2` and `tileframe-bound-4` survived. They exposed gaps
  in the fixtures, which led to scenario 6 and the stone at x = 6 next to the lever.

**Round 2:**
- 14 detected. `no-dedup-counts` never terminates on the ring, so each replay now has a 300 s limit and a timeout
  counts as detected.
- The first launch of round 2 hung on that mutant for the full hour; it was stopped, the timeout was added, and the
  round was rerun (`controls-r2-aborted.log`).
- `start-count-3` survived.

**Round 3:** the start-count case was still not reached; see scenario 7 above.

**Round 4** (`controls-r4/`, final 7-scenario input): **all 15 detected**. Presses still matching per mutant:

| Mutant | Presses still matching |
|---|---|
| neighbour-order-up-first | 13/17 |
| no-dedup-counts | timeout (non-terminating) |
| start-cells-hit | 0/17 |
| colour-order-reversed | 12/17 |
| edge-bound-zero | 15/17 |
| switch-toggles-frameX | 10/17 |
| lever-delta-always-plus | 14/17 |
| deactive-ignores-tile-above | 14/17 |
| lihzahrd-not-refused | 14/17 |
| mech-no-pitch-draw | 2/17 |
| reactive-no-reframe | 4/17 |
| start-count-3 | 15/17 |
| new-cell-count-2 | 13/17 |
| square-frame-row-major | 0/17 |
| tileframe-bound-4 | 15/17 |

### Re-running recorded controls

- `python3 controls.py --rerun NAME …` (`rerun_controls.py`) rebuilds a recorded mutant from its kept mirror source.
  Before building, it checks that the source hash equals `controls-r4/results.json` and equals the release source with
  only the anchor replaced, and that the 31 closure sources are unchanged against the build receipt. Any shared product
  that has become a cloud placeholder is rebuilt from source.
- It writes to `controls-r4/rerun.json`, leaving the evidence `results.json` untouched.
- Checked after the MiningTools review: `start-count-3` and `colour-order-reversed` were rebuilt and gave exactly the
  recorded totals. The products were removed again; see `cleanup-manifest-rerun.json`.

### Environment incidents (kept, not hidden)

- **Folder sync and directory renames.** The repository folder is synced. Renaming `controls/` to `controls-round1/`
  made the sync move the newly created round-2 `controls/` in after it: see the `" 2"` duplicates there and the
  round-1 `results.json` overwritten with a single entry. Round 1's outcomes are intact in
  `controls-round1/controls.log`. Since then, rounds write to fresh directories (`controls-r2`, `-r3`, `-r4`), and
  nothing is renamed.
- **Evicted placeholder files.** `.lake/original-forest-sky/runtime/Probe.runtimeconfig.json` and csc's localized
  `Microsoft.CodeAnalysis.resources.dll` had become dataless cloud placeholders, so reading them hung. This explains
  one 900 s csc timeout during the MiningTools work and one stuck capture here.
  - `native/capture.py` now uses `tools/Probe.runtimeconfig.json`, a byte-identical copy of the 99-byte config kept
    from an earlier run.
  - It runs every step with `LANG`/`LC_ALL=en_US.UTF-8`, so csc never opens satellite resources.
  - The first six scenarios captured after this change are identical to the earlier capture.


## 5. Re-running

```bash
python3 .lake/original-wiring-switches/native/capture.py .lake/original-wiring-switches/native/scenarios.json
python3 .lake/original-wiring-switches/replay/compact.py <run>/native.json .lake/original-wiring-switches/replay/replay-input.json
python3 .lake/original-wiring-switches/build_replay.py .lake/original-wiring-switches/build .lake/original-wiring-switches/replay/WiringReplay.lean
.lake/original-wiring-switches/build/wiringreplay .lake/original-wiring-switches/replay/replay-input.json
python3 .lake/original-wiring-switches/controls.py && python3 .lake/original-wiring-switches/release.py
```

Run `build_replay.py` from the repo root. The build reads only the working-tree sources of its import closure, with
`LEAN_PATH` set to the private `build/lib`. `build/build-receipt.json` lists the module hashes.
