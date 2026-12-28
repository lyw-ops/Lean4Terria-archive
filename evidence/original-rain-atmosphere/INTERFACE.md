# Rain / atmosphere RELEASE interface

Formal files are `Lean4Terria/OriginalRainAtmosphere.lean` and `Lean4Terria/OriginalRainWeatherFrame.lean`. Both are new; prior Clock/SlimeRain/WorldWeather/OuterWeather releases remain unchanged. Release scope is the owned rain/music stages and resumable caller protocol, not complete Terraria, generic lighting/audio/dust, full GPU rendering, or whole Main.DoUpdate.

## Persistent state and live inputs

Keep `MusicState` (windy AND storm), `Pool` (maxRain750, all751 drops including inactive/stale/sentinel fields), `WetFlags` (Collision.honey/shimmer), cloudAlpha, cloudBGAlpha, OuterWeather.State and full UnifiedRandom together with the caller's external actor/ambience/dust state. Do not reconstruct cloudAlpha from `raining`, and do not run rain Update on the entity clock: original Rain.Update is called by DrawRain after each sprite.

`RainContext` needs live net/menu/paused, SceneMetrics.ZoneRain, shimmerAlpha, cloudAlpha, gfxQuality, atmosphere, SnowTileCount and actual threshold (normal1500 / lowTiles300), waterStyle, windCurrent, camera/screen dimensions, MaxWorldViewSize.X1920, player position/velocity, remix and real AnyDanger(true,false,false). That danger getter uses CurrentFrameFlags.AnyActiveBossNPC CACHE plus MoonLordCountdown>0/invasion/snowMoon/pumpkinMoon/DD2, not an NPC scan. Caller supplies actual tile Grid including solid/solidTop/platform rules, active/actuated shapes, walls, liquids and slopes. All mutable values must be refreshed at their actual caller stages.

`MusicContext` needs cloudAlpha/windTarget, time/day/remix and live minWind.34/maxWind.4/minRain.4/maxRain.5. Hysteresis retains flags in middle bands. Wet remix clears storm but returns before clearing windy; dry remix does not add a clear. All assembly storm writes were inventoried: Main.cctor and LootSimulator.SetCleanSlateWorldConditions reset false, UpdateWindyDayState writes live. Initial/reset `MusicState{}` represents those resets; normal frames call updateWindyDayState. Loot simulation is not a gameplay tick.

`OriginalRainWeatherFrame.Context` additionally takes complete frozen OuterWeather.Context, current selection, CanUpdateGameplay and CanPauseGame results. In particular Root must provide active-player statLifeMax>=120 scan for Outer.hasLifeCrystal, creative freezeWind, lantern state, scene center/tileY, layers, filters/graveyard/flashy/shimmer, real camera projection and fresh independent GUID hash when requested. No luck/defense census is invented by this module. Music/Rain/Outer net and menu must refer to the same live world; frame rejects mismatching Rain/Outer net/menu. Outer dayRate is read for its loop; update after an external pending callee before resuming.

## Owned entry points

- `updateWindyDayState`, `allowRain` are complete ports.
- `allocationLimit`, `newRain pool context position velocity forced random`, `clearRain`, `fallVelocity`, `makeRain pool context grid random` are complete owned ports. Forced quality compares Single .9; ordinary compares Double .9. Full pool returns750 without allocation RNG. Reused drops retain alpha. MakeRain still consumes its coordinate draws for blocked roofs/full pools.
- `updateDrop drop context grid wetFlags random` completes rain-owned instructions; it returns `pendingSplash : Option SplashRequest` at the actual NewDust call. Rain movement/deactivation, quality Next100 and Collision statics are already committed in this result. Pending does not mean the native callee is finished.
- `drawFrom pool context grid selected lightAt wetFlags random [startSlot=0]` emits typed Sprite/entry-RNG calls in source slot order. `lightAt : Int → Int → UInt32` must be the real caller's GetColor map/query (native packed R|G<<8|B<<16|A<<24), not a fixed black fallback in the game. Draw runs before Update. It stops at the first SplashRequest with all successful prefix state preserved and `.afterSplash nextSlot`. Apply the real callee/postblock and use its resulting RNG/live context with `resumeDraw`; never restart at0 or call Update twice. Sprite output is source crop/type/position/rotation/origin/scale/color/effects/depth, not texture pixel/GPU proof.
- `drawCloudAlpha` is the scalar DoDraw IL0516..05c9 slice; max(1,dayRate), menu multiplier20, no paused guard. `drawCloudBackgroundAlpha` is DrawSurfaceBG IL01ae..0255 with real eligibility supplied. Neither is the full GPU parent method.

## Stable water dust leaf contract (Root / Claude owns implementation)

`SplashRequest` fields: position, width2, height2, typeId, speed(0,0), alpha0, color0, scale1, rainVelocity. This is the exact Dust.NewDust(position,2,2,dustWater(),0,0,0,defaultColor,1) call. waterStyle2..9→98..105,10→123,12→288; all remaining styles→33.

