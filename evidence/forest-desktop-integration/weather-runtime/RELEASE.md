# Package 4 (G01 rain / wind) — outer weather frame, rain drops, water dust, rain spawner gates

Claude main session A, 2026-11-20. **STATUS: FROZEN CANDIDATE.** Final frozen replay 80 / 85 (the five others: one declared
boundary, three stops of the then-unwired underground spawner L4, and the recorded Angry Bones finding — wording
corrected after Root's review), caller negatives 8 / 9 (one equivalent mutant), nine earlier
cases 9 / 9, full test passed. No commit, nothing deleted; failed and superseded captures kept. Design and dev history:
`NOTES.md`.

## Frozen candidate

| item | value |
|---|---|
| bound build | `../pickup-dust-client/weather-frozen-build/receipt.json` `442c825f…` — 252 modules, 1263 frozen files, no source drift, no unlinked changes (`bound-build-1.log`) |
| tested application executable | `b35dc16543b65837…` |
| replay driver | `replay/Replay.lean` (copy of `../death-runtime/DeathReplay.lean` as built) `5e81a7196de38010…`; executable `replay/client-replay` `500f88591e93dfb8…`; workspace drift at the replay build: none |
| released inputs (unchanged) | `OriginalRainWeatherFrame` `be9e0cda…`, `OriginalRainAtmosphere` `db5a0044…`, `OriginalOuterWeather` `2fcea4c4…`, `OriginalWaterDust` `9d90efc1…` |
| changed (this package) | `OriginalForest` `8587bdbe…`, `OriginalSession` `d66cc523…`, `OriginalCombat` `7da18c0f…`, `OriginalForestSpawn` `a8ec105a…`, `OriginalDesktop` `5616e30b…` |

## What the package does

With the UpdateTime caller the session runs the complete DoUpdate weather block (il/Main.DoUpdate.il IL_0959..0aab)
through the released frame; the draw runs DoDraw's cloudAlpha (IL_0516) and Main.atmo (IL_074d) slices and
Main.DrawRain (IL_13ff) with water dust splashes; the water dust cohort lives in the shared dust table and its UpdateDust
pass; SceneMetrics ZoneRain / SurfaceAtmospherics / ZoneSandstorm; the live `Main.raining` reaches the spawner, critters
and the town world; numClouds / cloudBGActive are shared with UpdateTime's rain stage; the spawner's day path takes rain
where SpawnAnNPC reads it. Explicit boundaries: thunder Sound43, lightning LightTiles, a wind reset without a fresh GUID
hash, `snowing` with surface snow, sandstorm dust, a graveyard, ambient waterfall / lavafall loops, unknown
Main.waterStyle, rain gem critters below the rock layer; births without an actor (Flying Fish 224, Umbrella Slime 225,
rain critters, Gnome 624) stop as "no opening update". Desktop: rain sprites (`Images/Rain`) and water dust drawn; their
light is still the desktop's depth approximation (replaced by main B's lighting runtime through socket S01).

## Evidence

- Native captures (`.lake/original-player-death-client/`, harness `fixtureWeather` + `WeatherSection()` = the DoUpdate
  block verbatim on a declared stream): `weather_rain` (120 updates, 450 drops max, 1293 splash NewDust),
  `weather_dry` (cloudAlpha 0), `weather_counters` (AmbienceServer attempt at 31, weather-counter expiry at 40, cloud
  background timer rolling), `rain_spawn_day` (3000 updates of declared rain by day).
- Final frozen replay — `client-replay-20261119-235150-92132/` (`replays-frozen-1.log`): **80 of 85 pass.** All four new
  captures pass (`rain_spawn_day`: 1073 complete updates, then the spawner stream and the birth [624] equal, then the
  Gnome's missing actor). Not passing (unchanged from package 3): `death_lava_coins` (declared boundary: gravestone leaving a
  liquid); three GAPS, not weather boundaries — the underground spawner was not wired: `night_zombie_contact`
  (SetSpawnFlagsForChosenTile IL_0319 at 38), `night_surface_spawn` and `time_dusk` (SpawnAnNPC IL_462b at 49), all
  covered by L4 OriginalUndergroundSpawn, wired in the next package; `luck_contact_bones_long` (MISMATCH tick 264 UpdateNPCs cursor:
  diagnosed — the Angry Bones door knock Dig and DoorOpen legacy sounds draw Next(3), Next(-10,11), Next(-20,21) from the
  NPC stream when audible; fix follows in the next package).
- Caller negatives — `negatives-run-1.log`, `caller-negatives/results.json`: **8 of 9 detected.** Not detected:
  `rain-made-without-wind` — equivalent: the released frame's own `rainContext` overwrites `windCurrent` before MakeRain
  (OriginalRainWeatherFrame line 77) and Rain.Update does not read it.
- Nine earlier cases on this freeze (`regression-nine-cases.log`): **9 of 9.**
- Full test without `LEAN_CC` on a workspace equal to the frozen bindings (`full-test-source-check-manual-1.txt`: drift
  none): **passed, exit 0** (`full-test-manual-1.log`, run beside the chain while its own step waited on iCloud
  placeholders); the chain's own `full-test.log` (drift none, `full-test-source-check.txt`): **passed, exit 0**;
  `evidence.log`: chain-done.
- Note (Root review): the full test is not part of the frozen receipt; it ran on the workspace with the drift check
  above, and the reviewer checked its logs without rerunning it.
- Dev regression before the freeze (`dev-all-1.log`): 77 / 82, the same five.

## Not covered

Lightning and thunder, snow, sandstorm dust, graveyard intensity, ambient loops, wind GUID resets (declared away in the
captures), the rain NPC actors, the desktop window run with rain (needs a raining world and window focus; deferred to the
final acceptance), sprite colours (not recorded natively).
