import Lean.Data.Json
import Lean4Terria.OriginalOuterWeather
import Lean4Terria.OriginalSceneMetricsClock
open Lean Lean4Terria OriginalOuterWeather
private def field (j : Json) (name : String) := j.getObjValD name
private def int (j : Json) : Int := j.getInt?.toOption.getD 0
private def nat (j : Json) : Nat := (int j).toNat
private def flag (j : Json) : Bool := j.getBool?.toOption.getD false
private def num (j : Json) : Float := (j.getNum?.toOption.map (·.toFloat)).getD 0
private def txt (j : Json) : String := j.getStr?.toOption.getD ""
private def rows (j : Json) : Array Json := j.getArr?.toOption.getD #[]
private def f32 (j : Json) : Float32 := Float32.ofBits (nat (field j "bits")).toUInt32
private def check [BEq α] [Repr α] (label : String) (a b : α) : IO Unit :=
  unless a == b do throw (IO.userError s!"{label}: Lean {repr a}, native {repr b}")
private def checkJson (tag : String) (a b : Json) : IO Unit :=
  unless a == b do throw (IO.userError s!"{tag}: Lean {a.compress}, native {b.compress}")
private def randomJson (r : UnifiedRandom) : Json := Json.mkObj [
  ("index",toJson r.state.2),("table",toJson (r.state.1.map (·.toInt)))]
private def checkRandom (tag : String) (r : UnifiedRandom) (j : Json) : IO Unit := do
  check (tag ++ " RNG56/cursor") (r.state.2,r.state.1.map (·.toInt))
    (nat (field j "index"),(rows (field j "table")).map int)
private def rectJson (a : Rectangle) := toJson #[a.x,a.y,a.width,a.height]
private def callJson (c : NativeCall) : Json :=
  Json.mkObj (("random",randomJson c.random) :: match c.kind with
    | .newLightning force skip => [("kind",toJson "lightning"),("force",toJson force),("skip",toJson skip)]
    | .syncWorld => [("kind",toJson "sync")]
    | .resetWindCounter extreme => [("kind",toJson "reset"),("extreme",toJson extreme)])
structure Model where
  state : State
  context : Context
  random : UnifiedRandom
  lighting : OriginalSceneMetricsClock.State := {mapDelay := 100000}
  render : Bool := false
  gameTick : UInt32 := 0
private def initial (input : Json) : Model := Id.run do
  let fp (name) := (num (field input name)).toFloat32
  let position : Point := {x := fp "cameraX",y := fp "cameraY"}
  let size : Point := {x := (int (field input "cameraWidth")).toFloat.toFloat32,y := (int (field input "cameraHeight")).toFloat.toFloat32}
  let translated : Point := {x := position.x + fp "translationX",y := position.y + fp "translationY"}
  let scaledSize : Point := {x := size.x - fp "translationX" * 2,y := size.y - fp "translationY" * 2}
  let usingNewLighting := field input "lightingMode" == Json.null || int (field input "lightingMode") == 3
  let context : Context := {
    netMode := int (field input "net"),gameMenu := flag (field input "menu"),background := int (field input "background")
    selectedApplication := flag (field input "selected"),playWhenUnfocused := flag (field input "playUnfocused")
    freezeWind := flag (field input "freezeWind"),lanternsUp := flag (field input "lantern")
    hasLifeCrystal := int (field input "life") ≥ 120,rainStrength := fp "rainStrength",cloudAlpha := fp "alpha"
    raining := flag (field input "raining"),dayRate := int (field input "dayRate")
    sceneCenter := {x := fp "centerX",y := fp "centerY"},sceneTileY := int (field input "centerTileY")
    atmosphere := fp "atmo",remixWorld := flag (field input "remix"),stormMusic := flag (field input "storm")
    graveyardIntensity := fp "graveyard",flashyEffectsWorld := flag (field input "flashy"),shimmerAlpha := fp "shimmer"
    camera := {scaledPosition := translated,unscaledPosition := position,scaledSize,unscaledSize := size,usingNewLighting} }
  let state : State := {
    weather := {
      windTarget := fp "wind",windCurrent := fp "current",windCounter := int (field input "windCounter")
      extremeWindCounter := int (field input "extreme"),weatherCounter := int (field input "weatherCounter")
      cloudBackground := {active := fp "cloudBG",alpha := fp "cloudBGAlpha"}
      clouds := int (field input "clouds"),pendingClouds := int (field input "pending") }
    thunder := {
      delay := int (field input "thunderDelay"),distance := int (field input "thunderDistance")
      skipSound := flag (field input "thunderSkip"),lightning := fp "lightning"
      speed := fp "lightningSpeed",decay := fp "lightningDecay" } }
  return {state,context,random := UnifiedRandom.seed (int (field input "seed"))}
