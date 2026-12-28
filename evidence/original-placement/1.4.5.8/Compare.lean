import Lean
import Lean4Terria.OriginalSession

open Lean Lean4Terria
open OriginalCollision (Vector)
open OriginalItemUse (Timing)
open OriginalMining (Cell)
open OriginalWorld (Terrain TileShape)

deriving instance FromJson for Timing

structure CellCheck where
  x : Nat
  y : Nat
  tile : Option Nat
  shape : Nat
  wall : Nat
  deriving FromJson, BEq, Repr

structure Frame where
  x : Nat
  y : Nat
  held : Bool
  slot : Array Nat
  drops : Array Nat
  position : Array Nat
  velocity : Array Nat
  timing : Timing
  terrain : Array CellCheck
  deriving FromJson

structure Case where
  name : String
  initial : Array Nat
  copper : Bool
  terrain : Array CellCheck
  frames : Array Frame
  deriving FromJson

private def toShape (n : Nat) : TileShape :=
  match n with
  | 0 => .full
  | 5 => .halfBlock
  | slope => .slope slope.toUInt8

private def shapeNumber : TileShape → Nat
  | .full => 0
  | .halfBlock => 5
  | .slope slope => slope.toNat

private def withPatch (terrain : Terrain) (seed : Array CellCheck) : Terrain :=
  seed.foldl (init := terrain) fun terrain cell =>
    let old := (terrain.tile? cell.x cell.y).getD default
    let tile := { old with id := cell.tile.map Nat.toUInt16, shape := toShape cell.shape, wall := cell.wall.toUInt16 }
    (terrain.replaceTile cell.x cell.y tile).getD terrain

private def vecBits (v : Vector) : Array Nat :=
  #[v.x.toBits.toNat, v.y.toBits.toNat]

private def check (terrain : Terrain) (fixture : Case) : IO Nat := do
  let initial ← IO.ofExcept ((OriginalSession.start (withPatch terrain fixture.terrain)).mapError IO.userError)
  let slots : OriginalItems.Inventory := (Array.replicate 50 none).set! 0 (some (.ofItem fixture.initial[0]!.toUInt16 fixture.initial[1]!))
  let slots := if fixture.copper then slots.set! 1 (some (.ofItem 3509)) else slots
  let mut state := { initial with inventory := slots }
  let mut exact := 0
  for index in [:fixture.frames.size] do
    let some expected := fixture.frames[index]? | continue
    state := state.step {} 0 expected.held (some ⟨expected.x, expected.y⟩)
    let slot := match state.inventory[0]?.join with
      | some stack => #[stack.item.toNat, stack.count]
      | none => #[0, 0]
    let drops := state.worldItems.filterMap (·.map (fun drop => drop.stack.item.toNat))
    let body := state.player.body
    let pos := vecBits body.position
    let vel := vecBits body.velocity
    let changed := expected.terrain.find? fun cell =>
      let actual := (state.terrain.tile? cell.x cell.y).getD default
      actual.id.map UInt16.toNat != cell.tile || shapeNumber actual.shape != cell.shape ||
        actual.wall.toNat != cell.wall
    if slot == expected.slot && drops == expected.drops && pos == expected.position && vel == expected.velocity &&
        state.itemUse == expected.timing && changed.isNone then exact := exact + 1
    else if index + 1 - exact ≤ 2 then
      IO.println s!"{fixture.name} tick {index + 1}: actual slot {slot}, expected {expected.slot}"
      IO.println s!"Drops {drops}, expected {expected.drops}"
      IO.println s!"Timing {repr state.itemUse}\nExpected {repr expected.timing}"
      IO.println s!"Position and velocity {pos} {vel}, expected {expected.position} {expected.velocity}"
      if let some cell := changed then
        IO.println s!"Tile expected {repr cell}; actual {repr (state.terrain.tile? cell.x cell.y)}"
  IO.println s!"{fixture.name}: {exact}/{fixture.frames.size}"
  return exact

def main (args : List String) : IO Unit := do
  let [path, world] := args | throw (IO.userError "Usage: Compare.lean REFERENCE WORLD")
  let text ← IO.FS.readFile path
  let reference ← IO.ofExcept ((Json.parse text >>= fromJson? (α := Array Case)).mapError IO.userError)
  let bytes ← IO.FS.readBinFile world
  let terrain ← IO.ofExcept ((OriginalWorld.decode bytes).mapError IO.userError)
  let mut count := 0
  let mut total := 0
  for test in reference do
    let passed ← check terrain test
    count := count + passed
    total := total + test.frames.size
  IO.println s!"Native placement frames: {count}/{total} across {reference.size} scenes"
  unless count == total do throw (IO.userError "Placement replay mismatch")
