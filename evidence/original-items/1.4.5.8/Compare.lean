import Lean
import Lean4Terria.OriginalSession

open Lean Lean4Terria
open OriginalCollision (Grid Vector)
open OriginalItems
open OriginalPlayerCollision (Body)
open OriginalWorld (Terrain)

structure DropRecord where
  slot : Nat
  item : Nat
  count : Nat
  position : Array Nat
  velocity : Array Nat
  grabbed : Bool
  age : Nat
  wet : Bool
  deriving FromJson, BEq, Repr

structure Frame where
  position : Array Nat
  velocity : Array Nat
  slots : Array (Array Nat)
  grabbed : Array DropRecord
  updated : Array DropRecord
  target : Option Nat
  mining : Bool
  left : Bool
  right : Bool
  jump : Bool
  deriving FromJson

structure Scenario where
  name : String
  target : Array Nat
  initial : Array (Array Nat)
  initialTile : Nat
  replaced : Bool
  frames : Array Frame
  deriving FromJson

private def vector (bits : Array Nat) : Vector :=
  ⟨Float32.ofBits bits[0]!.toUInt32, Float32.ofBits bits[1]!.toUInt32⟩

private def vecBits (v : Vector) : Array Nat :=
  #[v.x.toBits.toNat, v.y.toBits.toNat]

private def DropRecord.drop (r : DropRecord) : Drop :=
  { stack := .ofItem r.item.toUInt16 r.count
    position := vector r.position
    velocity := vector r.velocity
    beingGrabbed := r.grabbed
    age := r.age }

private def snapshot (items : WorldItems) : Array DropRecord := Id.run do
  let mut result := #[]
  for index in [:items.size] do
    let some drop := items[index]?.join | continue
    result := result.push {
      slot := index
      item := drop.stack.item.toNat
      count := drop.stack.count
      position := vecBits drop.position
      velocity := vecBits drop.velocity
      grabbed := drop.beingGrabbed
      age := drop.age
      wet := false
    }
  return result

private def slots (inventory : Inventory) : Array (Array Nat) := Id.run do
  let mut result := #[]
  for index in [:inventory.size] do
    let some stack := inventory[index]?.join | continue
    result := result.push #[index, stack.item.toNat, stack.count]
  return result

private def tilesAfter (terrain : Terrain) (x y : Nat) (id : Option Nat) (forceFull := false) : Terrain :=
  let tile := (terrain.tile? x y).getD default
  let newTile := { tile with id := id.map Nat.toUInt16, shape := if forceFull then .full else tile.shape }
  (terrain.replaceTile x y newTile).getD terrain

private def verify (terrain : Terrain) (scenario : Scenario) : IO (Nat × Nat) := do
  let x := scenario.target[0]!
  let y := scenario.target[1]!
  let initial ← IO.ofExcept ((OriginalSession.start terrain).mapError IO.userError)
  let header := terrain.header
  let mut player := initial.player
  let mut terrain := tilesAfter terrain x y (some scenario.initialTile) scenario.replaced
  let mut inventory : Inventory := Array.replicate 50 none
  for slot in scenario.initial do
    inventory := inventory.set! slot[0]! (some (.ofItem slot[1]!.toUInt16 slot[2]!))
  let mut items : WorldItems := #[none, none]
  let mut checked := 0
  let mut exact := 0
  for frameIndex in [:scenario.frames.size] do
    let some frame := scenario.frames[frameIndex]? | continue
    let moving := (player.prepareDryTick header.width header.surface).beginOnFoot
      { left := frame.left, right := frame.right, jump := frame.jump }
    let (nextInventory, grabbed) := grab moving.body false inventory items
    player := { moving with body.position := vector frame.position, body.velocity := vector frame.velocity }
    let mut grabbed := grabbed
    for fresh in frame.grabbed do
      if (items[fresh.slot]?.join).isNone then
        grabbed := grabbed.set! fresh.slot (some fresh.drop)
    terrain := tilesAfter terrain x y frame.target
    let grid := Grid.ofTerrain terrain OriginalTileRules.collision
    let updated := updateDry grid grabbed
    let nativeDry := !frame.grabbed.any (·.wet) && !frame.updated.any (·.wet)
    if nativeDry then
      checked := checked + 1
      if snapshot grabbed == frame.grabbed && snapshot updated == frame.updated &&
          slots nextInventory == frame.slots then
        exact := exact + 1
      else if checked - exact ≤ 3 then
        IO.println s!"{scenario.name}/{frameIndex + 1}: grab native {repr frame.grabbed}, Lean {repr (snapshot grabbed)}"
        IO.println s!"  update native {repr frame.updated}, Lean {repr (snapshot updated)}"
        IO.println s!"  slots native {repr frame.slots}, Lean {repr (slots nextInventory)}"
    inventory := nextInventory
    items := updated
  IO.println s!"{scenario.name}: {exact}/{checked}"
  return (exact, checked)

