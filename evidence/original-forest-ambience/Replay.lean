import Lean.Data.Json
import Lean4Terria.OriginalForestAmbience

open Lean Lean4Terria OriginalForestAmbience

private def field (data : Json) (key : String) := data.getObjValD key
private def int (data : Json) := data.getInt?.toOption.getD 0
private def nat (data : Json) := (int data).toNat
private def real (data : Json) := (data.getNum?.toOption.map JsonNumber.toFloat).getD 0
private def flag (data : Json) := data.getBool?.toOption.getD false
private def array (data : Json) := data.getArr?.toOption.getD #[]
private def str (data : Json) := data.getStr?.toOption.getD ""

private def check [BEq α] [Repr α] (what : String) (lean native : α) : IO Unit := do
  unless lean == native do
    throw (IO.userError s!"{what}: Lean {repr lean}, native {repr native}")

private def checkRandom (what : String) (random : UnifiedRandom) (native : Json) : IO Unit := do
  let (table, cursor) := random.state
  check (what ++ " cursor") cursor (nat (field native "index"))
  check (what ++ " RNG table") (table.map Int32.toInt) ((array (field native "table")).map int)

private def readWeather (row : Json) : OriginalForestClock.DryWeather :=
  let f := field row
  let x := fun key => Float32.ofBits (nat (f key)).toUInt32
  { windTarget := x "windSpeedTarget", windCurrent := x "windSpeedCurrent"
    windCounter := int (f "windCounter"), extremeWindCounter := int (f "extremeWindCounter")
    weatherCounter := int (f "weatherCounter"), clouds := int (f "numClouds")
    pendingClouds := int (f "numCloudsTemp"), cloudBackground := ⟨x "cloudBGActive", x "cloudBGAlpha"⟩ }

private def readPlayer (row : Json) : Player :=
  let f := field row
  let y := Float32.ofBits (nat (array (f "position"))[1]!).toUInt32
  { slot := nat (f "whoAmI"), positionY := y, active := flag (f "active")
    desert := flag (f "ZoneDesert"), hallow := flag (f "ZoneHallow"), beach := flag (f "ZoneBeach")
    jungle := flag (f "ZoneJungle"), corrupt := flag (f "ZoneCorrupt"), crimson := flag (f "ZoneCrimson") }

private def readWorld (row : Json) (underworld : Int) : World :=
  let f := field row
  { worldSurface := real (f "worldSurface"), underworldLayer := underworld
    time := real (f "time"), dayTime := flag (f "dayTime"), dayRate := nat (f "dayRate")
    windTarget := (real (f "windSpeedTarget")).toFloat32, windyDayMusic := flag (f "IsItAHappyWindyDay")
    butterflyChance := nat (f "butterflyChance"), cloudAlpha := (real (f "cloudAlpha")).toFloat32
    hardMode := flag (f "hardMode"), eclipse := flag (f "eclipse"), tenthAnniversary := flag (f "tenthAnniversaryWorld")
    bloodMoon := flag (f "bloodMoon"), pumpkinMoon := flag (f "pumpkinMoon"), snowMoon := flag (f "snowMoon") }

private def packet (row : Json) : SkySpawn :=
  ⟨nat (field row "player"), (nat (field row "kind")).toUInt8, int (field row "seed")⟩

private def slots (data : Json) (key : String) : Array (Bool × Int × Bool) :=
  (array (field data key)).map fun row =>
    (flag (field row "active"), int (field row "type"), flag (field row "townNPC"))