The leaf executes COMPLETE real NewDust with all pool/context gates and RNG, returns actual slot, complete dust pool and resulting RNG. On that returned slot INCLUDING sentinel6000, use `finishSplashDust request returnedPosition returnedVelocity` and persist position/velocity, alpha38, scale.6, noGravitytrue. Other fields/active remain as returned. Do not skip sentinel or substitute basic NewDust: original water behavior is a separate leaf and has not been implemented here.

Exact CIL:

- `dust-dump-2rdgw_xq/il/Dust.NewDust-2971.il`
- `dust-dump-2rdgw_xq/il/Dust.dustWater-2983.il`
- `dump-755_0o56/il/Rain.Update-1247.il` (call IL0125; rain postblock IL012a..01ed)

Fresh executable evidence, no repeated cold bootstrap needed:

| Corpus | Private native JSON | Meaning |
| --- | --- | --- |
| 49 style/bottom/menu/remix/paused/sentinel | `capture-ll9kw5ee/native.json` | 38 pending dust calls,11 complete updates; real Dust entry AND original stack return observation |
| 618 collision/quality/paused/cutoff | `capture-i7pg6o8u/native.json` | 37 pending,581 complete; floor/water/honey/shimmer/lava/half/slope/actuated/platform |
| 84 DrawRain→Dust | `capture-rc20dzov/native.json` | actual managed sprite before actual NewDust; all14 styles,net0/net2,3 terrains;42 sentinel6000 returns |
| unmodified original49 | `capture-02i5eemn/native.json` | complete original Rain.Update+Dust callee; entire before/after/result equal observed49 (original-observer-parity.json) |

Each row has fully materialized `input` (seed,ctx,geometry; default Input declaration in that run/source/WeatherProbe.cs), before/after snapshots, observations and full56 table/cursor. `dust` observation is independently predicted request+entry RNG; `dustReturned` logs native slot/dust/RNG BEFORE rain postblock by duplicating the actual return stack value. AFTER native snapshots include dustTouched fields and density. The Lean checker ONLY uses returned dust position/velocity as explicit external INPUT to the pure postblock. It never assigns native callee RNG back to model state or claims continuous formal dust completion. Across these159 pending calls there are45 sentinel6000 returns. Original helper sources are frozen inside every run/source directory. `case-inputs.json` preserves supplied JSON; `rows.ndjson` preserves execution progress even for failures.

## Executable frame protocol

`beginFrame state context` commits UpdateWindyDayState, server alpha assignment and pause result in actual order. A nonpaused call requests AmbienceServer; `resumeFrame` takes a concrete continuation enum, resulting live state/RNG/context and Grid. General callees are never assumed identity.

Sequence: AmbienceServer → BackgroundsCache.UpdateFlashValues → GolfState → gated MakeRain ONCE → net!=1 CloudLayer ONCE → UpdateWeather for background0..<dayRate → pending UnpausedUpdateSeed → Ambience → net!=2 snowing → Sandstorm.EmitDust. Outer sound/light/independent-entropy requests nest and resume in place. `Result` preserves state, status, pending, stage entry-RNG calls, Rain calls, Outer calls/events. Process syncWorld/events at their real boundaries. Status.finishedWeather ends this protocol, not later entities/Scoped UpdateTime or draw.

Dynamic native host-prefix acceptance ends at pending UnpausedUpdateSeed. The host executes complete original methods manually in exact CIL caller order; it is NOT whole DoUpdate. Quiescent external fixture is explicitly declared: empty forced ambience queue; positive6000timer carried/decreased by dayRate; empty background flashes; no golf ball; real methods still execute. The general API always returns pending and must run the real external implementation. Subsequent Unpaused/Ambience/snow/sand continuation ordering is CIL-derived interface, not a claim those callees were dynamically ported here.

75 independent protocol prefixes: `capture-u0vxh67q/native.json`;384 continuously carried frames in6 traces: `capture-pd7zm99o/native.json`. Each `protocolStages` record has exact before/after RNG for every source stage. Those traces naturally execute3 GUID resets (raw GUID hashes are exogenous inputs),1 lightning creation and84 full LightTiles calls on the declared empty lighting fixture. Native RNG is never assigned to the independent model. audioOn Sound43/generic Lighting/snow/sand remain Root/other owners.

## Reproduction / isolation

`python3 .lake/original-rain-atmosphere/build.py NEW_PRIVATE_BUILD Replay` builds all dependencies/olean/C/object/link privately. `build-release/receipt.json`, source-snapshot.json and driver/executable hash bind the accepted code. `positive-results.json` and EVIDENCE.json bind each data file. Native captures use `native.py --observe [--observe-fna] --config ...`; unmodified controls omit observers. See REPORT.md for projections, retained failures, negatives and exact acceptance counts.