structure SpawnCase where
  seed : Int
  rows : Array DropRecord
  deriving FromJson

structure SpawnSuite where
  seeds : Array (String × Int)
  spawns : Array SpawnCase
  deriving FromJson

private def verifySpawn (path : String) : IO Unit := do
  let text ← IO.FS.readFile path
  let suite ← IO.ofExcept ((Json.parse text >>= fromJson? (α := SpawnSuite)).mapError IO.userError)
  for (seed, expected) in suite.seeds do
    let actual := OriginalWorld.numericSeed seed
    unless actual == expected do
      throw (IO.userError s!"Seed {repr seed}: expected {expected}, got {actual}")
  IO.println s!"World seed translation: {suite.seeds.size}/{suite.seeds.size}"
  let mut count := 0
  for check in suite.spawns do
    let mut rng := UnifiedRandom.seed check.seed
    let mut items : WorldItems := #[]
    for row in check.rows do
      let (next, random) := spawnBlock items ⟨2104 + row.slot, 301⟩ row.item.toUInt16 rng
      rng := random
      items := next
      count := count + 1
    unless snapshot items == check.rows do
      for row in snapshot items do
        unless some row == check.rows[row.slot]? do
          IO.println s!"Seed {check.seed}, slot {row.slot}: expected {repr check.rows[row.slot]?}; got {repr row}"
      throw (IO.userError "Original spawn mismatch")
  IO.println s!"Native seeded block spawns: {count}/{count}"

private def verifyMerge (path : String) (terrain : Terrain) : IO Unit := do
  let text ← IO.FS.readFile path
  let scenarios ← IO.ofExcept ((Json.parse text >>= fromJson? (α := Array (Array (Array DropRecord)))).mapError IO.userError)
  let grid := Grid.ofTerrain terrain OriginalTileRules.collision
  let mut count := 0
  for scenarioIndex in [:scenarios.size] do
    let frames := scenarios[scenarioIndex]?.getD #[]
    let initial := frames[0]?.getD #[]
    let mut items : WorldItems := Array.replicate initial.size none
    for drop in initial do
      items := items.set! drop.slot (some drop.drop)
    for frame in [1:frames.size] do
      items := updateDry grid items
      let actual := snapshot items
      let expected := frames[frame]?.getD #[]
      unless actual == expected do
        throw (IO.userError s!"Native merge mismatch at case {scenarioIndex}, frame {frame}. Native {repr expected}. Lean {repr actual}")
      count := count + 1
  IO.println s!"Native merging and motion: {count}/{count}"

def main (args : List String) : IO Unit := do
  let [reference, world, spawn, merge] := args | throw (IO.userError "Usage: Compare.lean REFERENCE WORLD SPAWN MERGE")
  verifySpawn spawn
  let text ← IO.FS.readFile reference
  let scenarios ← IO.ofExcept ((Json.parse text >>= fromJson? (α := Array Scenario)).mapError IO.userError)
  let bytes ← IO.FS.readBinFile world
  let terrain ← IO.ofExcept ((OriginalWorld.decode bytes).mapError IO.userError)
  verifyMerge merge terrain
  let mut exact := 0
  let mut checked := 0
  for scenario in scenarios do
    let (ok, total) ← verify terrain scenario
    exact := exact + ok
    checked := checked + total
  IO.println s!"Native dry item frames: {exact}/{checked}"
  unless exact == checked do throw (IO.userError "Original item replay mismatch")