private def replay (worldFile captureFile : String) : IO Unit := do
  let source ← IO.FS.readBinFile worldFile
  let archive ← IO.ofExcept (OriginalWorld.decodeArchive source)
  let saved ← IO.ofExcept (OriginalForestClock.readSavedWeather source archive.terrain.header)
  let clock ← IO.ofExcept (OriginalForestClock.readSaved source archive.terrain.header)
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile captureFile))
  let seed := int (field data "loadSeed")
  let (background, random) := OriginalForestClock.rollCloudBackground saved.cloudBackgroundActive (UnifiedRandom.seed seed)
  let (loaded, random) := OriginalForestClock.finishOrdinaryLoad random
  let loadHash := Int32.ofInt (int (field (field data "loadHash") "hash"))
  let mut weather := OriginalForestClock.dryWeatherFromLoad saved background loaded loadHash
  check "loaded weather" weather (readWeather (field data "load"))
  checkRandom "before desktop RabbitOrderFrameHelper" random (field data "beforeRabbit")
  let (rabbit, afterRabbit) := rollRabbitOrder random
  checkRandom "after desktop RabbitOrderFrameHelper" afterRabbit (field data "afterRabbit")
  let startup := desktopStart random
  check "two startup rolls" startup.rabbit rabbit
  check "initial ambience timer" startup.ambience.updatesUntilNextAttempt (int (field data "initialCountdown"))
  checkRandom "after WorldLoaded" startup.random (field data "afterWorldLoaded")
  checkRandom "outer stream kept by reference" startup.random (field data "initialOuter")
  let mut state := startup.ambience
  let mut rng := startup.random
  let mut windy := false
  let mut packets : Array (Nat × SkySpawn) := #[]
  let rows := array (field data "frames")
  let underworld := int (field data "underworldLayer")
  let lifeMax := nat (field data "lifeMax")
  let residents := #[(true, 37, true), (true, 22, true)]
  check "original saved NPC slots" (slots data "savedResidents") residents
  if seed == 20261139 then check "residents at end of the shorter native trajectory" (slots data "finalResidents") residents
  let mut frameClock := clock.clock
  for (row, i) in rows.zipIdx do
    let tag := s!"tick {i + 1}"
    let world := readWorld (field row "inputs") underworld
    check (tag ++ " clock before NPC and UpdateTime") (world.time, world.dayTime) (frameClock.time, frameClock.dayTime)
    check (tag ++ " wind target before ambience") world.windTarget.toBits weather.windTarget.toBits
    windy := windyDayMusic frameClock world.cloudAlpha weather.windTarget windy
    check (tag ++ " windy music before ambience") windy world.windyDayMusic
    let next := step state world #[readPlayer (field row "player")] rng
    check (tag ++ " countdown") next.state.updatesUntilNextAttempt (int (field row "countdown"))
    let native := (array (field row "packets")).map packet
    check (tag ++ " original packet") (next.spawn.toArray) native
    if let some spawn := next.spawn then packets := packets.push (i + 1, spawn)
    checkRandom (tag ++ " after AmbienceServer.Update") next.random (field row "ambienceRng")
    let hash := field row "windHash"
    let windGuidHash := if hash == Json.null then none else some (Int32.ofInt (int (field hash "hash")))
    let (afterWeather, afterRandom) ← match OriginalForestClock.advanceDryWeather weather next.random
        { windGuidHash, hasLifeCrystal := lifeMax ≥ 120 } with
      | .ok next => pure next
      | .error why => throw (IO.userError s!"{tag} weather boundary {repr why}")
    check (tag ++ " after-weather wind timer") afterWeather.windCounter (int (field row "windCounter"))
    check (tag ++ " after-weather weather timer") afterWeather.weatherCounter (int (field row "weatherCounter"))
    check (tag ++ " after-weather target/current")
      (afterWeather.windTarget.toBits, afterWeather.windCurrent.toBits)
      ((nat (field row "windTarget")).toUInt32, (nat (field row "windCurrent")).toUInt32)
    checkRandom (tag ++ " after UpdateWeather") afterRandom (field row "outerRng")
    weather := afterWeather
    state := next.state
    rng := afterRandom
    frameClock := (OriginalForestClock.advance frameClock world.dayRate).1
  if rows.size > startup.ambience.updatesUntilNextAttempt.toNat then
    check "natural timed spawn" packets.isEmpty false
  IO.println s!"Loader seed {seed}: Rabbit {repr rabbit}, WorldLoaded timer {startup.ambience.updatesUntilNextAttempt}"
  IO.println s!"{rows.size} continuous native ambience/weather frames. {repr packets}"
  IO.println s!"Native resident slots at end {repr (slots data "finalResidents")}."

private def replayEdges (captureFile : String) : IO Unit := do
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile captureFile))
  let underworld := int (field data "underworldLayer")
  let rows := array (field data "rows")
  for row in rows do
    let tag := str (field row "name")
    let rng := UnifiedRandom.seed (int (field row "seed"))
    checkRandom (tag ++ " input") rng (field row "before")
    let world := readWorld (field row "inputs") underworld
    let next := step ⟨int (field row "counter")⟩ world #[readPlayer (field row "player")] rng
    check (tag ++ " packet") next.spawn.toArray ((array (field row "packets")).map packet)
    check (tag ++ " countdown") next.state.updatesUntilNextAttempt (int (field row "resultCounter"))
    checkRandom (tag ++ " after ambience") next.random (field row "after")
  IO.println s!"{rows.size} isolated native ambience updates matched at the countdown, height and selection boundaries."

def main (args : List String) : IO Unit := do
  match args with
  | ["--edges", trace] => replayEdges trace
  | [world, trace] => replay world trace
  | _ => throw (IO.userError "Expected world and native capture")
