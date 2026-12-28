# Package 4 (G01 rain / wind) — outer weather frame, rain drops, water dust (Claude, 2026-11-19)

**STATUS: DEV — not frozen, no negatives yet. Stopped because the disk is full (118 MiB free on the data
volume at 2026-11-19, after the captures below). Nothing was deleted.**

## What changed (live workspace, no commit)

- `OriginalForest`: with the UpdateTime caller the session runs the complete released weather frame
  (`OriginalRainWeatherFrame`: UpdateWindyDayState, AmbienceServer, flashes, golf, MakeRain, updateCloudLayer,
  UpdateWeather, UnpausedUpdateSeed, Main.Ambience, snowing, Sandstorm.EmitDust) — `advanceWeatherFrame`.
  Callee boundaries: thunder Sound43, lightning LightTiles, wind reset without a GUID hash, snowing with surface
  snow, sandstorm dust, graveyard intensity, ambient waterfall/lavafall sounds, unknown Main.waterStyle.
  The legacy dry stage remains only without the caller. SceneMetrics SurfaceAtmospherics / ZoneRain /
  ZoneSandstorm (CalculateZones IL_02da..033f) in `scanScene`. `State.raining` (live UpdateTime rain) now feeds
  the spawner flags, the critter world and the town world (were the load-time header flag).
- `OriginalForestSpawn`: `raining` is no longer a whole-call off-flag; the day path takes it where SpawnAnNPC
  reads it (IL_3155 rain friendly critters 448/357/593/230, IL_99b6/9aa5/9bd3/9fe0 gates, IL_a88e Flying Fish
  224 1/4, IL_a8d4 Umbrella Slime 225 1/2). Births without an actor stay "no opening update" boundaries.
- `OriginalCombat`: water dust cohort (`waterDust`, `dustSentinel`) occupies the shared dust table.
- `OriginalSession`: frame inputs from the client camera; water dust UpdateDust pass; `drawAtmosphere`
  (DoDraw IL_073a..074d), `drawCloudAlpha` (IL_0516..05c9), `drawRain` (Main.DrawRain with OriginalWaterDust
  splashes); `rainAnyDanger`; Main.numClouds / cloudBGActive synced both ways with UpdateTime's rain stage
  (was a desync); ClientInput `gfxQuality`, `flashyEffectsWorld`.
- Harness `.lake/original-player-death-client/`: `fixtureWeather` (declared seed + statics), `WeatherSection()`
  (DoUpdate IL_0959..0aab verbatim on the declared stream), DrawRainNow runs the atmosphere slice first and
  uses the same stream; snapshots carry `weather` statics (incl. waterStyle, ZoneRain, atmo).
- Replay driver `death-runtime/DeathReplay.lean`: fixtureRain (after the load scan), fixtureWeather, per-tick
  weather record compare, draws run drawAtmosphere + drawRain, afterDraw drops / stream / atmo / ZoneRain /
  rainTime / water dust compare.

## Evidence so far (dev build)

- `run-weather_rain-phtzxekq` (capture-weather_rain.log): **PASS 120 updates**, 120 weather records,
  68151 rain-drop / water-dust checks; 450 drops max, 1293 splash NewDust in the original.
- Superseded / failed captures kept in `failed-attempts/` (isolated-flag, no-atmo, no-waterstyle-record).

## After Root's clone pass (14 GiB, later 41 GiB free; nothing deleted by this session)

- `run-weather_dry-r4i234ji`: **PASS 120** (frame path at cloudAlpha 0 — the desktop's ordinary path), 120 weather records.
- `run-weather_counters-fjszs6iz`: **PASS 120**, 120 weather records, 68468 drop / dust checks; the original's
  rows show the AmbienceServer attempt at update 31 (new delay 1699), the weather-counter expiry at 40 (cloud
  reroll 132 → 134, interval 9177) and the cloud background timer at 1 rolling every update.
- Desktop (`OriginalDesktop`, module build passes): per draw `noteDrawnScene` (water style, waterfall ambient
  sources) → `drawCloudAlpha` → `drawAtmosphere` → `drawRain` (sprites `Images/Rain`), water dust drawn with
  `OriginalWaterDust.drawOne` (its sprites before the other cohorts' — draw order only); the wind GUID hash is
  no longer withheld while it rains. Light for the rain / water dust sprites is the desktop's existing
  `lightAt` approximation (not original Lighting), as for the other dust.
- `negatives.py` (9 caller cases) prepared; `rain_spawn_day` (3000 updates of declared rain by day) captures the
  spawner's rain gates.

## Next (when space allows)

Dev regression of all earlier captures on this build; dry-weather capture (frame path at cloudAlpha 0 —
the desktop now always uses it), counters / ambience-attempt / storm variants; desktop wiring (waterfall
ambient sources, waterStyle, drawRain + drawCloudAlpha + water dust draw); freeze, negatives, RELEASE.
IL used: `il/` here (DoUpdate, UpdateWeather, DrawRain, Ambience, snowing, EmitDust, CalculateZones,
IsSurfaceForAtmospherics, UpdateAtmosphereTransparencyToSkyColor, Spawner.SpawnAnNPC, Main.cctor, …).
