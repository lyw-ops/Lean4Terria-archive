# OriginalWorldTimePhase — staged release, 2026-11-19

Owns `Lean4Terria/OriginalWorldTimePhase.lean` and the four new submodules below it. Existing Clock / WorldWeather / SlimeRain and all Forest / Session / Desktop callers remain unchanged by this task. This is a **phase helper release**, not acceptance of full Main.UpdateTime or the full game.

## Entry and state

```lean
advance (state : State) (context : Context) (entryTime : Float) : Except String Step
resume (pending : Pending) (stateAfterCallee : State) (refreshedContext : Context)
  (receipt : Receipt) : Except String Step
```

Call `advance` only after `OriginalForestClock`'s staged API reaches `.phaseEvents`: all weather/event hooks and stage-one travel/homeless town checks have actually completed. `state.world` is that resulting `WorldTimeState`, including its one Main.rand generator and the **already advanced** clock. `entryTime` is original UpdateTime local1, before the one time addition. Do not call the old `advanceForestTime`, `advanceDryTime`, `beginWorldTime`, or add dayRate again on this state. Old legacy HP100 guards were deliberately not removed.

Persist every `State` field, including scheduled Eye/mech/meteor flags, meteor ambience latch, meteor shower count, day/night cooldowns, town counter / priority / eligibility array, angler fields, starfall / critter state, seasonal flags, party/lantern state, Mystic Log state, and the embedded weather/clock/RNG. Defaults describe a new fixture; they are **not an archive-import policy**. `normalEventsBlocked` stores the original local boolean across nested callbacks; it is recomputed only at phase entry. Despite its source method name, `ShouldNormalEventsBeAbleToStart=true` means ordinary events are blocked.

`Step.complete=false,pending=some ...` is a real suspension. Adopt its advanced state/RNG and consume its effects once, execute the requested actual callee, retain every resulting global/actor/terrain/other-RNG change in the caller's owning state, then call `resume` with its resulting phase projection and refreshed context. Repeat until complete. A caller lacking the callee must preserve the pending state as an explicit boundary; it cannot return complete, reset to pre-phase state, substitute a false result, or proceed to NPC/world phases. `Except.error` also must remain visible. Effects already consumed before a pending call are not re-emitted by resume.

Day branch still performs SpawnTownNPCs **after** a dusk transition. Night branch still performs HandleMeteorFall **after** a dawn transition; it does not run daytime census on that invocation. Finish alone updates tileBlockLight[718] to `!dayTime`.

## Required caller inputs

* Supply live actual progression/seed/event flags, hardmode, altar/lowTiles status, surface presence, dimensions, surface/rock levels, dungeon and spawn coordinates. No life cap / defense approximation is present. `Context` intentionally requires these flags, rather than supplying false guards.
* Supply physical player slots 0..<255 and NPC slots 0..<Main.maxNPCs in order, with stable indices, real active/dead/town/boss/homeless/aiStyle/town-pet fields. `Player.lifeMax` means **statLifeMax**, `lifeMax2` means statLifeMax2; defense is actual statDefense; y is position.Y Float32; **townNPCs is Int**, not a zone Bool or rounded float. `canSpawnEnemiesNear` and `anyDanger` must come from equivalent real predicates.
* Supply actual `WorldGen.GetWorldUpdateRate()` result (including FreezeTime and cap24), not dayRate. Census increments by one call and compares with integer `7200 / rate`. Net1/rate<=0 skips it.
* Inventories contain actual slots0..<58. Item metadata includes actual ammo/useAmmo, dye and ItemID.Sets.ItemsThatCountAsBombsForDemolitionistToSpawn result. `effectiveDyes` is GetEffectiveDye(0..9), including favored other loadouts, not merely raw player.dye. Misc dyes use0..<5. Player dead does not disqualify these active-player town eligibility scans. Merchant arithmetic uses original Int32 wrap and early threshold5000.
* `Progress.unlocked` stores **NPC IDs**, not item IDs, for the true original unlock flags:17 merchant,18 nurse,19 arms dealer,38 demolitionist,207 dye trader,208 party girl,663 princess;670 blue,678 green,679 old,680 purple,681 rainbow,682 red,683 yellow,684 copper town slimes. Other progression/pet flags have named fields.
* `Context.surface` is actual `Main.isThereAWorldSurface` (worldSurface>50), and `lowTiles` is actual WorldGen.Skyblock.lowTiles. `bossesKeepSpawning = good && dontStarve && !anniversary`; `mechdusa = remix && good`, from fresh original getters.
* `State.crimson` is persistent and can toggle on drunk-world dawn; `Context.crimson` only describes the initial/current world input and is not substituted for the evolving field.
* Optional `xmasCalendar` and `halloweenCalendar` represent their **separate actual DateTime.Now calls**; absence requests the actual checker. A prefilled real bestiary completion can inline that nonrandom query; absence requests `bestiaryReport`. Never put zero merely because bestiary integration is missing.
* Optional `LogGrid` exposes actual active/type/liquid/frame fields. Absence requests full Mystic Log scan. The pure scanner uses the original step3/step2 sampling and preserves duplicate top-left entries; no terrain mutation. Empty fallback grids are only valid declared empty fixtures.

