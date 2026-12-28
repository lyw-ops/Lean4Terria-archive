import Lean.Data.Json
import Lean4Terria.OriginalRainAtmosphere
import Lean4Terria.OriginalRainWeatherFrame
open Lean Lean4Terria OriginalRainAtmosphere
private def field (j : Json) (k : String) := j.getObjValD k
private def jint (j : Json) : Int := j.getInt?.toOption.getD 0
private def jnat (j : Json) : Nat := (jint j).toNat
private def flag (j : Json) : Bool := j.getBool?.toOption.getD false
private def num (j : Json) : Float := (j.getNum?.toOption.map (·.toFloat)).getD 0
private def txt (j : Json) := j.getStr?.toOption.getD ""
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def bits (j : Json) : UInt32 := (jnat (field j "bits")).toUInt32
private def check [BEq α] [Repr α] (tag : String) (a b : α) : IO Unit :=
  unless a == b do throw (IO.userError s!"{tag}: Lean {repr a}, native {repr b}")
private def checkJson (tag : String) (a b : Json) : IO Unit :=
  unless a == b do throw (IO.userError s!"{tag}: Lean {a.compress}, native {b.compress}")
private def randomJson (r : UnifiedRandom) := Json.mkObj [("index",toJson r.state.2),("table",toJson (r.state.1.map (·.toInt)))]
private def checkRandom (tag : String) (r : UnifiedRandom) (j : Json) : IO Unit := do
  check (tag ++ " cursor/table56") (r.state.2,r.state.1.map (·.toInt)) (jnat (field j "index"),(arr (field j "table")).map jint)
private def appendLE (a : ByteArray) (value : UInt32) : ByteArray := Id.run do
  let mut a := a
  for i in [:4] do a := a.push ((value >>> (8*i).toUInt32).toUInt8)
  return a
private def poolBytes (pool : Pool) : ByteArray := Id.run do
  let mut out := ByteArray.empty
  for d in pool.drops do
    for b in #[d.position.x.toBits,d.position.y.toBits,d.velocity.x.toBits,d.velocity.y.toBits,d.scale.toBits,d.rotation.toBits,(Int32.ofInt d.alpha).toUInt32] do out := appendLE out b
    out := out.push (if d.active then 1 else 0) |>.push d.type |>.push 0 |>.push 0
  return out
private def unbase64 (value : String) : Except String ByteArray := Id.run do
  let alphabet := "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/".toUTF8
  let source := value.toUTF8
  if source.size % 4 != 0 then return .error "invalid base64 length"
  let digit (c : UInt8) := if c == 61 then some 0 else (alphabet.data.findIdx? (· == c))
  let mut out := ByteArray.empty
  for index in [:source.size/4] do
    let offset := index*4
    let some a := digit source[offset]! | return .error "invalid base64 digit"
    let some b := digit source[offset+1]! | return .error "invalid base64 digit"
    let some c := digit source[offset+2]! | return .error "invalid base64 digit"
    let some d := digit source[offset+3]! | return .error "invalid base64 digit"
    out := out.push ((a*4+b/16)%256).toUInt8
    if source[offset+2]! != 61 then out := out.push ((b*16+c/4)%256).toUInt8
    if source[offset+3]! != 61 then out := out.push ((c*64+d)%256).toUInt8
  return .ok out
structure Model where
  pool : Pool
  context : RainContext
  music : MusicState
  musicContext : MusicContext
  random : UnifiedRandom
  selected : Bool
  wetFlags : WetFlags := {}
  queuedSprites : Nat := 0
  bgAlpha : Float32 := 0
  weather : OriginalOuterWeather.State
  outerContext : OriginalOuterWeather.Context
  ambienceDelay : Int := 6000
