# Where the icon clocks advance — Terraria 1.4.5.8 evidence

Scope: `LocalPlayer.miscCounter`, `Main.GlobalTimeWrappedHourly` and `Main.essScale` — where vanilla advances
them, in which phase of a frame, their first values, and dynamic vanilla comparisons for `OriginalItemIcon`.
Disco / gFade were already checked (4,001 ticks, [REPORT-icons.md](REPORT-icons.md)).

## Result (`results-clocks.txt`, `replay/Clocks.lean`)

```
essScale / essDir (first values, DoDraw steps, seeded steps): 604 / 604 identical
GlobalTimeWrappedHourly (TotalGameTime ticks → float): 39 / 39 identical
miscCounter through Player.Update (alive 400, dead 400): 801 / 801 identical
```

Negative controls (`mutants-clocks.sh` → `negative-control-clocks.txt`), each detected: .NET `ticks / 1e7` instead of
Mono's `ticks * 1e-07` (8 / 39 times differ), no 3600 s wrap, `gamePaused` ignored, the 0.7 turn compared in float,
a different bottom value, a first `essScale` of 0.99.

## How the vanilla values were produced

* **Cecil slices of the original CIL** (the method of `.lake/original-guide-shared-clock/ClockPatch.cs`):
  `clocks/SlicePatch.cs` copies `Main.DoDraw` IL_139d … IL_13f8 into `ProbeEssScaleStep()` and `Main.DoUpdate`
  IL_0066 … IL_008c into `ProbeGlobalTime(ref GameTime)` (the instance's `ldarg.1` remapped to parameter 0; a branch
  to the range end becomes `ret`; any other external branch, `this`, or parameter use aborts). Applied to a private
  copy of the probe host's `TerrariaServer.exe`, whose IL offsets equal the desktop image's (checked:
  `gamePaused` at IL_139d, `essScale` at IL_13f3, `GlobalTimerPaused` at IL_0066, `GlobalTimeWrappedHourly` at
  IL_0087 — the patcher refuses another image).
* **Run in the game's own Mono**, not .NET 8: the real game's `mscorlib` computes `TimeSpan.TotalSeconds` as
  `ticks * 1e-07` (`get_TotalSeconds` IL), .NET 8 as `ticks / 1e7`; the two differ for some totals. The patcher itself
  ran under tModLoader's bundled .NET 8 (`csc`, `dotnet`) inside `sandbox-exec` (writes only to the run directory,
  the real Terraria save folders unreadable). The Mono host is a file-by-file regular copy of the grid probe host in
  `clocks/run-*/host`; GameTimes are built with the game's own `TimeSpan.Parse`.
* **`miscCounter`**: the real `Player.Update(myPlayer)` in the server-mode probe host (`craftlib.setup_native`,
  seed-42 world copy): 400 updates alive, then 400 with `dead = true`.

Files: `clocks/clock_capture.py`, `clocks/misc_capture.py`, `clocks/run-*/` (patched image, host copy,
`input-integrity.json`), `cases/clocks-*.txt`, `clocks/il/` (the IL read).

## Findings

### `Main.essScale` — once per drawn in-world frame, before the UI

* First value: `Main..cctor` IL_0916 / IL_0920: `essScale = 1f`, `essDir = -1`. The first step gives 0.99f.
* `Main.Draw` → `DoDraw`. The step (IL_139d … IL_13f3) is reached only on the in-world path: not `showSplash`
  (IL_0021 return), not `gameMenu` (menu draw, IL_0e21 return), not `InGameUI` with `onlyDrawFancyUI` (IL_0ea5),
  not `mapFullscreen` (IL_1002 return); no branch skips it otherwise. It comes after `DrawCachedNPCs` (IL_1398) and
  **before `DrawInterface` (IL_1afb)**, where the crafting grid draws — so the grid reads the value stepped in the same
  frame.
* Unless `gamePaused`: `essScale += essDir * 0.01f`; above 1 → `essDir = -1, essScale = 1`; `(double)essScale <
  0.7` → `essDir = 1, essScale = 0.699999988f`. The comparison is in double (`conv.r8`, `ldc.r8 0.7`): a seeded
  0.71f steps to exactly 0.7f and turns (vanilla confirmed), which a float comparison would not. Vanilla's own
  trajectory (bottom 0.699999988f clamped at draw 30, top 1 at draw 61, then every 62 unpaused draws) never steps
  onto 0.7f, so only the seed tells the two apart. Paused draws hold the value (the capture's 50 paused draws shift
  the cycle by 50).
