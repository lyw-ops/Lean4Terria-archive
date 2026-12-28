import Lean.Data.Json
import Lean4Terria.OriginalSession

open Lean Lean4Terria OriginalForestClock

private def get (j : Json) (key : String) := j.getObjValD key
private def array (j : Json) := j.getArr?.toOption.getD #[]
private def int (j : Json) := j.getInt?.toOption.getD 0
private def nat (j : Json) := (int j).toNat
private def flag (j : Json) := j.getBool?.toOption.getD false
private def number (j : Json) := j.getNum?.toOption.map (·.toFloat) |>.getD 0
private def f32 (j : Json) := Float32.ofBits (nat j).toUInt32

private def check [BEq α] [Repr α] (tag : String) (actual expected : α) : IO Unit := do
  unless actual == expected do
    throw (IO.userError s!"{tag}: Lean {repr actual}, native {repr expected}")

private def weatherOf (j : Json) : DryWeather := {
  windTarget := f32 (get j "windSpeedTarget"), windCurrent := f32 (get j "windSpeedCurrent")
  windCounter := int (get j "windCounter"), extremeWindCounter := int (get j "extremeWindCounter")
  weatherCounter := int (get j "weatherCounter")
  cloudBackground := ⟨f32 (get j "cloudBGActive"), f32 (get j "cloudBGAlpha")⟩
  clouds := int (get j "numClouds"), pendingClouds := int (get j "numCloudsTemp") }

private def rngMatches (tag : String) (random : UnifiedRandom) (j : Json) : IO Unit := do
  let (table, index) := random.state
  check (tag ++ " index") index (nat (get j "index"))
  check (tag ++ " table") (table.map Int32.toInt) ((array (get j "table")).map int)

private def weatherMatches (tag : String) (runtime : OriginalForest.WeatherState) (j : Json) : IO Unit := do
  let expected := weatherOf j
  check (tag ++ " dry weather") runtime.dry expected
  check (tag ++ " wind and background IEEE bits")
    (runtime.dry.windTarget.toBits, runtime.dry.windCurrent.toBits,
      runtime.dry.cloudBackground.active.toBits, runtime.dry.cloudBackground.alpha.toBits)
    (expected.windTarget.toBits, expected.windCurrent.toBits,
      expected.cloudBackground.active.toBits, expected.cloudBackground.alpha.toBits)
  check (tag ++ " windy day") runtime.windyDay (flag (get j "_shouldUseWindyDayMusic"))

def main (args : List String) : IO Unit := do
  let [worldPath, nativePath, outputPath] := args | throw (IO.userError "Expected world, reference JSON, and exported copy")
  let archive ← IO.ofExcept (OriginalWorld.decodeArchive (← IO.FS.readBinFile worldPath))
  let j ← IO.ofExcept (Json.parse (← IO.FS.readFile nativePath))
  let seed := int (get j "loadSeed")
  let hash := Int32.ofInt (int (get (get j "initialReset") "hash"))
  let mut state ← IO.ofExcept (OriginalSession.startArchive archive (UnifiedRandom.seed seed) (some hash))
  let some initial := state.forest.bind (·.weather) | throw (IO.userError "Weather absent on world entry")
  weatherMatches "load" initial (get j "loaded")
  -- Three one-sample draws after LoadWorld advance the same generator in either hook order.
  rngMatches "outer Main.rand at entry" initial.random (get j "initialOuter")
  check "saved towns" (state.combat.actors.map (·.typeId)) #[37, 22]
  let mut windResets := #[]
  let mut spawnPrefix := 0
  let mut timePrefix := 0
  let mut firstSpawnGap : Option String := none
  let mut firstTimeGap : Option String := none
  let frames := array (get j "frames")
  for (row, index) in frames.zipIdx do
    let tag := s!"tick {index + 1}"
    let reset := get row "fastReset"
    let guidHash := if reset == Json.null then none else some (Int32.ofInt (int (get reset "hash")))
    check (tag ++ " reset needed") (state.forest.any (·.needsWindHash)) guidHash.isSome
    if guidHash.isSome then windResets := windResets.push (index + 1)
    state := state.step {} 0 false none (windGuidHash := guidHash)
    let some forest := state.forest | throw (IO.userError "Forest state disappeared")
    let some runtime := forest.weather | throw (IO.userError "Weather state disappeared")
    check (tag ++ " outer boundary") forest.weatherBoundary none
    weatherMatches tag runtime (get row "afterWeather")
    rngMatches (tag ++ " live outer Main.rand") runtime.random (get row "outerRng")
    if firstTimeGap.isNone then
      if let some boundary := forest.timeBoundary then
        firstTimeGap := some s!"{tag}: {repr boundary}"
      else
        rngMatches (tag ++ " live UpdateTime") forest.timeRandom (get row "timeRng")
        check (tag ++ " clock") forest.clock.time (number (get (get row "clock") "time"))
        check (tag ++ " slime-rain cooldown") forest.slimeRainTime (number (get row "slimeRainTime"))
        timePrefix := timePrefix + 1
    if firstSpawnGap.isNone then
      if let some boundary := forest.stopped then
        firstSpawnGap := some s!"{tag}: {boundary}"
      else
        let expected := get row "spawnRng"
        check (tag ++ " live SpawnNPC RNG") (forest.spawnRandom.inext, forest.spawnRandom.table.map Int32.toInt)
          (nat (get expected "index"), (array (get expected "table")).map int)
        spawnPrefix := spawnPrefix + 1
  check "continuous weather frames" frames.size 2760
  check "natural wind reset observed" (!windResets.isEmpty) true
  let saved ← IO.ofExcept (archive.encode state.terrain (progress := state.saveProgress))
  IO.FS.writeBinFile outputPath saved
  let final ← IO.ofExcept (OriginalWorld.decodeArchive saved)
  let some (background, clouds, target) := state.saveProgress.weather | throw (IO.userError "Weather export absent")
  let h := final.terrain.header
  check "weather reload" (h.cloudBackgroundActive, h.cloudCount, h.windSpeedTarget.toBits) (background, clouds, target.toBits)
  IO.println s!"{frames.size} production weather updates matched native wind, clouds and outer RNG. Wind reset ticks {repr windResets}."
  IO.println s!"UpdateTime prefix {timePrefix}. SpawnNPC prefix {spawnPrefix}. Next boundaries {repr firstTimeGap}, {repr firstSpawnGap}."
  IO.println s!"Desktop ambience delay on entry {initial.ambience.updatesUntilNextAttempt}. This native capture isolates the outer weather phase from ambience attempts."
  IO.println s!"Weather archive export reloaded: cloud timer {background}, clouds {clouds}, wind bits {target.toBits}."
