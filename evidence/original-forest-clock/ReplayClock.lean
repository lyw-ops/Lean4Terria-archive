import Lean.Data.Json
import Lean4Terria.OriginalForestClock

open Lean Lean4Terria OriginalForestClock

private def field (j : Json) (key : String) := j.getObjValD key
private def int (j : Json) := j.getInt?.toOption.getD 0
private def nat (j : Json) := (int j).toNat
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def flag (j : Json) := j.getBool?.toOption.getD false
private def time (j : Json) : Float := j.getNum?.toOption.map JsonNumber.toFloat |>.getD 0

private def check [BEq α] [Repr α] (path : String) (actual expected : α) : IO Unit :=
  unless actual == expected do
    throw (IO.userError s!"{path}: Lean {repr actual}, native {repr expected}")

private def clockOf (j : Json) : Clock :=
  ⟨time (field j "time"), flag (field j "day"), nat (field j "moon")⟩

private def crittersOf (j : Json) : CritterChances :=
  ⟨nat (field j "fireFlyChance"), nat (field j "fireFlyFriendly"), nat (field j "fireFlyMultiple"),
    nat (field j "stinkBugChance"), nat (field j "butterflyChance")⟩

private structure NativeRng where
  index : Nat
  table : Array Int
  deriving BEq, Repr

private def rngOf (j : Json) : NativeRng :=
  ⟨nat (field j "index"), (arr (field j "table")).map int⟩

private def nativeSamples (state : NativeRng) : Array Int := Id.run do
  let mut table := state.table
  let mut samples := #[]
  for i in [:55] do
    let x := (state.index + i) % 55 + 1
    let y := (x + 20) % 55 + 1
    let sample := table[x]! - table[y]!
    let sample := if sample == 2147483647 then sample - 1
      else if sample < 0 then sample + 2147483647 else sample
    table := table.set! x sample
    samples := samples.push sample
  return samples

private def samples (random : UnifiedRandom) : Array Int := Id.run do
  let mut random := random
  let mut values := #[]
  for _ in [:55] do
    let (value, next) := random.nextInt
    random := next
    values := values.push value
  return values

private def rngMatches (tag : String) (random : UnifiedRandom) (native : Json) : IO Unit :=
  check tag (samples random) (nativeSamples (rngOf native))

private def skip (random : UnifiedRandom) (count : Nat) : UnifiedRandom := Id.run do
  let mut random := random
  for _ in [:count] do random := random.nextInt.2
  return random

private def checkTable (tag : String) (chances : CritterChances) (captured : Json) : IO Unit := do
  check (tag ++ " critter denominators") chances (crittersOf captured)
  check (tag ++ " gold denominator") goldCritterChance (nat (field captured "goldCritterChance"))

private def replayTicks (label : String) (rows : Array Json) (initial : Clock)
    (chances : CritterChances) (initialTimeRng : UnifiedRandom) (timeDraws : Array Nat)
    (transition : Transition := .none) (duskTap : Json := Json.null) :
    IO (Clock × CritterChances × UnifiedRandom) := do
  let mut clock := initial
  let mut chances := chances
  let mut timeRng := initialTimeRng
  for (row, i) in rows.zipIdx do
    let tag := s!"{label} {i + 1}"
    check (tag ++ " stage at spawn") clock (clockOf (field row "spawn"))
    check (tag ++ " stage after spawn") clock (clockOf (field row "afterSpawn"))
    check (tag ++ " stage before UpdateTime (after NPCs)") clock (clockOf (field row "beforeTime"))
    check (tag ++ " cursor before time") (rngOf (field row "timeRngBefore")).table.size 56
    rngMatches (tag ++ " UpdateTime stream on entry") timeRng (field row "timeRngBefore")
    checkTable (tag ++ " before UpdateTime") chances (field row "crittersBeforeTime")
    let rate := nat (field (field row "afterTime") "dayRate")
    check (tag ++ " effective rate") rate 1
    let (after, event) := advance clock
    check (tag ++ " phase crossing") event (if i == 2 then transition else .none)
    check (tag ++ " stage after UpdateTime") after (clockOf (field row "afterTime"))
    clock := after
    -- The measured weather and event draws are supplied only for the
    -- UpdateTime RNG audit. The pure clock does not read any draws.
    if event == .dusk then
      timeRng := skip timeRng 4
      rngMatches (tag ++ " entry to setFireFlyChance") timeRng (field duskTap "before")
      let (fresh, random) := rollCritters timeRng
      chances := fresh
      timeRng := random
      rngMatches (tag ++ " end of setFireFlyChance") timeRng (field duskTap "after")
      timeRng := skip timeRng 2
    else
      let count := if timeDraws.size == 1 then timeDraws[0]! else timeDraws[i]!
      timeRng := skip timeRng count
    checkTable (tag ++ " after UpdateTime") chances (field row "crittersAfterTime")
    rngMatches (tag ++ " UpdateTime stream on exit") timeRng (field row "timeRngAfter")
    check (tag ++ " SpawnNPC untouched by UpdateTime") (rngOf (field row "spawnRng"))
      (rngOf (field row "spawnRngAfterTime"))
  return (clock, chances, timeRng)