private def compare (tag : String) (m : Model) (expected : Json) : IO Unit := do
  let s := m.state
  if field expected "gameTick" != Json.null then
    check (tag ++ " game tick") m.gameTick.toNat (nat (field expected "gameTick"))
  check (tag ++ " counters/clouds")
    (s.weather.windCounter,s.weather.extremeWindCounter,s.weather.weatherCounter,s.weather.clouds,s.weather.pendingClouds)
    (int (field expected "windCounter"),int (field expected "extremeWindCounter"),int (field expected "weatherCounter"),
      int (field expected "numClouds"),int (field expected "numCloudsTemp"))
  check (tag ++ " wind/cloud Float32")
    (s.weather.windTarget.toBits,s.weather.windCurrent.toBits,s.weather.cloudBackground.active.toBits,s.weather.cloudBackground.alpha.toBits)
    ((f32 (field expected "windSpeedTarget")).toBits,(f32 (field expected "windSpeedCurrent")).toBits,
      (f32 (field expected "cloudBGActive")).toBits,(f32 (field expected "cloudBGAlpha")).toBits)
  check (tag ++ " thunder") (s.thunder.delay,s.thunder.distance,s.thunder.skipSound,
    s.thunder.lightning.toBits,s.thunder.speed.toBits,s.thunder.decay.toBits)
    (int (field expected "thunderDelay"),int (field expected "thunderDistance"),flag (field expected "thunderSkipSound"),
      (f32 (field expected "lightning")).toBits,(f32 (field expected "lightningSpeed")).toBits,(f32 (field expected "lightningDecay")).toBits)
  check (tag ++ " context rain unchanged") (m.context.cloudAlpha.toBits,m.context.rainStrength.toBits)
    ((f32 (field expected "cloudAlpha")).toBits,(f32 (field expected "maxRaining")).toBits)
  check (tag ++ " lighting clock") ((if m.context.camera.usingNewLighting then (m.lighting.phase.index : Int) else -1),m.lighting.renderCount,m.lighting.mapDelay,m.render)
    (int (field expected "lightingPhase"),int (field expected "renderCount"),int (field expected "mapDelay"),flag (field expected "render"))
  if field expected "area" != Json.null then
    checkJson (tag ++ " camera rectangle") (rectJson (areaToLight m.context.camera)) (field expected "area")
  checkRandom tag m.random (field expected "random")
private def step (m : Model) (row : Json) (tag : String) (observed : Bool) : IO Model := do
  let input := field row "input"
  let m := {m with gameTick := m.gameTick + (nat (field input "tickStep")).toUInt32}
  compare (tag ++ " before") m (field row "before")
  let action := txt (field input "action")
  let context := {m.context with windGuidHash := none}
  let mut result := if action == "NewLightning" then
      newLightning m.state context (flag (field input "force")) (flag (field input "skipSound")) m.random
    else if action == "GetAreaToLight" then {state := m.state,random := m.random}
    else if action == "updateCloudLayer" then advanceCloudLayer m.state context m.random
    else advance m.state context m.random
  let mut actualCalls : Array Json := #[]
  let mut model := {m with context}
  let mut entropyIndex := 0
  let mut resumes := 0
  repeat
    actualCalls := actualCalls ++ result.calls.map callJson
    let some pending := result.pending | break
    resumes := resumes + 1
    if resumes > 8 then throw (IO.userError s!"{tag} continuation loop")
    match pending.request with
    | .sound43 position =>
      actualCalls := actualCalls.push (Json.mkObj [
        ("kind",toJson "sound"),("type",toJson (43 : Nat)),("style",toJson (1 : Nat)),("pitch",toJson (0 : Nat)),
        ("position",toJson #[position.x.toBits.toNat,position.y.toBits.toNat]),("random",randomJson result.random)])
      -- Declared IsAudioSupported=false; original PlaySound executes its real
      -- gate in this native corpus. No audioOn callee is silently simulated.
    | .lightTiles area =>
      actualCalls := actualCalls.push (Json.mkObj [("kind",toJson "light"),("area",rectJson area),("random",randomJson result.random)])
      -- Original full LightTiles/ProcessArea runs on real empty Tile objects;
      -- this independent clock predicts its visible control effects. Any extra
      -- Main.rand draws cause the next call/full56 comparison to fail.
      model := {model with lighting := model.lighting.processArea.state,render := true}
    | .windEntropy =>
      let some value := (rows (field row "entropy"))[entropyIndex]? |
        throw (IO.userError s!"{tag} missing independently observed GUID entropy")
      model := {model with context := {model.context with windGuidHash := some (Int32.ofInt (int value))}}
      entropyIndex := entropyIndex + 1
    result := resume result.state model.context result.random pending.continuation
  check (tag ++ " independent entropy consumption") entropyIndex (rows (field row "entropy")).size
  model := {model with state := result.state,random := result.random}
  if observed then checkJson (tag ++ " full ordered call events/RNG") (Json.arr actualCalls) (Json.arr (rows (field row "observations")))
  compare tag model (field row "after")
  return model

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "native.json")
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let observed := flag (field data "observed")
  let mut count := 0
  for row in rows (field data "rows") do
    let _ ← step (initial (field row "input")) row s!"case{count}" observed
    count := count + 1
  for trace in rows (field data "traces") do
    let mut model := initial (field trace "input")
    let mut index := 0
    for row in rows (field trace "rows") do
      model ← step model row s!"{txt (field trace "name")}:step{index}" observed
      index := index + 1
      count := count + 1
  IO.println s!"PASS {count} complete outer-weather calls; Float32 bits/full56 RNG; observedEvents={observed}"
