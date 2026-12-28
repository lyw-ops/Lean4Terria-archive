# Stage 1 caller contract (RELEASED)

All paths below are relative to the repository root. Source hashes are in `RELEASE.json`.

`OriginalSlimeRain.lean` implements StartSlimeRain, StopSlimeRain, the timer prefix, and UpdateSlimeRainWarning. `OriginalWorldWeather.lean` implements rainfall/coin-rain/King-Slime-readiness and the complete Sandstorm.UpdateTime + helper state/RNG contracts. These are inner Main.UpdateTime stages. The rainy/thunder/cloud/wind outer Main.UpdateWeather is a separate caller obligation.

## Order and resumable data

Persist `OriginalForestClock.WorldTimeState`: clock, Rain, SlimeRain.State, Sandstorm, and the entire UnifiedRandom state (56-entry table and cursor). Floats should be serialized by Float32/Float64 bits, not decimal-roundtrip guesses. A seed alone does not restore an advanced RNG.

1. `beginWorldTime state entry effectiveDayRate`: exact rain/slime prefix uses ENTRY dayRate and clock; clock then adds the caller's UpdateTimeRate result. Returns state/events with `next = .worldEventHooks`. It deliberately retains the current day/night flag and potentially >54000/>32400 raw time; phase changes occur later in Main.UpdateTime.
2. Caller runs CultistRitual.UpdateTime, BirthdayParty.UpdateTime, LanternNight.UpdateTime, preserving their state/RNG and providing actual live results. An unsupported hook is pending work, not a completed tick.
3. `advanceWorldTimeSandstorm state live`: live.dayRate is the effective new rate; live.windCurrent etc reflect the hook results. Returns `.postSandstormHooks`.
4. Caller runs DD2, credits, mystic logs, pylons, Moon Lord effects/countdown and taxes in actual order.
5. `advanceWorldTimeWarning state netMode`: one warning tick, independent of dayRate; skipped on netMode1. Returns `.townChecks`.
6. `advanceTownTime state inputs`: schedules merchant/homeless processing. A rare callee produces `pending : Option PendingTownTime`, carrying `.call` and data `.continuation`; no preceding state/RNG is discarded. `next = .townChecks` while pending. Execute the callee, then call `resumeTownTime` with its resulting state/RNG. Travel continuation runs homeless scheduling only after the travel callee. Empty nightly homeless unspawn scans can return immediately only when no live NPC has homelessDespawn.
7. `.phaseEvents` means phase/boss/meteor and town-census processing is next. It does NOT mean the tick is complete. Root must implement/resume those phases. Never call the old `advanceForestTime` on this already-advanced state: it advances time, slime timers and sandstorm RNG again.

The old `advanceForestTime`, `advanceDryTime`, `advanceDryWeather` APIs and their guards remain unchanged for their previously validated legacy dry/HP100 caller. This release is not a blanket deletion of those guards.

## Root supplied fields

`OriginalWorldWeather.Context` needs actual netMode/menu, entry/effective dayRate at the appropriate stage, clock day/time, windCurrent, hard/expert flags, remix/surface/anniversary/good/lowTiles flags, downedSlimeKing, worldWidth, myPlayer, freeze-rain power and lantern flags. `busyInvasion` is bloodMoon/eclipse/snowMoon/pumpkinMoon/invasion/DD2 ONLY; do not include a stale slime timer. The live slime time, including NEGATIVE cooldown, is tested after the timer update.

Supply actual active players in slot order 0..<255 with unmodified statLifeMax, defense and luck Float32. Rain eligibility starts at lifeMax>=120. King Slime readiness is lifeMax>140 AND defense>8. Highest luck keeps the first tie. Coin rain evaluates RollLuck even with forceCoin=true. Defense/luck cannot be constants on an imported geared character.

Persist all Rain fields: active/time/strength/oldStrength/coinRain/cloudBackgroundActive/cloudAlpha/clouds/ladyBugBoost. Share cloud/wind values with the outer weather stage instead of maintaining divergent copies. Persist all slime fields, including kills/warningTime/warningDelay, and sandstorm active/timeLeft/severity/intendedSeverity.

Town inputs: effective dayRate; actual IsFastForwardingTime; actual WorldGen.GetWorldUpdateRate; NPC.travelNPC; count of active townNPCs excluding types37 and453; presence of active homelessDespawn actors. Merchant/homeless callees need actor slots, player positions, inventories/unlocks, housing/census/progression and their own live state; this module does not fabricate that state. Pending requests are spawnTravelNPC/unspawnTravelNPC/spawnHomelessNPC/unspawnHomelessNPC. NPC.travelNPC is cleared after the travel branch exactly as in CIL.

UI effects are explicit events: rain changes/coin rain, world sync, slime sky activate/deactivate/server start request, warning(start/end), sandstorm changes. Caller must apply actual chat/sky/network/render effects as appropriate. The no-GPU native harness executes the REAL sky generation/activation, chat wrapping and filters against real asset metadata, but does not establish a rendered-game sky or live audio acceptance.

## Save import

`readSavedWorldWeather bytes header` reads RAW v326 flags, including rain duration/intensity and the variable-offset sandstorm block omitted by the general Header. It validates angler/banner/party list bounds. It is a parser, not LoadWorld's restoration behavior. Root still needs WorldFile.SetOngoingToTemps/FixEndlessRainWorlds and positive-slime load StartSlimeRain(false) ordering. `readSavedWeather` remains unchanged. Parser QA is independently checked against the existing Python WLD parser and the general Header, plus truncation/negative-list rejection; it is NOT a dynamic original LoadWorld acceptance.