private def dryWeatherOf (j : Json) : DryWeather :=
  let f := field j
  let f32 (name : String) := Float32.ofBits (nat (f name)).toUInt32
  {
    windTarget := f32 "windSpeedTarget", windCurrent := f32 "windSpeedCurrent"
    windCounter := int (f "windCounter"), extremeWindCounter := int (f "extremeWindCounter")
    weatherCounter := int (f "weatherCounter")
    cloudBackground := ⟨f32 "cloudBGActive", f32 "cloudBGAlpha"⟩
    clouds := int (f "numClouds"), pendingClouds := int (f "numCloudsTemp") }

private def dryConditions (tag : String) (observed : Json) : IO Unit := do
  let f := field observed
  for feature in #["raining", "slimeRain", "sandstorm", "halloween", "xMas", "_shouldUseWindyDayMusic"] do
    check (tag ++ " " ++ feature) (flag (f feature)) false
  for gauge in #["maxRaining", "cloudAlpha", "thunderDelay", "lightning", "lightningSpeed", "ladyBugRainBoost"] do
    check (tag ++ " " ++ gauge) (int (f gauge)) 0

private def replayWeather (weatherFile : String) (worldSeed : Int) (original : Array Json)
    (expectedCritters : CritterChances) : IO Unit := do
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile weatherFile))
  let rows := arr (field data "frames")
  check "ordinary weather frame count" rows.size original.size
  let mut weather := dryWeatherOf (field data "load")
  let mut slimeRainTime := time (field (field data "load") "slimeRainTime")
  let mut clock := clockOf (field data "clock")
  let mut timeRandom := UnifiedRandom.seed worldSeed
  let mut weatherRandom := UnifiedRandom.seed worldSeed
  let lifeMax := nat (field data "lifeMax")
  for (row, i) in rows.zipIdx do
    let tag := s!"weather opening {i + 1}"
    let (afterWeather, nextWeatherRandom) ← match advanceDryWeather weather weatherRandom with
      | .ok result => pure result
      | .error boundary => throw (IO.userError s!"{tag} outer boundary {repr boundary}")
    let observed := field row "afterWeather"
    check (tag ++ " cloud, wind and weather state") afterWeather (dryWeatherOf observed)
    rngMatches (tag ++ " outer Main.rand") nextWeatherRandom (field row "weatherRng")
    dryConditions tag observed
    check (tag ++ " SpawnNPC RNG unchanged by outer weather") (rngOf (field row "spawnRng"))
      (rngOf (field original[i]! "spawnRng"))
    let inputs : DryTimeInputs := { windCurrent := afterWeather.windCurrent, slimeRainTime,
                                    lifeMax, travelTownCount := 1 }
    let (advanced, remainingRainTime, nextTimeRandom) ← match advanceDryTime clock inputs timeRandom with
      | .ok result => pure result
      | .error boundary => throw (IO.userError s!"{tag} UpdateTime boundary {repr boundary}")
    let observedTime := field row "afterTime"
    check (tag ++ " clock after UpdateTime") advanced (clockOf (field row "clock"))
    check (tag ++ " slime-rain cooldown") remainingRainTime (time (field observedTime "slimeRainTime"))
    check (tag ++ " wind and weather unchanged by UpdateTime") afterWeather (dryWeatherOf observedTime)
    rngMatches (tag ++ " UpdateTime stream") nextTimeRandom (field row "timeRng")
    checkTable (tag ++ " SpawnNPC critter inputs") expectedCritters (field row "critters")
    clock := advanced
    weather := afterWeather
    weatherRandom := nextWeatherRandom
    slimeRainTime := remainingRainTime
    timeRandom := nextTimeRandom
  let season := field data "season"
  let inputs : DryTimeInputs := { windCurrent := weather.windCurrent, slimeRainTime,
                                  lifeMax, travelTownCount := 1 }
  check "original forced seasonal flags" (flag (field season "halloween"), flag (field season "xMas")) (true, true)
  for inputs in #[{ inputs with halloween := flag (field season "halloween") },
                   { inputs with christmas := flag (field season "xMas") }] do
    match advanceDryTime clock inputs timeRandom with
    | .error .season => pure ()
    | _ => throw (IO.userError "Expected to stop at the seasonal boundary")
  IO.println s!"{rows.size} frames of outer cloud/wind/weather and UpdateTime draws matched without fixed skips."
  IO.println s!"Final pending clouds {weather.pendingClouds}, weather counter {weather.weatherCounter}, slime-rain time {slimeRainTime}."
  IO.println "SpawnNPC stayed identical to the original opening. Native Halloween and Christmas flags tested at the boundary."

