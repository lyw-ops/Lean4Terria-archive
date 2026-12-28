import Lean
import Lean4Terria.OriginalTree

open Lean Lean4Terria
open OriginalCollision (Grid Vector)

structure NativeDrop where
  slot : Nat
  item : Nat
  count : Nat
  position : Array Nat
  velocity : Array Nat
  age : Nat
  grabbed : Bool
  deriving FromJson, BEq, Repr

structure Frame where
  frame : Nat
  removed : Array (Array Nat)
  before : Array NativeDrop
  after : Array NativeDrop
  deriving FromJson

structure Scenario where
  name : String
  frames : Array Frame
  deriving FromJson

def pos (bits : Array Nat) : Vector :=
  ⟨Float32.ofBits bits[0]!.toUInt32, Float32.ofBits bits[1]!.toUInt32⟩

def bits (point : Vector) : Array Nat :=
  #[point.x.toBits.toNat, point.y.toBits.toNat]

def compare (base : OriginalWorld.Terrain) (scenario : Scenario) : IO Unit := do
  let mut terrain := base
  let mut count := 0
  let mut mismatches := 0
  for f in scenario.frames do
    for cell in f.removed do
      let x := cell[0]!
      let y := cell[1]!
      if let some tile := terrain.tile? x y then
        terrain := (terrain.replaceTile x y (OriginalMining.clearGround tile)).getD terrain
    if f.before.isEmpty then continue
    count := count + 1
    let grid := Grid.ofTerrain terrain OriginalTileRules.collision
    let n := f.before.foldl (fun n d => max n (d.slot + 1)) 0
    let items := f.before.foldl (init := Array.replicate n none) fun a d =>
      a.set! d.slot (some (⟨.ofItem d.item.toUInt16 d.count, pos d.position, pos d.velocity, d.grabbed, d.age⟩ : OriginalItems.Drop))
    let updated := OriginalItems.updateDry grid items
    let mut actual := #[]
    for i in [:updated.size] do
      if let some drop := updated[i]! then
        actual := actual.push ⟨i, drop.stack.item.toNat, drop.stack.count, bits drop.position,
          bits drop.velocity, drop.age, drop.beingGrabbed⟩
    if actual != f.after then
      if mismatches == 0 then
        let edge := max actual.size f.after.size
        let i := (List.range edge).find? fun i => actual[i]? != f.after[i]?
        let i := i.getD 0
        IO.println s!"{scenario.name} t{f.frame}: {repr actual[i]?} expected {repr f.after[i]?}"
      mismatches := mismatches + 1
  IO.println s!"{scenario.name}: {count - mismatches}/{count} nonempty item-stage frames"

def main (args : List String) : IO Unit := do
  let [source, fixtures] := args | throw (IO.userError "CompareMotion WORLD FIXTURES")
  let bytes ← IO.FS.readBinFile source
  let terrain ← IO.ofExcept ((OriginalWorld.decodeArchive bytes).map (·.terrain) |>.mapError IO.userError)
  let payload ← IO.FS.readFile fixtures
  let scenarios ← IO.ofExcept ((Json.parse payload >>= fromJson? (α := Array Scenario)).mapError IO.userError)
  for scenario in scenarios do compare terrain scenario
