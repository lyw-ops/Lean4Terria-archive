import Lean4Terria.OriginalSession
import Lean4Terria.OriginalWorldExport

open Lean4Terria OriginalItems OriginalWorld OriginalBanks
open OriginalCollision (Vector)

abbrev Slot := Nat × UInt16 × Nat × UInt8

structure Snapshot where
  inventory : Array Slot
  mouse : UInt16 × Nat × UInt8
  chests : Array (Nat × Array Slot)
  banks : Array (Kind × Array Slot)
  deriving Inhabited

structure Case where
  name : String
  index : Nat
  batches : Array Nat
  seed : Int
  position : Vector
  near : Bool := true
  opened : Option Nat := none
  tiles : Array (Nat × Nat × Int × Bool × UInt8 × Nat × Int × Int)
  before : Snapshot
  after : Array Snapshot
  available : Array Nat
  nextRand : Int

def applyInventory (slots : Array Slot) (n : Nat) : Inventory :=
  slots.foldl (fun out (i, id, count, prefixId) =>
    out.set! i (some { item := id, count, prefixId })) (Array.replicate n none)

def showInventory (items : Inventory) : Array Slot :=
  (Array.range items.size).filterMap fun i =>
    (items[i]?.join).map (fun item => (i, item.item, item.count, item.prefixId))

def showCursor (item : Option Stack) : UInt16 × Nat × UInt8 :=
  match item with | some it => (it.item, it.count, it.prefixId) | none => (0, 0, 0)

def check (sc : String) (got want : α) [BEq α] [Repr α] : IO Unit := do
  unless got == want do throw (IO.userError s!"{sc}:\n  Lean {repr got}\n  Native {repr want}")

def compareSnapshot (where_ : String) (state : OriginalSession.State) (expected : Snapshot) : IO Unit := do
  check s!"{where_} inventory" (showInventory state.carriedItems) expected.inventory
  check s!"{where_} cursor" (showCursor state.mouseItem) expected.mouse
  for (idx, items) in expected.chests do
    let some chest := state.chests[idx]? | throw (IO.userError s!"Missing chest {idx}")
    let contents := chest.items.map (·.bind OriginalChests.stack?)
    check s!"{where_} chest {idx}" (showInventory contents) items
  for (kind, items) in expected.banks do
    check s!"{where_} bank {kind.name}" (showInventory (state.banks.items kind)) items

def replay (terrain : Terrain) (chests : Array Chest) (sc : Case) : IO Unit := do
  let mut terrain := terrain
  for (x, y, id, actuated, amount, kind, fx, fy) in sc.tiles do
    let old := (terrain.tile? x y).getD default
    let tile := { old with
      id := if id < 0 then none else some id.toNat.toUInt16
      actuated, frame := if id < 0 then none else some (fx, fy)
      liquid := if amount == 0 then none else some ⟨OriginalLiquid.kindOf kind, amount⟩ }
    terrain := (terrain.replaceTile x y tile).getD terrain
  let carried := applyInventory sc.before.inventory 58
  let (mouseId, mouseCount, mousePrefix) := sc.before.mouse
  let mouseItem := if mouseId == 0 then none else some { item := mouseId, count := mouseCount, prefixId := mousePrefix }
  let mut chests := chests
  let mut banks : Stores := {}
  for (idx, items) in sc.before.chests do
    let some old := chests[idx]? | throw (IO.userError s!"Unknown fixture chest {idx}")
    chests := chests.set! idx { old with
      items := (applyInventory items old.items.size).map (·.map OriginalChests.ofStack) }
  for (kind, items) in sc.before.banks do banks := banks.replace kind (applyInventory items 40)
  let mut state : OriginalSession.State := {
    terrain, chests, banks, mouseItem
    player := { body := { position := sc.position, velocity := ⟨0, 0⟩ } }
    inventory := carried.extract 0 50, coinAndAmmo := carried.extract 50 58
    craftRandom := UnifiedRandom.seed sc.seed
    openStorage := sc.opened.map .chest }
  check s!"{sc.name} available order" (state.availableRecipes sc.near) sc.available
  for i in [:sc.batches.size] do
    state := (state.craftRecipe sc.near sc.index sc.batches[i]!).getD state
    compareSnapshot s!"{sc.name} batch {i + 1}" state sc.after[i]!
  check s!"{sc.name} next crafting random" state.craftRandom.nextInt.1 sc.nextRand
  IO.println s!"{sc.name}: {sc.available.size} recipe indices, {sc.batches.size} batches, storage, cursor and RNG agree"

-- CASES

#eval show IO Unit from do
  let world := ".lake/original-recipe-catalog/1.4.5.8/probe/work/seed42_recipes.wld"
  let archive ← IO.ofExcept ((decodeArchive (← IO.FS.readBinFile world)).mapError IO.userError)
  let chests ← IO.ofExcept (archive.readChests.mapError IO.userError)
  for sc in cases do replay archive.terrain chests sc
  IO.println s!"{cases.size}/{cases.size} production crafting scenarios"