private def initial (input : Json) : Model := Id.run do
  let fp (key) := (num (field input key)).toFloat32
  let context : RainContext := {
    netMode := jint (field input "net"),gamePaused := flag (field input "paused"),gameMenu := flag (field input "menu")
    zoneRain := flag (field input "zoneRain"),shimmerAlpha := fp "shimmer",cloudAlpha := fp "alpha"
    gfxQuality := fp "gfx",atmosphere := fp "atmo",snowTiles := jint (field input "snow")
    snowThreshold := if flag (field input "low") then 300 else 1500
    waterStyle := jint (field input "water"),windCurrent := fp "current"
    screenPosition := ⟨fp "screenX",fp "screenY"⟩,screenWidth := jint (field input "width"),screenHeight := jint (field input "height")
    playerPosition := ⟨fp "playerX",fp "playerY"⟩,playerVelocity := ⟨fp "playerVX",fp "playerVY"⟩
    remixWorld := flag (field input "remix")
    anyDanger := flag (field input "bossCached") || jint (field input "moonlord") > 0 || jint (field input "invasion") > 0 ||
      flag (field input "snowMoon") || flag (field input "pumpkinMoon") || flag (field input "dd2") }
  let musicContext : MusicContext := {cloudAlpha := fp "alpha",windTarget := fp "wind",time := num (field input "time"),dayTime := flag (field input "day"),remixWorld := flag (field input "remix")}
  let drops := (Array.range 751).map fun i =>
    if i < jnat (field input "activeCount") || flag (field input "stale") && i == jnat (field input "activeCount") then
      {position := ⟨fp "px" + i.toFloat.toFloat32 * 0.25,fp "py" + i.toFloat.toFloat32 * 0.25⟩,velocity := ⟨fp "vx",fp "vy"⟩,scale := 1,rotation := 0.5,alpha := 17,type := 2,active := i < jnat (field input "activeCount")} else ({} : Drop)
  let weather : OriginalOuterWeather.State := {
    weather := {windTarget := fp "wind",windCurrent := fp "current",windCounter := 2000,extremeWindCounter := 20,weatherCounter := 6000,clouds := 70,pendingClouds := 70,cloudBackground := {active := fp "bgActive",alpha := fp "bgAlpha"}}
    thunder := {decay := 0.01} }
  let outerContext : OriginalOuterWeather.Context := {
    netMode := context.netMode,gameMenu := context.gameMenu,selectedApplication := flag (field input "selected"),playWhenUnfocused := flag (field input "playUnfocused")
    rainStrength := fp "strength",raining := flag (field input "raining"),dayRate := jint (field input "dayRate"),atmosphere := context.atmosphere,remixWorld := context.remixWorld,shimmerAlpha := context.shimmerAlpha
    sceneCenter := {x := fp "playerX"+10,y := fp "playerY"+21},sceneTileY := (fp "playerY"+21).toInt32.toInt.tdiv 16
    camera := {scaledPosition := {x := fp "screenX",y := fp "screenY"},unscaledPosition := {x := fp "screenX",y := fp "screenY"},scaledSize := {x := fp "width",y := fp "height"},unscaledSize := {x := fp "width",y := fp "height"}} }
  return {pool := {maxRain := 750,drops},context,music := {windy := flag (field input "windy"),storm := flag (field input "storm")},musicContext,random := UnifiedRandom.seed (jint (field input "seed")),selected := flag (field input "selected"),bgAlpha := fp "bgAlpha",weather,outerContext,ambienceDelay := jint (field input "ambienceDelay")}
