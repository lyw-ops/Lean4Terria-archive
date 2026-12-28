import Lean.Data.Json
import Lean4Terria.OriginalGore
import Lean4Terria.OriginalTileRules

open Lean Lean4Terria
open OriginalCollision (Vector)

private def a (j : Json) := j.getArr?.toOption.getD #[]
private def n (j : Json) := j.getNat?.toOption.getD 0
private def i (j : Json) := j.getInt?.toOption.getD 0
private def b (j : Json) := j.getBool?.toOption.getD false
private def f (j : Json) (key : String) := j.getObjValD key
private def bits (v : Vector) := (v.x.toBits, v.y.toBits)
private def v (j : Json) : Vector :=
  ⟨Float32.ofBits (n (a j)[0]!).toUInt32, Float32.ofBits (n (a j)[1]!).toUInt32⟩

private def check [BEq α] [Repr α] (label : String) (x y : α) : IO Unit :=
  unless x == y do throw (IO.userError s!"{label}: Lean {repr x}, original {repr y}")

private def state (label : String) (p : OriginalGore.Particle) (row : Json) : IO Unit := do
  check (label ++ " position") (bits p.position) (bits (v (f row "position")))
  check (label ++ " velocity") (bits p.velocity) (bits (v (f row "velocity")))
  check (label ++ " flags") (p.typeId,p.active,p.sticky,p.behindTiles,p.frameCounter)
    (n (f row "type"),b (f row "active"),b (f row "sticky"),b (f row "behindTiles"),n (f row "frameCounter"))
  check (label ++ " alpha and lifetime") (p.alpha,p.timeLeft) (i (f row "alpha"),i (f row "timeLeft"))
  check (label ++ " rotation/scale/light") (p.rotation.toBits,p.scale.toBits,p.light.toBits)
    ((n (f row "rotation")).toUInt32,(n (f row "scale")).toUInt32,(n (f row "light")).toUInt32)

private def rng (label : String) (random : UnifiedRandom) (row : Json) : IO Unit := do
  check (label ++ " random cursor") random.state.2 (n (f row "index"))
  check (label ++ " random table") (random.state.1.map Int32.toInt) ((a (f row "random")).map i)

def main (args : List String) : IO Unit := do
  let [file] := args | throw (IO.userError "expected original update trace")
  let j ← IO.ofExcept (Json.parse (← IO.FS.readFile file))
  let grid : OriginalCollision.Grid := {
    width := 4200, height := 1200, rules := OriginalTileRules.collision
    tileAt := fun x y =>
      if (2800 ≤ x && x ≤ 3500 && 600 ≤ y && y ≤ 604) || (x == 3010 && 580 ≤ y && y ≤ 599) then
        { id := some 1 } else {} }
  let mut updates := 0
  for c in a (f j "cases") do
    let typ := n (f c "type")
    let seed := i (f c "seed")
    -- The fixture velocities/scales are inputs, not recorded post-update outputs.
    let vv := a (f c "velocity")
    let pos := a (f c "position")
    let readNumber := fun (j : Json) =>
      ((fromJson? j : Except String Float).toOption.getD 0).toFloat32
    let request : OriginalGore.Request := {
      typeId := typ, position := ⟨readNumber pos[0]!, readNumber pos[1]!⟩
      velocity := ⟨readNumber vv[0]!,readNumber vv[1]!⟩
      scale := if f c "scale" == Json.null then 1 else readNumber (f c "scale") }
    let pool : OriginalGore.Pool := if f c "hole" == Json.null then {} else {
      particles := (Array.range 600).map fun slot => { active := Int.ofNat slot != i (f c "hole") } }
    let (pool,slot,random) ← IO.ofExcept ((pool.spawn grid request (UnifiedRandom.seed seed)
      (f c "blocked" != Json.null)).mapError IO.userError)
    check s!"type {typ} initial slot" slot (n (f c "slot"))
    if f c "random" != Json.null then rng s!"type {typ} allocation" random c
    if f c "initial" == Json.null then continue
    let mut particle := pool.particles[slot]!
    -- Declared initial fixture fields, applied once after NewGore in both runs.
    if f c "sticky" != Json.null then particle := { particle with sticky := b (f c "sticky") }
    if f c "timeLeft" != Json.null then particle := { particle with timeLeft := i (f c "timeLeft") }
    if f c "alpha" != Json.null then particle := { particle with alpha := i (f c "alpha") }
    state s!"type {typ} initial" particle (f c "initial")
    rng s!"type {typ} initial" random (f c "initial")
    let rows := a (f c "rows")
    for tick in [:rows.size] do
      let loaded := if f c "loaded" != Json.null then b (f c "loaded")
        else if f j "loadedTextures" != Json.null then b (f j "loadedTextures") else true
      particle ← IO.ofExcept ((OriginalGore.update grid particle loaded).mapError IO.userError)
      state s!"type {typ} seed {seed} tick {tick+1}" particle rows[tick]!
      rng s!"type {typ} seed {seed} tick {tick+1}" random rows[tick]!
      updates := updates + 1
  IO.println s!"PASS {(a (f j "cases")).size} NewGore and {updates} continuous Gore.Update calls, full state and RNG every tick"
