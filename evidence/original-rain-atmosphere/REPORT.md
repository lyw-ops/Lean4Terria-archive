# Rain / atmosphere scoped RELEASE

Two new formal modules implement source rain/music instructions and explicit resumable frame/draw protocols. There is no whole-game or full-GPU completion claim. Water Dust.NewDust, general Lighting, audioOn43, Ambience/Golf/flash/snow/sand implementations remain external typed callees, rather than constants/no-ops. Root owns integration; the existing four Clock/SlimeRain/WorldWeather/OuterWeather formal releases are byte-for-byte unchanged.

## Final code / execution evidence

- OriginalRainAtmosphere.lean SHA256 `db5a004475c35b9420a8b28ec21b0d870ded26f89ae10b9dceb9f78455ed9235`.
- OriginalRainWeatherFrame.lean SHA256 `be9e0cdaf77996ca385d73f7aa99e222677a1e69f7e32e055d68d493680cfa4b`.
- Desktop1.4.5.8 Classic original EXE SHA256 `d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`.
- `build-release/receipt.json` binds actual Lean source→private olean→private C→private object→private linked Replay. `build-release/source-snapshot.json` binds all11 dependency/driver source copies against the recorded hashes; source current hashes matched after execution. No shared Lake build outputs or GUI are used.
- `positive-results.json`, `EVIDENCE.json`: **8,830 checked native calls/slices/prefixes**, separated below; these are not8,830 complete frames. Float32 values compare bitwise, every relevant RNG cursor/table56 compares exactly; pools compare all751 slots byte-for-byte, including inactive/stale/sentinel fields.

| Accepted category | Count | Scope |
| --- | ---: | --- |
| Complete rain/music/focus methods | 6,684 | Original full methods; includes592 complete standalone Rain.Update calls and complete managed DrawRain without pending Dust |
| Rain.Update/DrawRain pending NewDust prefixes + postblock | 159 | Exact independently predicted request/entry RNG; real native Dust runs, returned dust is external postblock input;45 sentinel6000 returns; NO formal Dust callee/RNG completion claim |
| Cloud alpha visual scalar slices | 1,528 | Exact cloned original scalar IL, not full DoDraw/DrawSurfaceBG |
| Native host weather prefixes | 459 | 75 independent plus384 continuous/6 traces; complete original callees invoked in actual order; stops before UnpausedUpdateSeed, NOT whole DoUpdate |

All matrices and captures are bound by EVIDENCE.json. Principal corpora:1680 windy/storm hysteresis;1320 create/forced allocation;666 terrain/pressure MakeRain;2028 carried pool calls/10 traces;618 collision/quality/paused cases;170 colored-map draws plus9 negative-coordinate draws;84 true DrawRain→waterDust paths;4 active751/sentinel cases. Smoke39 and6 and a separate170-call unmodified-original draw control are also included. Repeated native executions are distinct controls, not additional unique branch coverage.

Continuous weather host traces retain all state and Main.rand without oracle backfeed. Their native complete callees naturally execute3 fresh GUID wind resets,1 new lightning and84 full LightTiles calls on the declared empty lighting fixture; their entry ordering and every stage's before/after RNG match independent predictions. Independent raw GUID hashes are exogenous entropy, never a windCounter result. General external actor changes must be supplied through pending/resume; the quiescent native host fixture has a real positive6000 ambience timer (decreased by dayRate), empty forced ambience queue/flash data and no golf ball. It does not stand in for general ambience implementation. Source postweather continuation order is typed but its external callees are not implemented/dynamically accepted here.

## Rendering / native projection declaration

Main.DrawRain itself and actual FNA SpriteBatch.Begin/Draw/PushSprite/GenerateVertexInfo execute, deferred managed queues only. Each declared host step drains numSprites to0; GPU End is never invoked. Texture/asset projections have real XNB-bound Rain dimensions168×42 and actual AssetRepository entries, but no hardware texture/pixel proof. Sprite fields, color operations, queue counts and source call ordering are checked. CaptureManager uses the previously approved managed inactive CaptureCamera projection, not completed GPU CaptureCamera construction. Lighting.Initialize/GetColor are real methods; tests use declared empty or explicit gradient LightMap data/brightness. This is not general Lighting or full GUI acceptance.

