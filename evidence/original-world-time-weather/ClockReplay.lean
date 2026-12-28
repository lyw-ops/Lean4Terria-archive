import Lean.Data.Json
import Lean4Terria.OriginalForestClock

open Lean Lean4Terria
open OriginalWorldWeather

private def field (j : Json) (name : String) := j.getObjValD name
private def int (j : Json) : Int := j.getInt?.toOption.getD 0
private def nat (j : Json) : Nat := (int j).toNat
private def flag (j : Json) : Bool := j.getBool?.toOption.getD false
private def num (j : Json) : Float := (j.getNum?.toOption.map (·.toFloat)).getD 0
private def text (j : Json) : String := j.getStr?.toOption.getD ""
private def rows (j : Json) : Array Json := j.getArr?.toOption.getD #[]
private def f32 (j : Json) : Float32 := Float32.ofBits (nat (field j "bits")).toUInt32
private def f64 (j : Json) : Float := Float.ofBits (nat (field j "bits")).toUInt64

private def check [BEq α] [Repr α] (label : String) (a b : α) : IO Unit :=
  unless a == b do throw (IO.userError s!"{label}: Lean {repr a}, native {repr b}")

private def checkRandom (tag : String) (random : UnifiedRandom) (j : Json) : IO Unit := do
  check (tag ++ " cursor/table") (random.state.2,random.state.1.map (·.toInt))
    (nat (field j "index"),(rows (field j "table")).map int)

private def compare (tag : String) (rain : Rain) (slime : OriginalSlimeRain.State)
    (sandstorm : Sandstorm) (random : UnifiedRandom) (expected : Json) : IO Unit := do
  check (tag ++ " rain timers/flags") (rain.active,rain.time,rain.coinRain,rain.clouds,rain.ladyBugBoost)
    (flag (field expected "raining"),int (field expected "rainTime"),int (field expected "coinRain"),
      int (field expected "numClouds"),int (field expected "ladyBugRainBoost"))
  check (tag ++ " rain Float32")
    (rain.strength.toBits,rain.oldStrength.toBits,rain.cloudBackgroundActive.toBits,rain.cloudAlpha.toBits)
    ((f32 (field expected "maxRaining")).toBits,(f32 (field expected "oldMaxRaining")).toBits,
      (f32 (field expected "cloudBGActive")).toBits,(f32 (field expected "cloudAlpha")).toBits)
  check (tag ++ " slime") (slime.active,slime.time.toBits,slime.kills,slime.warningTime,slime.warningDelay)
    (flag (field expected "slimeRain"),(f64 (field expected "slimeRainTime")).toBits,
      int (field expected "slimeRainKillCount"),int (field expected "slimeWarningTime"),int (field expected "slimeWarningDelay"))
  let sand := field expected "sandstorm"
  check (tag ++ " sandstorm")
    (sandstorm.active,sandstorm.timeLeft,sandstorm.severity.toBits,sandstorm.intendedSeverity.toBits)
    (flag (field sand "Happening"),int (field sand "TimeLeft"),(f32 (field sand "Severity")).toBits,
      (f32 (field sand "IntendedSeverity")).toBits)
  checkRandom tag random (field expected "random")

structure Model where
  context : Context
  rain : Rain
  slime : OriginalSlimeRain.State
  sandstorm : Sandstorm
  random : UnifiedRandom

private def initializeModel (input : Json) : Model := Id.run do
  let context : Context := {
      netMode := int (field input "net"),gameMenu := flag (field input "menu")
      dayRate := int (field input "dayRate"),time := num (field input "time"),dayTime := flag (field input "day")
      hardMode := flag (field input "hard"),windCurrent := (num (field input "wind")).toFloat32
      myPlayer := 1
      expertMode := flag (field input "expert"),downedSlimeKing := flag (field input "king")
      remixWorld := flag (field input "remix"),hasWorldSurface := flag (field input "surface")
      busyInvasion := flag (field input "busy"),freezeRain := flag (field input "freezeRain")
      lanternsUp := flag (field input "lantern"),nextNightIsLanternNight := flag (field input "nextLantern")
      tenthAnniversary := flag (field input "anniversary"),goodWorld := flag (field input "good")
      lowTiles := flag (field input "low")
      players := #[{lifeMax := int (field input "life"),defense := int (field input "defense")
                    luck := (num (field input "luck")).toFloat32}]
    }
  let rain : Rain := {
      active := flag (field input "rain"),time := int (field input "rainTime")
      strength := (num (field input "rainStrength")).toFloat32
      oldStrength := (num (if field input "oldStrength" == Json.null then field input "rainStrength"
        else field input "oldStrength")).toFloat32
      cloudBackgroundActive := (num (field input "cloudBG")).toFloat32,clouds := int (field input "clouds")
      cloudAlpha := (num (field input "alpha")).toFloat32,ladyBugBoost := int (field input "ladybug") }
  let slime : OriginalSlimeRain.State := {
      active := flag (field input "slime"),time := num (field input "slimeTime"),kills := 17
      warningTime := int (field input "warning") }
  let sandstorm : Sandstorm := {
      active := flag (field input "sand"),timeLeft := int (field input "sandTime")
      severity := (num (field input "severity")).toFloat32
      intendedSeverity := (num (field input "intended")).toFloat32 }
  let random := UnifiedRandom.seed (int (field input "seed"))
  return {context,rain,slime,sandstorm,random}

