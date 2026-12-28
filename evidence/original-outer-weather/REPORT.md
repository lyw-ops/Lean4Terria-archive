# Outer weather release

RELEASED for caller integration. This is a complete staged translation of Main.UpdateWeather/updateCloudLayer/NewLightning and GetAreaToLight arithmetic. It is not a full-game or completed-frame claim; external sound/lighting/GUID work remains concrete pending requests.

Formal source SHA256: 2fcea4c4f7671b33511c9b446847231ef56e8d53ccf4965eac89689577609dd0.
The previously released Clock/SlimeRain/WorldWeather files stayed frozen at their stage1 hashes.

## Canonical dynamic evidence

| capture | full methods | instrumentation | final private replay |
| --- | ---: | --- | --- |
| capture-l6_zh2w1 | 8416 | observation only | final-matrix-capture-third.log PASS |
| capture-r1488anj | 17664 across18 continuous traces | observation only | final-trace-capture.log PASS |
| capture-yj33wffc | 6316 | completely unmodified original | final-unmodified-capture.log PASS |
| capture-79ccofit | 720 GetAreaToLight | completely unmodified original | final-camera-capture.log PASS |

32396 weather/helper invocations +720 camera getters =33116 accepted complete calls. These are method calls, not game ticks. The continuous corpus independently carries original and Lean state/RNG from declared initial inputs and declared game-update increments; native output is used only as assertions. Every compared state uses Float32 bits and full56 RNG table/cursor. Complete observed call order includes exact RNG at each callee entry. Main.rand is not reset between continuous rows. The original independent GUID hash is an explicitly recorded exogenous input, never a reverse-engineered windCounter answer or an oracle RNG state.

Observed corpora include4400 real complete Lighting.LightTiles calls,350 NewLightning calls (including30 naturally triggered in the continuous storm/graveyard runs),228 Sound43 calls,2108 real independent GUID wind resets and194 Net7 calls. Private replay independently predicts these calls and exact positions/areas/RNG. Lighting executes actual Initialize/Rebuild/ProcessArea and all four phases on real initialized empty Tile objects. It is not replaced by a fixed LightMap.

Coverage: HP100/119/120/400/500 wind eligibility; ordinary/extreme wind reset and both signs; rain cloudAlpha0/.1/.5/1 growth loops; weather-counter expiry; thunder rise/clamp/fade and sound ceiling/side; forced lightning ordinary-draw ordering; storm rain/wind thresholds; graveyard; focus/unfocused play; background0/nonzero; lantern/freeze-wind nesting; menu/net0/1/2; cloud-layer rate0/1/2/60, timers/activation and raining acceleration. The720 camera getters cover all four lighting modes, fractional/negative coordinates, translations and viewport sizes.

## Original integrity and observation method

Installed desktop Terraria.exe SHA256 d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0. Every native run physically copied private binaries and has input-integrity.json proving original Terraria.exe/TerrariaServer.exe/FNA.dll unchanged. Sandbox denies writes outside its run and reads of the original Terraria install/real saves. No GUI/GPU window, original save, shared .lake/build, Git/index/commit/push/publication was changed.

The two completely unmodified controls execute that exact d52... binary. Observation captures execute private SHA4d3e18d3fe82029f80c9c61972ed5dd79db03ac68e32f8624f73f92d12c176e1. Their original copy remains Terraria.original.exe. observation-cil-diff.json retains complete before/after CIL and all original instruction objects for six observed methods: SoundEngine.PlaySound(Vector2), Lighting.LightTiles, Main.NewLightning, Main.ResetWindCounter, NetMessage.SendData, FastRandom.CreateWithRandomSeed. Only entry observations and dup+observation of the already-produced Guid.GetHashCode stack value are inserted. Original stack value, algorithm, exception handling, and original branch targets remain intact. There are no replacement algorithms or swallowed exceptions. Runtime verifies the actually loaded assembly SHA against the observation manifest; NewLightning IL215 versus unmodified202 confirms actual use.

Earlier alternate-filename observer attempts unexpectedly loaded the unchanged primary Terraria.exe and yielded no observations. They are retained as diagnostic failures and are NOT counted as observed-event acceptance. Moving only the private observation file to the primary name and checking loaded SHA fixes the loader ambiguity without changing the installed original.

Main is a declared uninitialized host object. Real player/NPC constructors, creative power Initialize+Reset, game-mode and localization init, actual AssetRepository with real XNB sizes/font, SceneMetrics, camera getters and Lighting initialization are used. CaptureCamera is the explicitly documented managed inactive/no-GPU projection. Audio IsAudioSupported=false is an explicit initial state; Sound43 still executes its real gate. Actual audioOn thunder selection/playing-slot RNG must be supplied by the caller at the pending request. Disconnected real MessageBuffer/RemoteClient objects allow full Net7 serialization paths without sockets/transmission. Cold null buffer/client failures are preserved and fixed by real constructors, not by skipping Net7.

## Compiled runtime negative controls

negative-controls-fixed/results.json:20/20 privately compiled, linked and runtime-detected mutations. Frozen dependency oleans/objects are copied/reused only from this task's private build-positive closure; each mutant and replay driver are newly compiled privately and linked with that closure. Receipts record source/driver hashes, private dependency receipt hash and exact commands. All ordinary positive controls pass the corresponding final driver.

Mutants cover wind rain amplification, cloud RNG/range/clamps, weather expiry, life-crystal wind cap, extreme reset threshold, GUID sign, background thunder gate, unfocused play, sound position/ceiling, forced flash speed, flashy gate, skipped second Lighting call, rain cloud-layer acceleration, rate division, storm forcing, lantern/freeze nesting and wind clamp. The initial negative-controls directory contains only failed builds due to a private LEAN_PATH namespace-root lookup; none is counted as a detection. Physical private dependency olean copies fix that build setup in negative-controls-fixed.

## Scope still owned by Root

Read INTERFACE.md and STATE-ORDER.md before integration. Correct entry ordering includes upstream Rain.MakeRain/AmbienceServer/UpdateWindyDayState and per-entry-dayRate iteration; Time uses its separate scoped RNG later. This module does not provide those upstream systems or visual alpha interpolation. Generic sound, lighting/render state, rain particles, connected multiplayer packet payloads and actual GUI/save roundtrip are not certified by standalone weather acceptance. A pending request is unfinished work, not a silent false flag or a completed tick. All nonfinite/corrupt-world inputs and arbitrary tile/audio/device configurations are beyond this declared ordinary finite-state corpus.