Private observation variants retain EVERY original instruction object and algorithm. Observe.cs adds entry logging and dup of actual GUID hash / actual Rain.NewDust return stack value; original values remain on stack. ObserveFna.cs adds entry logging to the scalar9arg Draw; full original method still runs. Every run has exact observation-cil-diff/fna-diff and runtime loaded-assembly SHA checks. Original files stay physically preserved. AlphaSlices.cs adds two separately named exact scalar helpers, branches leaving the selected range return; original GPU parent methods remain untouched and are not claimed executed.

Unmodified-original controls:170 DrawRain calls formally match the port without any observer;49 full original Rain.Update+real Dust executions match their observed counterparts in entire before/after/result, including Dust state and full RNG (`original-observer-parity.json`). This parity validates observer behavior; it does NOT turn the unported Dust callee into a Lean implementation. Added default input schema fields were normalized only for parity's common input comparison; all before/after/result snapshots are exact.

## Compiled / linked runtime negatives

`negative-results-final.json`: **28 distinct changed-source variants,28 detected after one fixture expansion**. All mutants compiled and linked; no compile failures counted. Initial run:27 DETECTED,1 SURVIVED. The surviving negative-coordinate division mutant exposed that the original negative fixtures truncated to exact multiples of16/zero, so floor and truncating division coincided. The original SURVIVED receipt/runtime remains. Nine fresh original native nonmultiple negative-coordinate draws passed unchanged formal code, and the SAME compiled-linked mutant executable then failed at case0. There are29 runtime attempts,28 distinct mutants,0 invalid builds. No source algorithm or native target was changed to hide the blindspot.

Faults cover windy/storm thresholds/hysteresis; focus; Single/Double quality; forced alpha cap; last allocation slot/stale alpha/style; MakeRain budget/roof/upward velocity; movement/pause/liquid flags; water type/postscale/postvelocity; draw color/shimmer/negative coordinates/draw-before-update position; dayRate0 visual slice; sentinel750 clearing; client CloudLayer, extra dayRate iteration, server music ordering, pause and focus in the frame protocol. Exact patches, source/exec hashes, compile/link commands and native failing observations are in negatives/* receipts/logs.

## Retained failures and corrections

- First draw-smoke native initialization entered cold GPU CaptureManager construction; failure retained. Corrected actual manager bootstrap with managed inactive camera projection; no exception swallowed/target replacement.
- First MakeRain terrain corpus lacked actual Initialize_TileAndNPCData2, leaving tileSolid0 false; independent replay failed at case162. Initialized original Data2, recaptured all666 cases, accepted only second corpus. Original failed corpus/replay retained.
- First mixed Make→Draw replay missed the declared host queue drain on Make steps of a draw-enabled fixture. Driver corrected to mirror declared drain; independent pool and RNG algorithms unchanged; failed trace retained.
- First protocol-trace JSON used an array where TraceSpec.steps is an integer; failed capture retained; corrected separate input/capture.
- Private driver compile/layout errors remain in build logs. An early fast rebuild enumerated objects before generating Replay.o and linked Lean's default main instead of the driver; runtime panics in replay-*-third.log caught it. Helper now appends actual driver object explicitly; accepted full build-release uses its original explicit dependency+driver list. Those failures are not counted as native or negative passes.

## Integrity and integration boundary

All native runs use physical private source copies, isolated sandbox write root/private HOME, explicit original install/real-save read denial inside runtime, and before/after Terraria.exe/TerrariaServer.exe/FNA.dll hashguards. All accepted hashes match. No original install, real save, GUI, shared build, Git index, commit/push/publish/reset/clean was changed by this task. No windows were opened here. Current evidence directory is intentionally preserved.

INTERFACE.md supplies the stable leaf contract, latest native/seed/context paths and caller protocol. Root must integrate this into real world/draw state and execute unresolved callees; neither this scoped RELEASE nor its independent-method checks certify a complete playable game. Following the user's quota preference, this Codex worker stops after release; follow-up water-dust and integration work belongs to Claude/Root rather than a new Codex task.
