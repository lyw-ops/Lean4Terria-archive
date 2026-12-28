# Outer weather interface draft (not released)

Own new `OriginalOuterWeather.lean` only; three released time/weather modules stay frozen.

`State` persists existing `OriginalForestClock.DryWeather` fields plus Thunder(delay/distance/skipSound/lightning/speed/decay). Name DryWeather here is historical storage; the new algorithm handles rain cloudAlpha and rain-strength wind amplification. It does not execute the legacy advanceDryWeather.

`Context` needs actual netMode/menu/background, focus/unfocused-play policy, freeze-wind and lantern gates, active-player life scan, rain strength/cloudAlpha/raining/dayRate, SceneMetrics center/tileY, world surface/rockLayer/atmosphere, remix/storm-music/graveyard/flashy-world/shimmer flags, and live Camera scaled/unscaled getter results plus lighting mode.

`advance state context random` is Main.UpdateWeather. `advanceCloudLayer` is the separate Main.updateCloudLayer, never automatically inserted. `newLightning` is the complete pure helper.

`Result` retains state/random/events and independent observational `calls` (callee kind + exact RNG at entry). `pending` contains a specific Request plus serializable Continuation. Sound43 is requested after countdown/side RNG; caller must execute actual audio gate/player handling, then resume with resulting random. Lightning rise/fade requests each actual GetAreaToLight/LightTiles call separately, allowing camera and Main.rand changes between calls. Only after both lighting calls does wind/cloud processing resume. Wind reset requests independent GUID hash at the actual ResetWindCounter call point, after first wind target draws and counter updates; resume uses that raw entropy, never a resulting windCounter answer.

Root must merge each stage's already-completed events once, execute pending callee, and resume. A pending call is not a completed outer-weather tick. A new result on resume contains only newly completed events/calls.

Native acceptance in progress: first25 completely unmodified game calls run successfully, including real Lighting.Initialize/ProcessArea and complete LightTiles. Observation variant retains all original instruction objects and adds only call-entry observation plus dup observation of the original Guid hash before conv.i8. Runtime verifies that the actually loaded assembly SHA equals the declared observation binary; first unused alternate-filename observation attempts are preserved and not counted as event acceptance.
