import Lean.Data.Json
import Lean4Terria.OriginalWaterDust

/-! Independent replay of the 159 Rain→NewDust calls already captured by the released rain
delivery (`.lake/original-rain-atmosphere/capture-{ll9kw5ee,i7pg6o8u,rc20dzov}/native.json`).

Per call the model starts from: the row's seed, advanced draw by draw until it equals the
logged NewDust ENTRY state (the rain-owned draws in between are the rain module's business;
only the count of draws is searched, no table is assigned), a fresh 6000-slot pool
(those runs reset `Main.dust` per row), a fresh `new Dust()` sentinel, and the logged request
and camera. It then runs `OriginalWaterDust.splash` once and compares, with zero tolerance:
the returned slot; every logged field of the returned object BEFORE the post-block (also for
the sentinel, i.e. the fresh-object defaults); the 56-entry table and cursor after NewDust;
and the touched objects AFTER the post-block. -/

open Lean Lean4Terria Lean4Terria.OriginalWaterDust
open OriginalCollision (Vector)

private def field (j : Json) (k : String) := j.getObjValD k
private def jint (j : Json) : Int := j.getInt?.toOption.getD 0
private def jnat (j : Json) : Nat := (jint j).toNat
private def flag (j : Json) : Bool := j.getBool?.toOption.getD false
private def num (j : Json) : Float := (j.getNum?.toOption.map (·.toFloat)).getD 0
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def f32bits (j : Json) : Float32 := Float32.ofBits (jnat j).toUInt32
private def vec (j : Json) : Vector := ⟨f32bits ((arr j)[0]!), f32bits ((arr j)[1]!)⟩
private def bitsOf (j : Json) : Float32 := f32bits (field j "bits")

initialize failures : IO.Ref Nat ← IO.mkRef 0
initialize checks : IO.Ref Nat ← IO.mkRef 0

private def check [BEq α] [Repr α] (tag : String) (model native : α) : IO Unit := do
  checks.modify (· + 1)
  unless model == native do
    failures.modify (· + 1)
    IO.eprintln s!"MISMATCH {tag}: model {reprStr model} native {reprStr native}"

private def stateOf (r : UnifiedRandom) : Array Int × Nat := (r.state.1.map (·.toInt), r.state.2)
private def nativeState (j : Json) : Array Int × Nat := ((arr (field j "table")).map jint, jnat (field j "index"))

/-- The seed's stream advanced to the logged state, or none within the bound. -/
private def reach (seed : Int) (target : Array Int × Nat) : Option (UnifiedRandom × Nat) := Id.run do
  let mut r := UnifiedRandom.seed seed
  for n in [0:400000] do
    if stateOf r == target then return some (r, n)
    r := r.nextInt.2
  return none

private def vecBits (v : Vector) : UInt32 × UInt32 := (v.x.toBits, v.y.toBits)

private def compareDust (tag : String) (d : Particle) (j : Json) : IO Unit := do
  check (tag ++ ".active") d.active (flag (field j "active"))
  check (tag ++ ".type") d.typeId (jnat (field j "type"))
  check (tag ++ ".position") (vecBits d.position) (vecBits (vec (field j "position")))
  check (tag ++ ".velocity") (vecBits d.velocity) (vecBits (vec (field j "velocity")))
  check (tag ++ ".scale") d.scale.toBits (bitsOf (field j "scale")).toBits
  check (tag ++ ".rotation") d.rotation.toBits (bitsOf (field j "rotation")).toBits
  check (tag ++ ".fadeIn") d.fadeIn.toBits (bitsOf (field j "fadeIn")).toBits
  check (tag ++ ".alpha") d.alpha (jint (field j "alpha"))
  check (tag ++ ".frame") #[d.frame.x, d.frame.y, d.frame.w, d.frame.h] ((arr (field j "frame")).map jint)
  check (tag ++ ".noGravity") d.noGravity (flag (field j "noGravity"))
  check (tag ++ ".noLight") d.noLight (flag (field j "noLight"))
  check (tag ++ ".firstFrame") d.firstFrame (flag (field j "firstFrame"))
  check (tag ++ ".color") d.color (jnat (field j "color")).toUInt32

