# Actual caller order (fresh desktop CIL)

Main.DoUpdate-3353.il:

- IL0959 UpdateWindyDayState, IL0966 server cloudAlpha=maxRaining.
- IL097d CanPauseGame; paused branch returns before this weather sequence.
- IL0a15 AmbienceServer.Update, IL0a24 BackgroundsCache.UpdateFlashValues, IL0a2e GolfState.Update.
- IL0a33 FocusHelper.AllowRain, cloudAlpha>0 → IL0a46 Rain.MakeRain.
- IL0a4b netMode!=1 → IL0a54 updateCloudLayer ONCE.
- IL0a59..0a75 for background=0..<ENTRY dayRate → UpdateWeather(gameTime,background). Thus dayRate0 runs no UpdateWeather; >1 runs wind/cloud repeatedly, but thunder only at background0.
- IL0a77 UnpausedUpdateSeed.RandomNextSeed; IL0a86 Ambience, IL0a93 snowing, IL0aa6 Sandstorm.EmitDust.
- Later the entity world pipeline reaches DoUpdateInWorld_Inner, FloatingText then SwapRandom("UpdateTime") and UpdateWorld_Time (IL015f..019f).

The new module implements each Main.UpdateWeather and updateCloudLayer call; it does not invent a wrapper that skips Rain.MakeRain/Ambience/caller state updates. Root owns the complete frame and scoped/unscoped RNG ownership.

`cloudBGAlpha` is an independent visual field. Main.updateCloudLayer changes cloudBGActive, not cloudBGAlpha. Neither method directly interpolates cloudAlpha toward rain strength on a normal client. All three must be shared with the correct visual/world stages rather than regenerated from the rain boolean.