## Pending call mapping

| Call | Actual invocation / caller action | Receipt and fields needed by continuation |
|---|---|---|
| updateTimeRate | Main.UpdateTimeRate after clearing the reached fast-forward flag | unit; propagate actual dayRate and refresh worldUpdateRate/context, plus all owner fields |
| scanMysticLogs | MysticLogFairiesEvent.ScanWholeOverworldForLogs; prefix already set canSpawnFairies=true, delay0 | unit; adopt actual stumps/fairyLog and all owning event state |
| checkXmas / checkHalloween | Actual Main checkers, at their original positions | unit; adopt xmas / halloween and actual calendar-dependent results |
| spawnOnPlayer p kind | NPC.SpawnOnPlayer(p,kind,0f,0f,0f,0f) | unit; retain actual actor/global effects and resulting Main.rand. Eye flag clears **after** return; twins125 then126 without a fresh boss-census veto |
| spawnMechQueen p | NPC.SpawnMechQueen(p) | unit; same full-owner contract; spawnHardBoss clears after return |
| meteorAmbience | AmbienceServer.ForceEntitySpawn(default info with skyEntityType=5,targetPlayer=-1) | unit; retain actual forced-spawn queue. Original callee itself is a list Add, no RNG |
| dropMeteor | WorldGen.dropMeteor(false) | meteorDropped actualBool; retain all terrain/streams/owner fields. Then, and only then, false causes Next(3), optionally shower Next(650,751)*4 |
| quickFindHome slot | WorldGen.QuickFindHome(slot) | unit; retain room/terrain/NPC state and priority, refresh census. Current slot is counted **after** the callee, before moving to next slot |
| bestiaryReport | Main.GetBestiaryProgressReport().CompletionPercent | bestiary actualFloat32. Five SpawnAllowed booleans and existing counts/total are already latched in continuation and cannot be recomputed after this call |
| spawnOldMan x y | NPC.NewNPC(NPC.GetSpawnSourceForTownSpawn(),x,y,37,0,0f,0f,0f,0f,255) | npcSlot actualReturn. Following effect `npcHome slot dungeonX dungeonY` means **homeless=false plus homeTileX/Y assignments**. Respect original sentinel slot if NewNPC returns it. Census remains the pre-spawn census |
| startInvasion kind | Main.StartInvasion(kind), kind1 Goblin or3 Pirates | unit; retain full invasion state outside this projection, including size/X/progress fields, all RNG, and the projected invasionType/Delay. Goblin return continues into the pirate eligibility check |

Effects are ordered requests: localized world/party/boss-event chat, achievement progression, sync7 world, sync74 angler, birthday achievement25, and Old Man home assignments. Party color is255/0/160; other colors name original ChatColors.World / BossOrEvent. NewNPC home assignments belong immediately after its return and before any later game stage. The helper returns them at the front of its effects array; Next(40) does not read those NPC fields. The owner must apply those assignments and must not treat `npcHome` as a second NPC spawn. Network/UI/achievement implementations are caller-owned; effects are not evidence of a rendered client result.

## Coverage and remaining integration

The phase coordinator, day/night setup, natural announcements, critter/starfall/angler/party/lantern state, calendar logic, census predicate/table/priority and meteor fallback are translated from local desktop CIL. Native replay covers51 continuous fixtures /7443 phase calls and16 actual external callee boundaries; see REPORT. Existing full weather and travel/homeless staged modules stay separate and read-only.

Actors, real successful meteor world generation, housing algorithms, invasion actors/state, full UpdateTimeRate, bestiary store, and GPU/network/UI implementations are **not reimplemented by this module**. Their typed continuations preserve the preceding state; Root must implement/route them before making a whole-session completion claim. Generic campaign bosses do not satisfy this contract. The 697-entry eligibility table covers eligibility, not actual arrival/AI/dialogue/rendering of those NPCs. Special-seed/hard-boss/eclipses and inventory-rich census branches are CIL translations with narrower dynamic coverage than the ordinary traces; no exhaustive all-world claim is made.

Reproduce private compilation with `python3 .lake/original-world-time-phase/build.py build-new Replay`; then invoke its binary with `release-paths.txt`. Do not use shared Lake. `build-final/receipt.json` binds the formal/dependency closure; `replay-receipt.json` binds the final replay relink; `negative-release-results.json` binds all19 compiled runtime failures against the final accepted captures.