private def compare (tag : String) (m : Model) (expected : Json) (completeRandom : Bool := true) : IO Unit := do
  check (tag ++ " music") (m.music.windy,m.music.storm) (flag (field expected "windy"),flag (field expected "storm"))
  check (tag ++ " cloudAlpha") m.context.cloudAlpha.toBits (bits (field expected "cloudAlpha"))
  check (tag ++ " cloudBGAlpha") m.bgAlpha.toBits (bits (field expected "cloudBGAlpha"))
  check (tag ++ " full pool shape") (m.pool.maxRain,m.pool.drops.size) (jnat (field expected "maxRain"),jnat (field expected "poolLength"))
  check (tag ++ " snow threshold") m.context.snowThreshold (jint (field expected "snowThreshold"))
  check (tag ++ " danger") m.context.anyDanger (flag (field expected "danger"))
  check (tag ++ " AllowRain") (allowRain m.selected m.context.gamePaused) (flag (field expected "allowRain"))
  if field expected "poolBits" != Json.null then
    let expectedBytes ← IO.ofExcept (unbase64 (txt (field expected "poolBits")))
    let actual := poolBytes m.pool
    check (tag ++ " pool bytes length") actual.size expectedBytes.size
    for i in [:actual.size] do
      unless actual[i]! == expectedBytes[i]! do
        throw (IO.userError s!"{tag} pool slot{i/32} fieldByte{i%32}: Lean {actual[i]!}, native {expectedBytes[i]!}")
  if field expected "honey" != Json.null then
    check (tag ++ " collision statics") (m.wetFlags.honey,m.wetFlags.shimmer) (flag (field expected "honey"),flag (field expected "shimmerCollision"))
  if field expected "queuedSprites" != Json.null then check (tag ++ " real sprite queue") m.queuedSprites (jnat (field expected "queuedSprites"))
  if field expected "weather" != Json.null then
    let w := field expected "weather"
    check (tag ++ " weather counters") (m.weather.weather.windCounter,m.weather.weather.extremeWindCounter,m.weather.weather.weatherCounter,m.weather.weather.clouds,m.weather.weather.pendingClouds)
      (jint (field w "windCounter"),jint (field w "extremeWindCounter"),jint (field w "weatherCounter"),jint (field w "numClouds"),jint (field w "numCloudsTemp"))
    check (tag ++ " weather Float bits") (m.weather.weather.windTarget.toBits,m.weather.weather.windCurrent.toBits,m.weather.weather.cloudBackground.active.toBits,m.weather.weather.cloudBackground.alpha.toBits)
      (bits (field w "windSpeedTarget"),bits (field w "windSpeedCurrent"),bits (field w "cloudBGActive"),bits (field w "cloudBGAlpha"))
    let t := m.weather.thunder
    check (tag ++ " thunder") (t.delay,t.distance,t.skipSound,t.lightning.toBits,t.speed.toBits,t.decay.toBits)
      (jint (field w "thunderDelay"),jint (field w "thunderDistance"),flag (field w "thunderSkipSound"),bits (field w "lightning"),bits (field w "lightningSpeed"),bits (field w "lightningDecay"))
    check (tag ++ " real ambience countdown") m.ambienceDelay (jint (field expected "ambienceDelay"))
  if completeRandom then checkRandom tag m.random (field expected "random")
