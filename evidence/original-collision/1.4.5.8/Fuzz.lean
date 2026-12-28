import Lean
import Lean4Terria.OriginalCollision

open Lean Lean4Terria.OriginalCollision
open Lean4Terria.OriginalWorld (Tile)

structure Cell where
  x : Nat
  y : Nat
  id : Nat
  half : Bool
  slope : Nat
  actuated : Bool
  frameY : Int
  deriving FromJson

structure Run where
  cells : Array Cell
  position : Array Nat
  velocity : Array Nat
  width : Nat
  height : Nat
  falling : Bool
  fall2 : Bool
  gravity : Int
  ignoreDoors : Bool
  ignoreAetherium : Bool
  hoik : Bool
  isSlope : Bool
  walkGravity : Option Nat
  useWorld : Bool
  deriving FromJson

private def readVector (data : Array Nat) : Vector :=
  ⟨Float32.ofBits data[0]!.toUInt32, Float32.ofBits data[1]!.toUInt32⟩

structure Rules where
  solid : Array Nat
  solidTop : Array Nat
  deriving FromJson

private def runCase (world : Grid) (test : Run) : Array Nat := Id.run do
  let grid : Grid := if test.useWorld then world else {
    width := 4200
    height := 1200
    tileAt := fun x y => match test.cells.find? (fun c => c.x == x && c.y == y) with
      | none => default
      | some c => { id := some c.id.toUInt16, shape := if c.half then .halfBlock else
          if c.slope == 0 then .full else .slope c.slope.toUInt8, actuated := c.actuated, frame := some (0, c.frameY) }
    rules := fun id => { solid := id != 3, solidTop := id == 19, platform := id == 19, closedDoor := id == 10 } }
  let position := readVector test.position
  let velocity := readVector test.velocity
  let bits := fun (f : Float32) => f.toBits.toNat
  if let some gravity := test.walkGravity then
    let actual := walkDownSlope grid position velocity test.width test.height (Float32.ofBits gravity.toUInt32)
    return #[bits position.x, bits position.y, bits actual.x, bits actual.y]
  if test.isSlope then
    let actual := slopeCollision grid position velocity test.width test.height test.falling test.ignoreAetherium
    return #[bits actual.position.x, bits actual.position.y, bits actual.velocity.x, bits actual.velocity.y,
      actual.hitAbove.toNat, actual.hitBelow.toNat, actual.stair.toNat, actual.stairFall.toNat]
  let actual := tileCollision grid position velocity test.width test.height
    { fallThrough := test.falling, fall2 := test.fall2, gravityDirection := test.gravity,
      ignoreDoors := test.ignoreDoors, ignoreAetheriumPlatforms := test.ignoreAetherium, hoik := test.hoik }
  return #[bits actual.displacement.x, bits actual.displacement.y, actual.hitAbove.toNat, actual.hitBelow.toNat]

def main (args : List String) : IO Unit := do
  let [input, output, worldPath, rulesPath] := args
    | throw (IO.userError "Usage: Fuzz CASES.json OUTPUT.json WORLD.wld RULES.json")
  let raw ← IO.FS.readFile input
  let cases : Array Run ← IO.ofExcept ((Json.parse raw >>= fromJson?) |>.mapError IO.userError)
  let world ← IO.ofExcept ((← IO.FS.readBinFile worldPath) |> Lean4Terria.OriginalWorld.decode |>.mapError IO.userError)
  let tables : Rules ← IO.ofExcept ((Json.parse (← IO.FS.readFile rulesPath) >>= fromJson?) |>.mapError IO.userError)
  let grid := Grid.ofTerrain world fun id =>
    { solid := tables.solid.contains id.toNat, solidTop := tables.solidTop.contains id.toNat, platform := id == 19 }
  IO.FS.writeFile output (toJson (cases.map (runCase grid))).compress
