# Caller placement and clocks

Fresh Main.DoUpdate-3353.il, exact earlier stage2 STATE-ORDER retained unchanged:

1. menu/CanUpdateGameplay gate (dedicated net2 bypass), then IL0959 UpdateWindyDayState.
2. IL0966 server cloudAlpha=maxRaining AFTER music update.
3. CanPauseGame; paused return. Otherwise write gamePaused=false.
4. IL0a15 AmbienceServer.Update; IL0a24 BackgroundsCache.UpdateFlashValues; IL0a2e GolfState.Update.
5. IL0a33 AllowRain && cloudAlpha>0 → MakeRain ONCE.
6. netMode!=1 → IL0a54 updateCloudLayer ONCE.
7. background0..<dayRate → IL0a68 UpdateWeather. dayRate0 has no UpdateWeather;60 runs60 times; thunder body is only background0.
8. UnpausedUpdateSeed.RandomNextSeed → Main.Ambience → net!=2 snowing/Sandstorm.EmitDust.
9. Later entities/FloatingText/scoped UpdateTime. Root owns complete world frame and scoped/unscoped RNG; this module does not bypass those stages.

Rain.Update lives on the DRAW clock inside Main.DrawRain: for slot0..<750, if active, first actual SpriteBatch.Draw, then Update only if FocusHelper.AllowRain. It is not a dayRate loop. MakeRain should not also be called inside every UpdateWeather or DrawRain. Draw cloudAlpha interpolation is a separate DoDraw scalar slice (runs even dayRate0); cloudBGAlpha interpolation is a separate eligible DrawSurfaceBG slice. CloudLayer updates cloudBGActive, not cloudBGAlpha. Keep shared values rather than resynthesizing from rain boolean.

Main.rand remains continuous at every owned/external boundary. Independent GUID hashes belong to FastRandom entropy, not Main.rand and not a supplied windCounter result. Pause/menu/selection affect stages differently; SettingPlayWhenUnfocused does not enable rain Update. External callee changes must be applied once before resumption and all resulting fields/RNG carried, including explicit pending NewDust and sentinel postprocessing.
