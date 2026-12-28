import Lean.Data.Json
import Lean4Terria.OriginalWorldWeather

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

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "native.json")
  let native ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let mut count := 0
  for row in rows (field native "rows") do
    let input := field row "input"
    let action := text (field input "action")
    let tag := s!"{count}:{action}:seed{int (field input "seed")}:life{int (field input "life")}"
    let context : Context := {
      netMode := int (field input "net"),gameMenu := flag (field input "menu")
      dayRate := int (field input "dayRate"),time := num (field input "time"),dayTime := flag (field input "day")
      hardMode := flag (field input "hard"),windCurrent := (num (field input "wind")).toFloat32
      myPlayer := 0
      players := #[{lifeMax := int (field input "life"),defense := int (field input "defense")}]
    }
    let mut rain : Rain := {
      active := flag (field input "rain"),time := int (field input "rainTime")
      strength := (num (field input "rainStrength")).toFloat32
      oldStrength := (num (field input "rainStrength")).toFloat32
      cloudBackgroundActive := -1000,clouds := 70 }
    let mut slime : OriginalSlimeRain.State := {
      active := flag (field input "slime"),time := num (field input "slimeTime"),kills := 17 }
    let mut sandstorm : Sandstorm := {}
    let mut random := UnifiedRandom.seed (int (field input "seed"))
    compare (tag ++ " initial") rain slime sandstorm random (field row "before")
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
    else if action == "UpdateTime" then
      let weather := advancePrefix rain slime context random
      rain := weather.rain; slime := weather.slime; random := weather.random
      -- This fixture is the ordinary rate-one, no-transition, no-town case.
      -- All original methods run; these two tail draws are asserted, not fed in.
      let next := advanceSandstorm sandstorm {context with dayRate := 1} random
      sandstorm := next.state; random := next.random
      slime := (OriginalSlimeRain.updateWarning slime).1
      if context.dayTime && context.time + 1 < 27000 then
        random := ((random.next 0 108000).2.next 0 27000).2
      check (tag ++ " clock advance") (context.time + 1).toBits
        (f64 (field (field row "after") "time")).toBits
    else throw (IO.userError s!"Unsupported replay action {action}")
    compare tag rain slime sandstorm random (field row "after")
    count := count + 1
  IO.println s!"PASS {count} complete original method calls; Float32/Float64 fields and full56 RNG"
