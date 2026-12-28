import Lean
import Lean4Terria.OriginalPlayerCollision

open Lean Lean4Terria.OriginalPlayerCollision
open Lean4Terria.OriginalCollision (Grid Vector)
open Lean4Terria.OriginalWorld (TileShape)

structure Cell where
  x : Nat
  y : Nat
  id : Nat
  shape : Nat
  actuated : Bool
  frameY : Int
  amount : Nat
  lava : Bool
  deriving FromJson

structure Probe where
  op : Nat
  position : Array Nat
  velocity : Array Nat
  width : Nat
  height : Nat
  gravity : Int
  flag : Bool
  gfx : Nat
  stepSpeed : Nat
  cells : Array Cell
  fallThrough : Bool
  deriving FromJson

private def f32 (n : Nat) : Float32 := Float32.ofBits n.toUInt32
private def vec (ns : Array Nat) : Vector := ⟨f32 ns[0]!, f32 ns[1]!⟩
private def bits (f : Float32) : Nat := f.toBits.toNat

private def run (p : Probe) : Array Nat := Id.run do
  let terrain : Grid := {
    width := 8401
    height := 2401
    rules := fun id => { solid := id == 1 || id == 19, solidTop := id == 19, platform := id == 19 }
    tileAt := fun x y => match p.cells.find? (fun c => c.x == x && c.y == y) with
      | none => default
      | some c => {
        id := if c.id == 0 then none else some c.id.toUInt16
        shape := if c.shape == 0 then .full else if c.shape == 1 then .halfBlock else .slope (c.shape - 1).toUInt8
        actuated := c.actuated
        frame := some (0,c.frameY)
        liquid := if c.amount == 0 then none else some { kind := if c.lava then .lava else .water, amount := c.amount.toUInt8 } } }
  let body : Body := {
    position := vec p.position
    velocity := vec p.velocity
    width := p.width
    height := p.height
    gravityDirection := (Int32.ofInt p.gravity).toFloat32
    controlUp := p.flag
    waterWalk := p.flag
    gfxOffY := f32 p.gfx
    stepSpeed := f32 p.stepSpeed }
  if p.op == 12 then
    let result := Lean4Terria.OriginalCollision.waterCollision terrain body.position body.velocity body.width body.height
      p.fallThrough p.flag
    return #[bits result.x, bits result.y]
  let result := if p.op == 13 then body.stepUp terrain else body.stepDown terrain
  return #[bits result.position.x, bits result.position.y, bits result.velocity.x, bits result.velocity.y,
    bits result.stepSpeed, bits result.gfxOffY]

def main (args : List String) : IO Unit := do
  let [filename, destination] := args | throw (IO.userError "Usage: Parts CASES.json OUTPUT.json")
  let raw ← IO.FS.readFile filename
  let cases : Array Probe ← IO.ofExcept ((Json.parse raw >>= fromJson?) |>.mapError IO.userError)
  IO.FS.writeFile destination (toJson (cases.map run)).compress