def main (args : List String) : IO UInt32 := do
  let mut calls := 0
  let mut sentinels := 0
  for path in args do
    let some text ← (some <$> IO.FS.readFile path) | pure ()
    let json ← IO.ofExcept (Json.parse text)
    let rows := arr (field json "rows")
    for h : k in [0:rows.size] do
      let row := rows[k]
      let input := field row "input"
      let obs := arr (field row "observations")
      let some entry := obs.find? (fun o => (field o "kind").getStr?.toOption == some "dust") | continue
      let some ret := obs.find? (fun o => (field o "kind").getStr?.toOption == some "dustReturned") |
        throw (IO.userError s!"{path} row {k}: dust without return")
      let tag := s!"{path.splitOn "/" |>.reverse |>.drop 1 |>.head!}#{k}"
      let some (random, drawn) := reach (jint (field input "seed")) (nativeState (field entry "random")) |
        throw (IO.userError s!"{tag}: entry state not reachable from seed")
      let request : OriginalRainAtmosphere.SplashRequest := {
        position := vec (field entry "position"), width := jnat (field entry "width"),
        height := jnat (field entry "height"), typeId := jnat (field entry "type"),
        speed := vec (field entry "speed"), alpha := jint (field entry "alpha"),
        color := (jnat (field entry "color")).toUInt32, scale := f32bits (field entry "scale"),
        rainVelocity := ⟨(num (field input "vx")).toFloat32, (num (field input "vy")).toFloat32⟩ }
      let context : BirthContext := {
        gameMenu := flag (field input "menu"), gamePaused := flag (field input "paused"),
        netMode := jint (field input "net"),
        screenPosition := ⟨(num (field input "screenX")).toFloat32, (num (field input "screenY")).toFloat32⟩,
        screenWidth := jint (field input "width"), screenHeight := jint (field input "height") }
      check (tag ++ " dustWater(waterStyle)") (dustWater (jint (field input "water"))) request.typeId
      check (tag ++ " rain.waterDustType agrees") (OriginalRainAtmosphere.waterDustType (jint (field input "water"))) request.typeId
      let state : State := { pool := { capacity := 6000, drawBudget := 6000, occupied := #[], density := 0 } }
      let born ← IO.ofExcept (birth state context (Request.ofSplash request) random)
      let result ← IO.ofExcept (splash state context request random)
      check (tag ++ " returned slot") result.returnedSlot (jnat (field ret "slot"))
      check (tag ++ " splash and birth return the same slot") result.returnedSlot born.returnedSlot
      check (tag ++ " random after NewDust") (stateOf result.random) (nativeState (field ret "random"))
      let some before := born.state.dustAt? born.returnedSlot | throw (IO.userError s!"{tag}: no returned object")
      compareDust (tag ++ " returned(before post)") before (field ret "dust")
      if result.returnedSlot == sentinelSlot then sentinels := sentinels + 1
      for touched in arr (field (field row "after") "dustTouched") do
        let slot := jnat (field touched "slot")
        let some after := result.state.dustAt? slot | throw (IO.userError s!"{tag}: touched slot {slot} unknown to the model")
        compareDust (tag ++ s!" after post slot {slot}") after touched
        -- The released rain helper computes the same post values.
        let post := OriginalRainAtmosphere.finishSplashDust request before.position before.velocity
        check (tag ++ " finishSplashDust agrees") (vecBits post.position, vecBits post.velocity) (vecBits after.position, vecBits after.velocity)
      calls := calls + 1
      if drawn > 300000 then IO.eprintln s!"{tag}: {drawn} draws before entry"
  IO.println s!"rain corpora: {calls} NewDust calls ({sentinels} sentinel returns), {← checks.get} checks, {← failures.get} mismatches"
  return if (← failures.get) == 0 && calls > 0 then 0 else 1