private def replay (worldFile captureFile loadFile weatherFile : String) : IO Unit := do
  let source ← IO.FS.readBinFile worldFile
  let archive ← IO.ofExcept (OriginalWorld.decodeArchive source)
  let saved ← IO.ofExcept (readSaved source archive.terrain.header)
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile captureFile))
  let loaded := field data "loaded"
  check "saved clock" saved.clock (clockOf (field loaded "clock"))
  check "temporary load clock" (saved.clock.time, saved.clock.dayTime)
    (time (field loaded "tempTime"), flag (field loaded "tempDay"))
  check "after native Player.Spawn" saved.clock (clockOf (field data "spawned"))
  check "tenth anniversary flag" saved.tenthAnniversary (flag (field loaded "anniversary"))
  let loadSeed := int (field data "loadSeed")
  let load := UnifiedRandom.seed loadSeed
  rngMatches "before LoadWorld" load (field data "loadBefore")
  let draws := (arr (field data "loadDraws")).map nat
  check "main RNG draw counts around setFireFlyChance" draws #[2, 8, 1]
  let loader ← IO.ofExcept (Json.parse (← IO.FS.readFile loadFile))
  let fields := field loader "data"
  let (background, afterHeader) := rollCloudBackground (int (field fields "savedCloudBGActive")) load
  check "cloud-background timer and alpha" (background.active, background.alpha)
    ((time (field fields "cloudBGActive")).toFloat32, (time (field fields "cloudBGAlpha")).toFloat32)
  let loadTap := field data "loadTap"
  rngMatches "setFireFlyChance entry during load" (afterHeader.next 3600 18000).2 (field loadTap "before")
  let (weather, afterLoad) := finishOrdinaryLoad afterHeader saved.tenthAnniversary
  let chances := weather.critters
  check "weather counter after liquids" weather.weatherCounter (nat (field fields "weatherCounter"))
  checkTable "load" chances (field loaded "critters")
  rngMatches "setFireFlyChance exit during load" afterLoad (field loadTap "after")
  let (ambienceDelay, afterHooks) := rollAmbienceDelay afterLoad saved.tenthAnniversary
  check "ambience WorldLoaded timer" ambienceDelay (nat (field fields "ambienceDelay"))
  rngMatches "after WorldLoaded hook" afterHooks (field data "loadAfter")
  IO.println s!"Load weather: cloud background {repr background}, counter {weather.weatherCounter}, ambience {ambienceDelay}."
  let worldSeed := OriginalWorld.numericSeed archive.terrain.header.seed
  let worldRng := UnifiedRandom.seed worldSeed
  rngMatches "initial SpawnNPC" worldRng (field data "spawnInitial")
  rngMatches "initial UpdateTime" worldRng (field data "timeInitial")

  let frames := arr (field data "frames")
  replayWeather weatherFile worldSeed frames chances
  check "number of opening frames" frames.size 534
  let (after, chances, rng) ← replayTicks "opening" frames saved.clock chances worldRng #[3]
  check "opening end" after.time 14034.0
  let rabbit := arr (arr (field frames[147]! "slots"))[0]!
  let slime := arr (arr (field frames[533]! "slots"))[1]!
  check "rabbit in slot 2 at frame 148" (flag rabbit[0]!, int rabbit[1]!) (true, 46)
  check "green slime in slot 3 at frame 534" (flag slime[0]!, int slime[1]!) (true, -3)
  IO.println s!"Load seed {loadSeed}: clock 13500, load entry and exit samples matched, draw counts {draws}."
  IO.println s!"Daytime critter denominators: {repr chances}, gold {goldCritterChance}."
  IO.println "534 opening frames: time, phase, moon and critters matched around the spawn/NPC/time phases."
  IO.println "Both named streams start at the world seed. UpdateTime used 1602 samples; SpawnNPC was unchanged by the time stage."

  let dusk := arr (field data "dusk")
  let (after, chances, rng) ← replayTicks "dusk" dusk { after with time := 53998 } chances rng #[1, 1, 11, 1]
    .dusk (field data "duskTap")
  let dawn := arr (field data "dawn")
  let (after, _, _) ← replayTicks "dawn" dawn { after with time := 32398 } chances rng #[1, 1, 3, 3] .dawn
  check "first tick after dawn" after (⟨1, true, 1⟩ : Clock)
  IO.println "Dusk: at 54000 still day, then night at 0 with a reroll. Dawn: at 32400 still night, then day at 0 with the same critter table."
  for row in arr (field data "seeded") do
    let seed := int (field row "seed")
    let tag := s!"direct seed {seed}, anniversary {flag (field row "anniversary")}"
    let random := UnifiedRandom.seed seed
    rngMatches (tag ++ " initial") random (field row "before")
    let (result, random) := rollCritters random (flag (field row "anniversary"))
    checkTable tag result (field row "critters")
    rngMatches (tag ++ " final") random (field row "after")
  IO.println s!"{(arr (field data "seeded")).size} direct native seeded calls matched."

