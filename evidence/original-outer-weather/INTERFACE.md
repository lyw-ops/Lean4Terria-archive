# RELEASED outer-weather caller contract

Formal source: `Lean4Terria/OriginalOuterWeather.lean`. SHA256 and receipts: `RELEASE.json`.

## Persisted state and shared fields

`State.weather : OriginalForestClock.DryWeather` is historical storage naming; the NEW algorithm supports rainfall. Persist windTarget/current, windCounter/extremeWindCounter, weatherCounter, CloudBackground(active/alpha), actual clouds and pendingClouds. Persist `State.thunder`: delay/distance/skipSound/lightning/speed/decay. Persist the complete UnifiedRandom table/cursor separately. Preserve Float32 bits when serializing.

Share cloudBackground.active/clouds with `OriginalWorldWeather.Rain.cloudBackgroundActive/clouds`. The inner Time prefix may change them for lanterns; outer updateCloudLayer/cloud population changes them before the next Time call. Keep pendingClouds distinct from actual clouds. Share Rain.strength as Context.rainStrength, Rain.cloudAlpha as Context.cloudAlpha, and the true raining flag. Do not derive cloudAlpha or cloudBGAlpha from a raining boolean. Main.updateCloudLayer changes cloudBGActive, not cloudBGAlpha. A wet wind's effective target is windTarget*(1+.5555556*rainStrength); only windTarget is clamped to ±.8, so windCurrent can exceed that range.

## Correct frame position

Read `STATE-ORDER.md` for fresh exact CIL offsets. Main.DoUpdate runs UpdateWindyDayState, pause checks and AmbienceServer/Golf, then eligible Rain.MakeRain, then updateCloudLayer ONCE (netMode!=1). It next calls UpdateWeather for background=0..<ENTRY dayRate. Only background0 runs thunder/lightning; every iteration can update wind/clouds. dayRate0 therefore runs no UpdateWeather. Ambience/snowing/Sandstorm.EmitDust follow. The entity pipeline later runs FloatingText then scoped UpdateTime. Do not move this weather stage into the scoped Time RNG, and do not call the legacy advanceDryWeather as well.

This module does NOT implement Rain.MakeRain, AmbienceServer, UpdateWindyDayState, client visual alpha interpolation or the full frame wrapper. Their state/RNG must be advanced by the caller in source order. `stormMusic` is actual Main._shouldUseStormMusic: original IsItStorming merely returns that field. A constant false is not a legitimate replacement for the upstream wind/music stage.

## Entry points and explicit resumptions

- `advance state context random`: one complete Main.UpdateWeather invocation, through either completion or a concrete pending callee.
- `advanceCloudLayer`: separate complete Main.updateCloudLayer (dayRate/cloudAlpha/raining/storm gates included). No implicit insertion into advance.
- `newLightning`: complete helper, including flashy-world/shimmer gate, duration/speed/decay draws and forced overrides AFTER ordinary draws.
- `areaToLight camera`: exact original GetAreaToLight arithmetic over live camera getter values. Camera.scaledPosition = unscaledPosition+translation; scaledSize = unscaledSize-2*translation in the native getter. Legacy modes use unscaled inputs.

Result retains state/random/completed events, observational `calls` (kind and exact RNG at native callee entry), and `pending : Option Pending`. Pending has a specific Request and serializable enum/data Continuation. Never rerun advance when resuming; that would tick thunder/wind and consume RNG twice. Merge each result's completed events/calls only once.

Requests:

1. `sound43 position` / `.afterThunderSound`: countdown and side-choice Next2 already occurred. Invoke actual SoundEngine.PlaySound(43,position,style1,pitch0). AudioOn LegacySoundPlayer can consume additional RNG depending on playing thunder slots, so resume with the actual resulting random. Do not resume with unchanged RNG just because the current evidence declares audioOff. Even when focus prevents playback or skipSound=true, the side-choice draw still occurs.
2. `lightTiles area` / `.afterFirstLightTiles`: flash state already advanced. Invoke real Lighting.LightTiles after its camera getter. Resume requests the SECOND light call, using live camera values again. `.afterSecondLightTiles` resumes wind/clouds. Lighting may update scene metrics and owns its render/phase/lightmap state. Pass any resulting random/context changes; this module does not fabricate lightmaps or claim all tile lighting is side-effect-free.
3. `windEntropy` / `.afterWindEntropy oldNegative resetExtreme`: first wind target draws, windCounter decrement and extremeCounter decrement already occurred. Supply the actual independent Guid.NewGuid().GetHashCode() Int32 in Context.windGuidHash, then resume. Original FastRandom algorithm is reused from released Clock.resetWindCounters, with signed hash extension. This is independent entropy, not the final windCounter value and not a reseeded Main.rand.

`events` annotate completed pure transitions (newLightningCalled/lightningStarted/windReset) or request Net7 sync. Do not call NewLightning again in response to lightningStarted: its fields/RNG are already applied. `calls` is an observational ordering receipt, not a second execution queue. Net7 call ordering/state/RNG are checked; serialized packet bytes and connected multiplayer clients are outside this release. For actual networking, execute requests at the original point with the appropriate live world state rather than treating final-state event replay as byte-level packet certification.

## Required live Context inputs

netMode/menu/background; selected application and play-when-unfocused policy; freeze-wind power and lanterns; active-player statLifeMax>=120 scan; optional fresh wind GUID hash; rainStrength/cloudAlpha/raining/dayRate; SceneMetrics center/tileY; worldSurface/rockLayer/atmosphere; remix flag; storm-music field; graveyard intensity; flashy-effects and shimmer fields; current Camera scaled/unscaled getter values and lighting mode. Context fields must be taken at the actual stage, including after a pending lighting call. No caller is authorized to invent false quiescence when a feature is live.

## Dynamic validation boundary

Canonical acceptance is 32396 complete original weather/helper calls plus720 original GetAreaToLight calls, from declared initial state and independent Lean state/RNG carry. Includes HP100/119/120/400/500, natural wind resets, natural and forced lightning, rain/cloud loops, creative/menu/net/focus/lantern gates and rate0/1/2/60 cloud-layer paths. 17664 calls are continuous across18 traces with declared game-tick advancement and no RNG reset between rows. All Float32 bits, full56 RNG and observed ordered callee entries/RNG match. 20 privately compiled/linked mutants are runtime-detected.

Audio is explicitly IsAudioSupported=false in these captures, while Sound43 itself executes its real gate. Real complete Lighting.LightTiles/ProcessArea executes on a declared empty-tile fixture with actual SceneMetrics and all four lighting phases; this does not establish arbitrary scene light propagation or GPU rendering. The managed Camera/texture/font metadata projection is declared, not a completed GPU constructor. Main is an explicit uninitialized host fixture with real referenced constructors/init methods. Net2 has real MessageBuffer/RemoteClient objects and disconnected clients; no network packet transmission is claimed. Multiplayer packet bytes, audioOn thunder-slot behavior, live rain particles, rendered lightning/rain and end-to-end GUI acceptance remain caller work.