private def callJson (c : Call) : Json := match c.kind with
  | .newRain p v => Json.mkObj [("kind",toJson "newRain"),("forced",toJson false),("position",toJson #[p.x.toBits.toNat,p.y.toBits.toNat]),("velocity",toJson #[v.x.toBits.toNat,v.y.toBits.toNat]),("random",randomJson c.random)]
private def spriteJson (call : SpriteCall) : Json :=
  let s := call.sprite
  Json.mkObj [("kind",toJson "sprite"),("textureWidth",toJson (168 : Nat)),("textureHeight",toJson (42 : Nat)),
    ("position",toJson #[s.position.x.toBits.toNat,s.position.y.toBits.toNat]),("source",toJson #[s.frameX,s.frameY,s.width,s.height]),("color",toJson s.color.toNat),
    ("rotation",toJson s.rotation.toBits.toNat),("origin",toJson #[s.origin.x.toBits.toNat,s.origin.y.toBits.toNat]),("scale",toJson s.scale.toBits.toNat),
    ("effects",toJson s.effects),("depth",toJson s.depth.toBits.toNat),("random",randomJson call.random)]
private def lightOf (input : Json) (x y : Int) : UInt32 := Id.run do
  if flag (field input "menu") then return 0xffffffff
  if !flag (field input "lightPattern") || x < -128 || x ≥ 384 || y < -128 || y ≥ 384 then return 0xff000000
  let brightness := (num (field input "lightBrightness")).toFloat32 * 255
  let channel (value : Float32) := (min 255 (value * brightness).toInt32.toInt).toNat.toUInt32
  let red := channel ((x%3).toFloat.toFloat32 / 2)
  let green := channel ((y%5).toFloat.toFloat32 / 4)
  let blue := channel 0.25
  return red ||| (green <<< 8) ||| (blue <<< 16) ||| 0xff000000
private def gridOf (input : Json) : OriginalCollision.Grid :=
  let name := txt (field input "terrain")
  {width := 4200,height := 1200,rules := fun id => {solid := id == 0 || id == 19,solidTop := id == 19,platform := id == 19}
   tileAt := fun x y =>
    let floor := name == "floor" || name == "water" || name == "honey" || name == "shimmer" || name == "lava"
    if name == "air" || (if floor then y != 130 else y < 90 || y > 102) then {} else
    let kind := if name == "mixed" then (if x%3 == 0 then "wall" else if x%3 == 1 then "solid" else "air") else name
    if kind == "air" then {} else if kind == "wall" then {wall := 1} else
    if kind == "water" || kind == "honey" || kind == "shimmer" || kind == "lava" then
      {liquid := some {kind := if kind == "lava" then .lava else if kind == "honey" then .honey else if kind == "shimmer" then .shimmer else .water,amount := 255}} else
      {id := some (if kind == "platform" then 19 else 0),actuated := kind == "actuated",shape := if kind == "half" then .halfBlock else if kind == "slope" then .slope 1 else .full} }
private def splashJson (request : SplashRequest) (r : UnifiedRandom) : Json := Json.mkObj [
  ("kind",toJson "dust"),("position",toJson #[request.position.x.toBits.toNat,request.position.y.toBits.toNat]),
  ("width",toJson request.width),("height",toJson request.height),("type",toJson request.typeId),
  ("speed",toJson #[request.speed.x.toBits.toNat,request.speed.y.toBits.toNat]),("alpha",toJson request.alpha),
  ("color",toJson request.color.toNat),("scale",toJson request.scale.toBits.toNat),("random",randomJson r)]
private def vectorBits (j : Json) : OriginalCollision.Vector :=
  let a := arr j
  ⟨Float32.ofBits (jnat (a[0]?.getD Json.null)).toUInt32,Float32.ofBits (jnat (a[1]?.getD Json.null)).toUInt32⟩
/-- Independent rain prefix plus external-callee postblock. The native returned
  dust is an explicit input ONLY to finishSplashDust, never to rain/RNG state.
  The callee RNG is not ported here and this function cannot carry a pending
  call into a subsequent model frame. -/
private def updateCase (row : Json) (tag : String) (observed : Bool) : IO Bool := do
  let input := field row "input"
  let m := initial input
  compare (tag ++ " before") m (field row "before")
  let (model,pending,preCalls) ← if txt (field input "action") == "DrawRain" then do
    let next ← IO.ofExcept (drawFrom m.pool m.context (gridOf input) m.selected (lightOf input) m.wetFlags m.random)
    pure ({m with pool := next.pool,random := next.random,wetFlags := next.wetFlags,queuedSprites := next.sprites.size},next.pending.map (·.splash),next.calls.map spriteJson)
    else do
      let slot := jnat (field input "target")
      let next := updateDrop (m.pool.drops[slot]?.getD {}) m.context (gridOf input) m.wetFlags m.random
      pure ({m with pool := {m.pool with drops := m.pool.drops.set! slot next.drop},random := next.random,wetFlags := next.wetFlags},next.pendingSplash,#[])
  let observations := arr (field row "observations")
  if let some request := pending then
    unless observed do throw (IO.userError s!"{tag} pending callee requires observed entry")
    check (tag ++ " dust observation pair") observations.size (preCalls.size+2)
    checkJson (tag ++ " draw BEFORE dust call") (Json.arr preCalls) (Json.arr (observations.extract 0 preCalls.size))
    checkJson (tag ++ " independently predicted dust entry/full56 RNG") (splashJson request model.random) (observations[preCalls.size]?.getD Json.null)
    let returned := observations[preCalls.size+1]?.getD Json.null
    check (tag ++ " original stack return observer") (txt (field returned "kind")) "dustReturned"
    let dust := field returned "dust"
    let post := finishSplashDust request (vectorBits (field dust "position")) (vectorBits (field dust "velocity"))
    let slot := jnat (field returned "slot")
    let some final := (arr (field (field row "after") "dustTouched")).find? (fun d => jnat (field d "slot") == slot) |
      throw (IO.userError s!"{tag} missing returned dust slot {slot}")
    checkJson (tag ++ " post position bits") (toJson #[post.position.x.toBits.toNat,post.position.y.toBits.toNat]) (field final "position")
    checkJson (tag ++ " post velocity bits") (toJson #[post.velocity.x.toBits.toNat,post.velocity.y.toBits.toNat]) (field final "velocity")
    check (tag ++ " post alpha/scale/gravity") (post.alpha,post.scale.toBits,post.noGravity) (jint (field final "alpha"),bits (field final "scale"),flag (field final "noGravity"))
    for key in #["active","type","rotation","frame","noLight","firstFrame","fadeIn","color"] do
      checkJson (tag ++ " untouched dust " ++ key) (field dust key) (field final key)
    checkJson (tag ++ " postblock makes no random calls") (field returned "random") (field (field row "after") "random")
    compare (tag ++ " rain fields at pending boundary") model (field row "after") false
    return true
  compare tag model (field row "after")
  if observed then checkJson (tag ++ " no dust") (Json.arr preCalls) (field row "observations")
  return false
private def outerCallJson (c : OriginalOuterWeather.NativeCall) : Json := Json.mkObj (("random",randomJson c.random) :: match c.kind with
  | .newLightning force skip => [("kind",toJson "lightning"),("force",toJson force),("skip",toJson skip)]
  | .syncWorld => [("kind",toJson "sync")]
  | .resetWindCounter extreme => [("kind",toJson "reset"),("extreme",toJson extreme)])
private def stageName : OriginalRainWeatherFrame.Stage → String
  | .updateWindyDayState => "UpdateWindyDayState"
  | .makeRain => "Rain.MakeRain"
  | .updateCloudLayer => "updateCloudLayer"
  | .updateWeather background => s!"UpdateWeather:{background}"
/-- Native host protocol calls complete original callees, rather than running
  whole DoUpdate. Its declared external fixture has no forced ambience queue,
  positive unexpired attempt timer, empty flash array and no golf ball. Every
  stage's RNG equality is checked, never assigned from a native result. -/
private def protocolStep (m : Model) (row : Json) (tag : String) (observed : Bool) : IO Model := do
  compare (tag ++ " before") m (field row "before")
  let input := field row "input"
  let state : OriginalRainWeatherFrame.State := {weather := m.weather,music := m.music,rain := m.pool,cloudAlpha := m.context.cloudAlpha,gamePaused := m.context.gamePaused,random := m.random}
  let mut context : OriginalRainWeatherFrame.Context := {music := m.musicContext,rain := m.context,outer := {m.outerContext with windGuidHash := none},selectedApplication := m.selected,canUpdateGameplay := flag (field input "canUpdate"),canPauseGame := flag (field input "canPause")}
  let mut result ← IO.ofExcept (OriginalRainWeatherFrame.beginFrame state context)
  let mut entries : Array (String × UnifiedRandom) := #[]
  let mut observations := #[]
  let mut delay := m.ambienceDelay
  let mut entropy := 0
  let mut resumes := 0
  repeat
    entries := entries ++ result.calls.map (fun c => (stageName c.stage,c.random))
    observations := observations ++ result.rainCalls.map callJson ++ result.outerCalls.map outerCallJson
    let some pending := result.pending | break
    resumes := resumes+1
    if resumes > 512 then throw (IO.userError s!"{tag} protocol continuation loop")
    match pending.request with
    | .unpausedUpdateSeed => break
    | .ambienceServer =>
      if delay ≤ 0 then throw (IO.userError s!"{tag} fixture ambience expired; real callee required")
      entries := entries.push ("AmbienceServer.Update",result.state.random)
      delay := delay-context.outer.dayRate
    | .backgroundFlashes => entries := entries.push ("BackgroundsCache.UpdateFlashValues",result.state.random)
    | .golfState => entries := entries.push ("GolfState.Update",result.state.random)
    | .outer request =>
      match request with
      | .windEntropy =>
        let some value := (arr (field row "entropy"))[entropy]? | throw (IO.userError s!"{tag} absent GUID input")
        context := {context with outer := {context.outer with windGuidHash := some (Int32.ofInt (jint value))}}
        entropy := entropy+1
      | .sound43 position =>
        observations := observations.push (Json.mkObj [("kind",toJson "sound"),("type",toJson (43 : Nat)),("position",toJson #[position.x.toBits.toNat,position.y.toBits.toNat]),("style",toJson (1 : Nat)),("pitch",toJson (0 : Nat)),("random",randomJson result.state.random)])
      | .lightTiles area =>
        observations := observations.push (Json.mkObj [("kind",toJson "light"),("area",toJson #[area.x,area.y,area.width,area.height]),("random",randomJson result.state.random)])
    | _ => throw (IO.userError s!"{tag} unexpected postweather stage")
    result ← IO.ofExcept (OriginalRainWeatherFrame.resumeFrame result.state context (gridOf input) pending.continuation)
  check (tag ++ " GUID inputs consumed") entropy (arr (field row "entropy")).size
  let status := match result.status with | .outsideGameplay => "outsideGameplay" | .paused => "paused" | _ => "afterWeather"
  check (tag ++ " prefix status") status (txt (field (field row "result") "status"))
  let stages := arr (field row "protocolStages")
  check (tag ++ " stage count/order") entries.size stages.size
  for i in [:entries.size] do
    let (name,random) := entries[i]?.getD ("",m.random)
    let stage := stages[i]!
    check (tag ++ " stage name") name (txt (field stage "name"))
    checkRandom (tag ++ " stage entry " ++ name) random (field stage "before")
    let next := if let some entry := entries[i+1]? then entry.2 else result.state.random
    checkRandom (tag ++ " stage exit " ++ name) next (field stage "after")
  if observed then checkJson (tag ++ " native callee ordering") (Json.arr observations) (field row "observations")
  let next := {m with weather := result.state.weather,music := result.state.music,pool := result.state.rain,context := {m.context with cloudAlpha := result.state.cloudAlpha,gamePaused := result.state.gamePaused,windCurrent := result.state.weather.weather.windCurrent},random := result.state.random,ambienceDelay := delay,bgAlpha := result.state.weather.weather.cloudBackground.alpha}
  compare tag next (field row "after")
  return next
private def step (model : Model) (row : Json) (tag : String) (observed : Bool) : IO Model := do
  let input := field row "input"
  let action := txt (field input "action")
  let model := if action == "DrawRain" || flag (field input "draw") then {model with queuedSprites := 0} else model
  compare (tag ++ " before") model (field row "before")
  let fp (key) := (num (field input key)).toFloat32
  let mut m := model
  let mut calls := #[]
  if action == "DrawAlphaSlice" then
    m := {m with context := {m.context with cloudAlpha := drawCloudAlpha m.context.cloudAlpha (fp "strength") (flag (field input "raining")) m.context.gameMenu (jint (field input "dayRate"))}}
  else if action == "BackgroundAlphaSlice" then
    m := {m with bgAlpha := drawCloudBackgroundAlpha m.bgAlpha (fp "bgActive") (jint (field input "dayRate")) (flag (field input "drunk")) (flag (field input "drawSurface")) (flag (field input "backgrounds")) m.context.screenPosition.y 350}
  else if action == "UpdateWindyDayState" then m := {m with music := updateWindyDayState m.music m.musicContext}
  else if action == "AllowRain" then check (tag ++ " getter result") (allowRain m.selected m.context.gamePaused) (flag (field row "result"))
  else if action == "ClearRain" then m := {m with pool := ← IO.ofExcept (clearRain m.pool)}
  else if action == "NewRain" || action == "NewRainForced" then
    let p : OriginalCollision.Vector := ⟨fp "px",fp "py"⟩
    let v : OriginalCollision.Vector := ⟨fp "vx",fp "vy"⟩
    calls := #[Json.mkObj [("kind",toJson "newRain"),("forced",toJson (action == "NewRainForced")),("position",toJson #[p.x.toBits.toNat,p.y.toBits.toNat]),("velocity",toJson #[v.x.toBits.toNat,v.y.toBits.toNat]),("random",randomJson m.random)]]
    let next ← IO.ofExcept (newRain m.pool m.context p v (action == "NewRainForced") m.random)
    m := {m with pool := next.pool,random := next.random}
    check (tag ++ " slot result") next.slot (jnat (field row "result"))
  else if action == "MakeRain" then
    let grid := gridOf input
    let next ← IO.ofExcept (makeRain m.pool m.context grid m.random)
    calls := next.calls.map callJson
    m := {m with pool := next.pool,random := next.random}
  else if action == "DrawRain" then
    let grid := gridOf input
    let next ← IO.ofExcept (drawFrom m.pool m.context grid m.selected (lightOf input) m.wetFlags m.random)
    if next.pending.isSome then throw (IO.userError s!"{tag}: honest pending Dust.NewDust; no oracle callee replay")
    calls := next.calls.map spriteJson
    m := {m with pool := next.pool,random := next.random,wetFlags := next.wetFlags,queuedSprites := next.sprites.size}
  else throw (IO.userError s!"unsupported replay action {action}")
  if observed then checkJson (tag ++ " call sequence/entry RNG") (Json.arr calls) (field row "observations")
  compare tag m (field row "after")
  return m

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "native.json")
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let observed := flag (field data "observed")
  let mut count := 0
  let mut handoffs := 0
  let mut updateComplete := 0
  let mut slices := 0
  let mut protocols := 0
  for row in arr (field data "rows") do
    if txt (field (field row "input") "action") == "WeatherPrefix" then
      let _ ← protocolStep (initial (field row "input")) row s!"case{count}" observed
      protocols := protocols+1
    else if txt (field (field row "input") "action") == "Rain.Update" || (arr (field row "observations")).any (fun c => txt (field c "kind") == "dust") then
      if ← updateCase row s!"case{count}" observed then handoffs := handoffs+1 else updateComplete := updateComplete+1
    else
      let _ ← step (initial (field row "input")) row s!"case{count}" observed
      if (txt (field (field row "input") "action")).endsWith "Slice" then slices := slices+1
    count := count+1
  for trace in arr (field data "traces") do
    let mut m := initial (field trace "input")
    let mut i := 0
    for row in arr (field trace "rows") do
      if txt (field (field row "input") "action") == "WeatherPrefix" then
        m ← protocolStep m row s!"{txt (field trace "name")}:{i}" observed
        protocols := protocols+1
      else m ← step m row s!"{txt (field trace "name")}:{i}" observed
      i := i+1
      count := count+1
  IO.println s!"PASS {count} checked calls; pendingDust={handoffs}, completeUpdate={updateComplete}, scalarSlices={slices}, hostProtocols={protocols}; owned fields751/Floatbits/RNG56; pending Dust callee not ported"