private def runStep (model : Model) (row : Json) (tag : String) : IO Model := do
  let input := field row "input"
  let action := text (field input "action")
  let mut context := model.context
  let mut rain := model.rain
  let mut slime := model.slime
  let mut sandstorm := model.sandstorm
  let mut random := model.random
  compare (tag ++ " before") rain slime sandstorm random (field row "before")
  let strength := field input "strength"
  let strengthOverride := if strength == Json.null then none else some (num strength).toFloat32
  if action == "StartRain" then
    let next := startRain rain context (flag (field input "maxOut")) strengthOverride
      (flag (field input "forceCoin")) random
    rain := next.state; random := next.random
  else if action == "ChangeRain" then
    let next := changeRain rain (flag (field input "maxOut")) strengthOverride random
    rain := next.state; random := next.random
  else if action == "StopRain" then
    let next := stopRain rain (flag (field input "maxOut")) random
    rain := next.state; random := next.random
  else if action == "StartSlimeRain" then
    let next := OriginalSlimeRain.start slime (slimeContext context) rain.active
      (flag (field input "announce")) random
    slime := next.state; random := next.random
  else if action == "StopSlimeRain" then
    let next := OriginalSlimeRain.stop slime (slimeContext context) (flag (field input "announce")) random
    slime := next.state; random := next.random
  else if action == "UpdateSlimeRainWarning" then
    slime := (OriginalSlimeRain.updateWarning slime).1
  else if action == "Sandstorm.UpdateTime" then
    let next := advanceSandstorm sandstorm context random
    sandstorm := next.state; random := next.random
  else if action == "Sandstorm.StartSandstorm" then
    let next := startSandstorm sandstorm context random
    sandstorm := next.state; random := next.random
  else if action == "Sandstorm.StopSandstorm" then
    let next := stopSandstorm sandstorm context random
    sandstorm := next.state; random := next.random
  else if action == "Sandstorm.ChangeSeverityIntentions" then
    let next := changeSeverity sandstorm context random
    sandstorm := next.state; random := next.random
  else if action == "Sandstorm.UpdateSeverity" then
    sandstorm := updateSeverity sandstorm
  else if action == "UpdateTime" then
    let state : OriginalForestClock.WorldTimeState := {
      clock := {time := context.time,dayTime := context.dayTime,moonPhase := 0}
      rain,slime,sandstorm,random }
    let begin := OriginalForestClock.beginWorldTime state context 1
    check (tag ++ " continuation before world hooks") begin.next .worldEventHooks
    -- This fixture declares actual Cultist/Birthday/Lantern hooks quiescent;
    -- original Main.UpdateTime still executes them. No returned state is read.
    let sand := OriginalForestClock.advanceWorldTimeSandstorm begin.state {context with dayRate := 1}
    check (tag ++ " continuation after sandstorm") sand.next .postSandstormHooks
    -- Same declared fixture has no DD2/credits/logs/MoonLord/tax event.
    let warning := OriginalForestClock.advanceWorldTimeWarning sand.state context.netMode
    check (tag ++ " continuation after warning") warning.next .townChecks
    rain := warning.state.rain; slime := warning.state.slime
    sandstorm := warning.state.sandstorm; random := warning.state.random
    if context.netMode != 1 && context.dayTime && context.time + 1 < 27000 then
      random := ((random.next 0 108000).2.next 0 27000).2
    context := {context with dayRate := 1,time := context.time + 1}
    check (tag ++ " clock advance") context.time.toBits
      (f64 (field (field row "after") "time")).toBits
  else throw (IO.userError s!"Unsupported replay action {action}")
  compare tag rain slime sandstorm random (field row "after")
  return {context,rain,slime,sandstorm,random}

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "native.json")
  let native ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let mut count := 0
  for row in rows (field native "rows") do
    let input := field row "input"
    let tag := s!"{count}:{text (field input "action")}:seed{int (field input "seed")}:life{int (field input "life")}"
    let _ ← runStep (initializeModel input) row tag
    count := count + 1
  for trace in rows (field native "traces") do
    let mut model := initializeModel (field trace "input")
    let mut step := 0
    for row in rows (field trace "rows") do
      model ← runStep model row s!"{text (field trace "name")}:step{step}"
      step := step + 1
      count := count + 1
  IO.println s!"PASS {count} complete original method calls; Float32/Float64 fields and full56 RNG"
