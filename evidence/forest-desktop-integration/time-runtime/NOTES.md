# Package 3 — full `Main.UpdateTime` caller (Claude, 2026-11-19)

**STATUS: DEV — integrated and replayed against the live build; not frozen, no caller negatives yet.**
No commit, nothing deleted; failed and superseded captures kept.

## What runs now

The session no longer uses the legacy dry clock (`OriginalForestClock.advanceForestTime`, which stopped on
`.weather` once max life reached 120, on a sandstorm roll, at travel / homeless events and at most
transitions) whenever the saved weather of the world can be read. Instead, new `Lean4Terria/OriginalTimeCaller.lean`
runs one complete `Main.UpdateTime` through the released modules, in the CIL order of `il/Main.UpdateTime.il`:

1. `OriginalForestClock.beginWorldTime` — rain / slime-rain prefix with the entry rate; `Main.UpdateTimeRate`
   (`il/Main.UpdateTimeRate.il`: 60 while fast-forwarding, else 1; the creative time power is not ported).
2. Hooks, transcribed: `CultistRitual.UpdateTime` (countdowns; `TrySpawning` cannot act before Golem —
   `CheckRitual` IL_0000..0020 — else boundary), `BirthdayParty.UpdateTime` (celebrant trim with
   `CanNPCParty`, party end), `LanternNight.UpdateTime`, `advanceWorldTimeSandstorm`, `DD2Event.UpdateTime`
   (filters only; an ongoing event is a boundary), `CreditsRollEvent.UpdateTime`, `MysticLogFairiesEvent.UpdateTime`
   (`TrySpawningFairies` boundary), `TeleportPylonsSystem.Update`, Moon Lord countdown (boundary when > 0),
   taxes (boundary with a Tax Collector), `advanceWorldTimeWarning`, `advanceTownTime` (travel / homeless callees:
   boundary).
3. `OriginalWorldTimePhase.advance` with its suspensions: `updateTimeRate` (inline), mystic-log scan and season
   calendars (inline: `LogGrid` from the terrain, the window's local date), `spawnOldMan` (session NPC birth),
   `quickFindHome` (new `OriginalHousing`, below), `bestiaryReport` (not ported: the census continues — its only
   draw `Next(40)` does not read it — and `townPriorityUnknown` marks the town table / priority), every other
   callee (Eye / mech / Deerclops spawns, meteors, invasions) a boundary. Nightfall after the Eye is down stops
   (`Skyblock.noAltars` not tracked).

Initial state from the save (`OriginalTimeCaller.initial`): `WorldFile.SetOngoingToTemps` and the load-path
statics (`il/WorldFile.SetOngoingToTemps.il`, `il/load-world-static-writes.txt`); the header parser now reads the
time / party / unlock / progression bytes it used to skip (`OriginalWorld.SavedTimeFlags`, `downedMech`,
lantern night, season forces) — byte positions unchanged.

Progression achievements (`AchievementInitializer.Load` event → name table): completed once per profile with
`Main.NewText` → MenuTick (one `SoundStyle` sample). The profile's achievements must be known (`State.achievements`);
the replay declares the capture's fresh private profile; the desktop does not know it yet → boundary at the first
achievement-bearing event (first dawn: `YOU_CAN_DO_IT`, first housing: `NO_HOBO`).

## Housing (`OriginalHousing.lean`, delegated transcription, `2aff15d9…`)

`WorldGen.QuickFindHome` with `StartRoomCheck` / `CheckRoom` / `RoomNeeds` / `ScoreRoom` and helpers, IL-cited.
Static tables read from the running original (capture `housing_survey`, `housing-tables.json`), generated into
`OriginalHousingTables.lean` by `gen_housing_tables.py`. The room statics persist in the session
(`housingRoom`; after load they equal the static initializer's — survey).

## Native captures (`.lake/original-player-death-client/`), dev build

| capture | result |
|---|---|
| time_day_life120 (max life 120: the rain-eligibility draw every update) | pass 300 |
| time_dusk (StartNight at update 11) | equal through 48; 49: the known night-spawn boundary below the surface |
| time_dawn (StartDay at 11, `YOU_CAN_DO_IT` + MenuTick sample) | pass 120 |
| time_census (census at update 1, no town NPC) | pass 30 |
| time_census_town (the world's homeless Guide) | pass 30 |
| time_census_house (Guide housed in a declared wood house: QuickFindHome re-scores the home to 1951, 300; `NO_HOBO`) | pass 30 |
| time_census_house_broken (no door: the Guide becomes homeless) | pass 30 |

Replay supplements: declared clock / census counter / town home (`fixtureClock`, `checkForSpawns`, `townHome`),
the `SoundStyle` stream and NPC records compared at the end-of-update snapshot (`afterDraw`: UpdateTime runs
after the Dust snapshot), town residents' `homeless` / `homeTile` compared.

All 74 earlier captures on the dev build with this time path: 70 pass, the 4 others are the known declared
boundaries / finding (`dev-all-6-time.log`).

## Open

Bestiary completion; the desktop's profile achievements; outer weather (Rain.MakeRain, wind, clouds, lightning —
`OriginalOuterWeather` / `OriginalRainAtmosphere` not wired); rain visuals; travelling merchant / homeless NPC
callees; natural Eye / boss spawns; meteors; invasions; slime-rain actors; frozen build and negatives.

## After the freeze (20:15 CST) — verified later (see the end)
`OriginalForest.State.advanceWeather` now stops explicitly ("outer weather under rain … not wired") when the world
is raining (saved, or rain started by UpdateTime) instead of silently skipping / running the dry stage. Module
build `lake build Lean4Terria.OriginalSession` passes. The dev replay / app link then failed twice on
`.lake/build/lib/lean/Lean4Terria/OriginalForestCritter.olean: invalid header` (a module this change does not touch;
likely a concurrent build in the shared workspace). Nothing was deleted; the spot checks printed came from the
previous replay binary and do not cover this edit. Next: rebuild once the workspace is quiet, then the rain package
(OriginalRainWeatherFrame + Rain.Update drops + OriginalWaterDust splashes + drawing). Leaf requests L1–L4 are in
claude-next-packages.txt.

Later: the link failure was a macOS iCloud eviction of `OriginalForestCritter.olean` (`dataless`; the disk is 98 %
full, 22 GiB free); reading the file restored it. Rebuilt dev replay: time_day_life120, death_contact_swing,
time_dawn pass with the rain stop.