* `OriginalItemIcon.IconRuntime.drawTick` matched as written; no change.

### `Main.GlobalTimeWrappedHourly` — a field, written at the top of every update

* It is a static **field** (no getter; readers `ldsfld`). Writers: `Main.DoUpdate` IL_003b (splash screen) and
  IL_0087 (otherwise), **before** `FocusHelper.UpdateFocus` (IL_0823): it advances while the window is unfocused,
  paused or in the menu. `GlobalTimerPaused` is written only by `Main..cctor` (false).
* Value: `(float)(gameTime.TotalGameTime.TotalSeconds % 3600.0)` of the `GameTime` FNA passes to `Main.Update`
  (`ref`, unchanged by Terraria). With `IsFixedTimeStep` (DoUpdate IL_0311 / IL_0325: `FrameSkipMode` 1 / 3, or 0 / 2
  while `ThrottleWhenInactive` and inactive) `TotalGameTime` grows by `TargetElapsedTime` per update; otherwise it is
  wall-clock time. First value 0.
* New: `OriginalItemIcon.globalTimeOfTicks (totalGameTimeTicks : Nat) : Float32` (Mono `TotalSeconds`, exact `fmod`,
  float rounding — 35,999,999,999 ticks give 3600.0) and `IconRuntime.updateTime`. Within 3,000,000 fixed-step
  updates (≈ 13.9 h) Mono and .NET never differ; the 8 distinguishing samples are wall-clock totals of 50 … 115 days.

### `LocalPlayer.miscCounter` — per player update in the world, alive or dead

* `Player.UpdateMiscCounter` (+1, 300 → 0) is called from `Player.Update` IL_0672, before every `dead` branch; the
  only earlier return (IL_0653) is for a remote player out of range. Dynamic: 400 alive + 400 dead updates, one step
  each (dead: `dead` stays true, `respawnTimer` counts down, the counter keeps going).
* `Player.Update` runs only from `Main.DoUpdate` → `DoUpdateInWorld` → `DoUpdateInWorld_Inner` →
  `UpdateWorld_Players` (every active player). `DoUpdate` returns before that when the window is unfocused
  (IL_0855, `gamePaused = true`), in the menu (IL_0919), when `CanUpdateGameplay` is false, and when `CanPauseGame()`
  (single player with `autoPause` and the inventory, a sign, the in-game options or the controls / achievements menu
  open: IL_0984 `DoUpdate_WhilePaused`, `gamePaused = true`). So the counter freezes while unfocused, in the menu and
  while auto-paused.
* The other callers advance other `Player` objects: `DisplayDollUpdate` (mannequins, hat racks, a projectile doll;
  itself skipped while `gamePaused`), `UICharacter.DrawSelf` (menu character previews), `PlayerSegment.Draw`
  (credits animation). None touches the local player in the world.
* It is the **local player's** counter, not a global clock: Disco, gFade and the item animations keep running while
  auto-paused (they follow the focus return only), `essScale` follows draws, `miscCounter` follows world updates.

## Minimal wiring for the main session

Per FNA tick, in vanilla order (`Main.Update` once or more per `Main.Draw`):

```lean
-- each Main.Update (DoUpdate), unconditionally, with the FNA GameTime of that update:
built := built.withIcons (·.updateTime totalGameTimeTicks)
-- … then only if the window is focused (not the IL_0855 return), paused or not:
built := built.tick                                    -- Disco, gFade, item animations
-- … then only when the world updates (in a world, focused, not auto-paused): after the local player's update
built := built.withIcons (·.playerTick)                -- or copy the session's own player.miscCounter
-- each Main.Draw on the in-world path (not menu / splash / full-screen map), BEFORE drawing the grid:
built := built.drawTick (paused := gamePaused)
```

If the session already keeps the local player's `miscCounter` (its own `Player.Update` port), copy that value
instead of calling `playerTick`, so one counter exists. Do not drive `miscCounter` from the frame or update clock:
it must stop with auto-pause, focus loss and the menu, and it keeps running while dead.

## Guards

Steam `Terraria.exe` / `TerrariaServer.exe` / `FNA.dll` hashed before and after every run (`clocks/run-*/
input-integrity.json`: equal; `private_binary.py check` before each host run); every written binary a fresh regular
file in the run directory (no links); the patch step sandboxed; the real save folders unreadable to it and untouched
(0 newer files); transient host files of the `misc` run removed from the grid probe directory.
