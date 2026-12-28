import Lean4Terria.OriginalSession

open Lean4Terria OriginalCollision OriginalItems

abbrev Obs := Bool × Nat × Nat × UInt32 × UInt32 × UInt32 × UInt32 × Bool × Nat × Bool × Bool × Bool × Nat

structure Frame where
  left : Bool := false
  right : Bool := false
  target : Option OriginalMining.Cell := none
  fluid : Option (Nat × Nat) := none
  player : UInt32 × UInt32 × UInt32 × UInt32 × Bool × Nat × Bool × Nat × Nat
  inventory : Array (Nat × UInt16 × Nat)
  items : Array Obs
  deriving Inhabited

structure Scenario where
  name : String
  position : Vector
  tiles : Array (Nat × Nat × UInt16 × Bool)
  liquids : Array (Nat × Nat × Nat × Nat)
  spawns : Array (Int × Int × UInt16 × Nat)
  inventory : Array (Nat × UInt16 × Nat)
  liveLiquid : Bool
  frames : Array Frame

def observe (drop : Option Drop) : Obs :=
  match drop with
  | none => (false, 0, 0, 0, 0, 0, 0, false, 0, false, false, false, 0)
  | some d =>
    let l := d.liquid
    (true, d.stack.item.toNat, d.stack.count, d.position.x.toBits, d.position.y.toBits,
      d.velocity.x.toBits, d.velocity.y.toBits, l.wet, l.wetCount, l.lavaWet, l.honeyWet, l.shimmerWet, d.age)

def runScenario (terrain : OriginalWorld.Terrain) (sc : Scenario) : IO Unit := do
  let mut t := terrain
  for (x, y, id, active) in sc.tiles do
    let tile : OriginalWorld.Tile := if active then { id := some id, frame := some (0, 0) } else {}
    t := (t.replaceTile x y tile).getD t
  for (x, y, amount, kind) in sc.liquids do
    let tile := {(t.tile? x y).getD default with liquid := some ⟨OriginalLiquid.kindOf kind, amount.toUInt8⟩}
    t := (t.replaceTile x y tile).getD t
  let grid := Grid.ofTerrain t OriginalTileRules.collision
  let mut inventory : Inventory := Array.replicate 50 none
  for (slot, item, count) in sc.inventory do inventory := inventory.set! slot (some (.ofItem item count))
  let mut items : WorldItems := #[]
  let mut rng := UnifiedRandom.seed 4242
  for (x, y, item, count) in sc.spawns do
    (items, rng) := spawnStackAt items ⟨single x, single y⟩ (.ofItem item count) rng (some grid)
  let mut state : OriginalSession.State := {
    terrain := t, inventory, worldItems := items
    player := { body := { position := sc.position, velocity := ⟨0, 0⟩, fallStart := tileIndex sc.position.y } }
    itemRandom := UnifiedRandom.seed 42
    liquids := if sc.liveLiquid then some {
      liquid := { terrain := t, rng := UnifiedRandom.seed 42 }
      hooks := OriginalLiquid.objectHooks
    } else none }
  for k in [:sc.frames.size] do
    let f := sc.frames[k]!
    state := state.step { left := f.left, right := f.right } 0 f.target.isSome f.target
    let b := state.player.body
    let p := state.playerLiquid
    let actualPlayer := (b.position.x.toBits, b.position.y.toBits, b.velocity.x.toBits,
      b.velocity.y.toBits, p.wet, p.wetCount, p.honeyWet, state.itemUse.itemTime, state.itemUse.itemAnimation)
    unless actualPlayer == f.player do
      throw (IO.userError s!"{sc.name} player frame {k+1}: {repr actualPlayer} != {repr f.player}")
    let carried := state.carriedItems
    let actualInventory := (Array.range carried.size).filterMap fun i =>
      (carried[i]?.join).map fun d => (i, d.item, d.count)
    unless actualInventory == f.inventory do
      throw (IO.userError s!"{sc.name} inventory frame {k+1}: {repr actualInventory} != {repr f.inventory}")
    for i in [:f.items.size] do
      let expected := f.items[i]!
      let actual := observe (state.worldItems[i]?.join)
      unless (if expected.1 then actual == expected else !actual.1) do
        throw (IO.userError s!"{sc.name} slot {i} frame {k+1}: {repr actual} != {repr expected}")
    if let (some cell, some fluid) := (f.target, f.fluid) then
      let actual := (state.terrain.tile? cell.x cell.y).bind (·.liquid)
      let observed := (actual.map fun l => (l.amount.toNat, OriginalLiquid.kindCode l.kind)).getD (0, 0)
      unless observed == fluid do throw (IO.userError s!"{sc.name} fluid frame {k+1}: {repr observed} != {repr fluid}")
  IO.println s!"{sc.name}: {sc.frames.size}/{sc.frames.size} mixed session frames match"

-- SCENARIOS

#eval show IO Unit from do
  let bytes ← IO.FS.readBinFile ".lake/original-world-item-liquid/1.4.5.8/probe/source/seed42_small.wld"
  let terrain ← IO.ofExcept ((OriginalWorld.decode bytes).mapError IO.userError)
  for scenario in scenarios do runScenario terrain scenario