private def fullRngMatches (tag : String) (rng : UnifiedRandom) (capture : Json) : IO Unit := do
  let (table, cursor) := rng.state
  let observed := rngOf capture
  check (tag ++ " cursor") cursor observed.index
  check (tag ++ " table") (table.map Int32.toInt) observed.table

private def replayExtended (worldFile captureFile : String) : IO Unit := do
  let source ← IO.FS.readBinFile worldFile
  let world ← IO.ofExcept (OriginalWorld.decodeArchive source)
  let saved ← IO.ofExcept (readSavedWeather source world.terrain.header)
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile captureFile))
  let observedLoad := field data "loaded"
  let loadSeed := (field data "loadSeed").getInt?.toOption.getD 20261117
  let beforeLoad := UnifiedRandom.seed loadSeed
  let (background, afterFlags) := rollCloudBackground saved.cloudBackgroundActive beforeLoad
  let (loaded, afterCritters) := finishOrdinaryLoad afterFlags
  let loadHash := Int32.ofInt (int (field (field data "initialReset") "hash"))
  let loadedWeather := dryWeatherFromLoad saved background loaded loadHash
  check "weather reconstructed from archive, load RNG and initial GUID hash" loadedWeather (dryWeatherOf observedLoad)
  checkTable "loaded critter chances" loaded.critters (field data "critters")
  let residents := #[ (true, 37, true), (true, 22, true) ]
  for key in #["savedResidents", "finalResidents"] do
    check key ((arr (field data key)).map fun row =>
      (flag (field row "active"), int (field row "type"), flag (field row "townNPC"))) residents
  let initial := field data "initial"
  let mut weather := { loadedWeather with weatherCounter := int (field initial "weatherCounter") }
  if flag (field data "simultaneous") then
    weather := { weather with windCounter := 3, extremeWindCounter := 1, cloudBackground.active := -3 }
  check "initial scenario weather" weather (dryWeatherOf initial)
  let mut timeRandom := UnifiedRandom.seed (OriginalWorld.numericSeed world.terrain.header.seed)
  let (ambienceDelay, afterAmbience) := rollAmbienceDelay afterCritters
  check "native server world-loaded ambience delay" ambienceDelay 5325
  -- The headless server hook runs before the probe's Player.Spawn.
  -- Spawn's RabbitOrderFrameHelper.Reset draws these two values on Main.rand.
  let afterSpawn := ((afterAmbience.next 1 4).2.next 180 3600).2
  let mut random := if flag (field data "outerFromLoad") then afterSpawn else timeRandom
  fullRngMatches "initial isolated outer stage" random (field data "initialOuter")
  fullRngMatches "initial UpdateTime" timeRandom (field data "initialTime")
  let mut clock := clockOf (field data "clock")
  let lifeMax := nat (field data "lifeMax")
  let mut slimeRainTime := time (field observedLoad "slimeRainTime")
  let rows := arr (field data "frames")
  let mut windEvents := #[]
  let mut weatherEvents := #[]
  for (row, index) in rows.zipIdx do
    let tick := index + 1
    let tag := s!"weather tick {tick}"
    let reset := field row "fastReset"
    let windGuidHash := if reset == Json.null then none else some (Int32.ofInt (int (field reset "hash")))
    if windGuidHash.isSome then
      check (tag ++ " extreme reset argument") (decide (weather.extremeWindCounter ≤ 1)) (flag (field reset "extreme"))
      windEvents := windEvents.push tick
    if weather.weatherCounter ≤ 1 then weatherEvents := weatherEvents.push tick
    check (tag ++ " wind reset needed") windGuidHash.isSome (decide (weather.windCounter ≤ 1))
    let (nextWeather, nextRandom) ← match advanceDryWeather weather random { windGuidHash, hasLifeCrystal := lifeMax ≥ 120 } with
      | .ok result => pure result
      | .error boundary => throw (IO.userError s!"{tag} {repr boundary}")
    let observed := field row "afterWeather"
    dryConditions tag observed
    let expected := dryWeatherOf observed
    check (tag ++ " weather state") nextWeather expected
    check (tag ++ " wind/cloud Float32 bits")
      (nextWeather.windTarget.toBits, nextWeather.windCurrent.toBits,
        nextWeather.cloudBackground.active.toBits, nextWeather.cloudBackground.alpha.toBits)
      (expected.windTarget.toBits, expected.windCurrent.toBits,
        expected.cloudBackground.active.toBits, expected.cloudBackground.alpha.toBits)
    fullRngMatches (tag ++ " outer Main.rand") nextRandom (field row "outerRng")
    let inputs : DryTimeInputs := { windCurrent := nextWeather.windCurrent, slimeRainTime, lifeMax, travelTownCount := 1 }
    let (advanced, remaining, nextTimeRandom) ← match advanceDryTime clock inputs timeRandom with
      | .ok result => pure result
      | .error boundary => throw (IO.userError s!"{tag} UpdateTime {repr boundary}")
    check (tag ++ " UpdateTime clock") advanced (clockOf (field row "clock"))
    check (tag ++ " UpdateTime slime-rain cooldown") remaining (time (field row "slimeRainTime"))
    check (tag ++ " after UpdateTime remains dry") (flag (field row "raining"), flag (field row "sandstorm")) (false, false)
    fullRngMatches (tag ++ " UpdateTime stream") nextTimeRandom (field row "timeRng")
    weather := nextWeather
    random := nextRandom
    clock := advanced
    timeRandom := nextTimeRandom
    slimeRainTime := remaining
  IO.println s!"{rows.size} continuous native weather/UpdateTime frames matched. Wind reset ticks {repr windEvents}, weather timer reset ticks {repr weatherEvents}."
  IO.println s!"Loaded weather from .wld and original load RNG. Retained Old Man and Guide in native slots 0 and 1."

def main (args : List String) : IO Unit := do
  match args with
  | ["--extended", world, capture] => replayExtended world capture
  | [world, data, load, weather] => replay world data load weather
  | _ => throw (IO.userError "Expected the source .wld and native clock recording")
