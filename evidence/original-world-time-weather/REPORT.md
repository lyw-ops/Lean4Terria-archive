# Weather/time stage 1 report

RELEASED for caller integration, with explicit remaining stages. No full-game or completed-tick claim.

Source desktop1.4.5.8 SHA256 d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0. Actual installed Terraria.exe, TerrariaServer.exe and FNA.dll have before/after unchanged hashes in every accepted capture/input-integrity.json. Each run physically copied private game binaries, denied writes outside its private run and denied reads of the source Terraria installation and real saves. No game method was replaced or edited. Complete original methods execute via reflection on the uninitialized Main fixture plus real constructors/resources described in source/WeatherProbe.cs. No GPU window was opened.

## Positive execution

- capture-vr3xidrq/native.json: 7540 independent complete original calls. HP100/119/120/140/141/400/500, defense0/8/9/10, rain thresholds/timers/forever, luck/coin/anniversary/good/remix, slime start/stop/expiry/negative cooldown, sandstorm wind thresholds, timers, dayRate0/1/3 and severity. Actual Main.UpdateTime runs its full body; entry rate0/2 is recomputed to the default1 by the actual initialized/reset creative power manager.
- capture-o6s51wa7/native.json: 19 independently initialized continuous traces, 8384 full original calls. Within a trace the original RNG and state carry without reseeding. Dry HP100/120/400/500, natural rain seed224892, natural slime seed66554, expiry+420-warning, negative cooldown crossing, rain expiry/forever/freeze, sandstorm ends, entry-rate0/2, night rain, and repeated helper sequences.
- capture-nhtiuaxz/native.json: 18 complete StartRain calls across 5183999/5184000/5184001 and active/inactive rain. This closes the initially preserved permanent-rain test blind spot.

15942 accepted calls total, not 15942 game ticks. Both pure-weather Replay and the new staged ClockReplay were privately compiled to C/objects and linked. Stage-release replay logs all pass: stage-release-matrix.log (7540), stage-release-continuous.log (8384), stage-release-forever.log (18). Every checked step compares all recorded weather/slime/sandstorm timer/flag fields, Float32/Float64 BITS and the entire56 RNG table/cursor. Trace replay starts from declared initial inputs only, independently carries Lean state/RNG and reads native output solely as assertions. No oracle state is fed back.

Full-method fixtures are netMode0/dedServ=false, one active player at slot1, no NPC actors, no dawn/dusk crossing, and declared inactive unrelated runtime events. Real CreativePowerManager.Initialize+Reset, game mode setter, PylonSystem ctor, actual filter registrations and asset metadata, SlimeSky.OnLoad/Generate/Activate and real Mouse_Text/font language chat layout are used. Early cold-resource failures and incorrect zero TargetTimeRate initialization are preserved; no exception was swallowed to make an accepted run pass. Scope is inner weather and its staged clock interface, not generic complete Main.UpdateTime for all world events.

## Compiled runtime negative controls

15 mutated formal sources were separately privately compiled and linked and then run. All15 are runtime-detected over the combined corpus. `negative-controls/results.json` intentionally retains the first run where the forever-duration-skipping mutant SURVIVED. Adding real native permanent-rain StartRain cases, without changing the mutant or production implementation, detects that same binary. Final combined result: negative-controls/results-after-native-blindspot-closure.json. Compilation/link failures are never counted as detections. Other mutants cover HP120 eligibility, negative-slime busy state, strict readiness life/defense, cooldown range, expiry, warning cadence, forced-coin luck ordering, sand duration/wind/rate loop/intent draw and severity Float32 arithmetic.

## Parser and known boundaries

ClockSaved was privately compiled/linked using the same formal closure and printed fields matching the independent Python WLD parser and the existing decoded Header for seed42_small.wld; truncation and invalid negative angler list are rejected (`saved-parser.log`, build-saved-fixed/driver-fixed-commands.json). Historical failed driver elaborations remain in build logs. This is raw-format QA, not executing LoadWorld restoration.

Town scheduling in the new Clock interface is a hand translation of fresh original CIL; original actor callees are explicit pending requests. Their general actor/native execution is NOT certified by the weather corpus. No pending actor method is treated as completed. The actual Cultist/Birthday/Lantern/DD2/credits/logs/pylons/MoonLord/tax/phase/town-census hooks remain caller-owned stages. New high-life dawn/dusk can trigger Eye/blood moon and must not be represented by the legacy HP100 phase assumptions.

Outer Main.UpdateWeather rainy/thunder/lightning/cloud/wind paths and save-restoration effects remain outstanding. This release unblocks a correct higher-life/rain/slime stateful caller from using the new prefix and sandstorm methods, but old Root Forest .weather boundary remains until Root integrates them. Visual sky, hostile slime spawns, weather audio, general multiplayer/creative behavior, town actors, game-loop tests and actual rainy imported-save QA require caller work. Static CIL is not counted as dynamic passing.

No GUI, real save, original installation, Git index, commit/push/publish, or shared .lake/build was changed by this task.
