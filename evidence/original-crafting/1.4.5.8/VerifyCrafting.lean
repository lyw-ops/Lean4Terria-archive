import Lean
import Lean4Terria.OriginalCrafting
import Lean4Terria.OriginalPlacement

open Lean Lean4Terria
open OriginalItems (Stack Inventory)
open OriginalMining (Cell)
open OriginalWorld (Terrain)

structure CraftCase where
  name : String
  frame : Nat
  recipe : Nat
  slots : Array (Array Nat)
  after : Array (Array Nat)
  cursor : Array Nat
  cursorAfter : Array Nat
  pos : Array Nat
  deriving FromJson

structure PlacementCase where
  pos : Array Nat
  target : Array Nat
  reset : Array (Array Nat)
  timing : Array Nat
  tiles : Array (Array Nat)
  deriving FromJson

structure Fixture where
  craft : Array CraftCase
  place : PlacementCase
  deriving FromJson

def check (b : Bool) (message : String) : IO Unit :=
  unless b do throw (IO.userError message)

def rowStack (data : Array Nat) (offset : Nat := 0) : Option Stack :=
  if data[offset]! == 0 || data[offset+1]! == 0 then none else some {
    item := data[offset]!.toUInt16
    count := data[offset+1]!
    prefixId := data[offset+2]!.toUInt8 }

def inventoryOf (rows : Array (Array Nat)) : Inventory :=
  rows.foldl (fun inventory row => inventory.set! row[0]! (rowStack row 1)) (Array.replicate 50 none)

def bodyOf (bits : Array Nat) : OriginalPlayerCollision.Body :=
  { position := ⟨Float32.ofBits bits[0]!.toUInt32, Float32.ofBits bits[1]!.toUInt32⟩
    velocity := ⟨0, 0⟩ }

def compareRecipe (terrain : Terrain) (exampleData : CraftCase) : IO Unit := do
  let inventory := inventoryOf exampleData.slots
  let recipes := OriginalCrafting.available terrain (bodyOf exampleData.pos) inventory
  let some recipe := recipes.find? (·.index == exampleData.recipe)
    | throw (IO.userError s!"{exampleData.name} t{exampleData.frame}: unavailable recipe")
  let result := OriginalCrafting.craft inventory (rowStack exampleData.cursor) recipe
  let expected := inventoryOf exampleData.after
  check (result.inventory == expected && result.mouseItem == rowStack exampleData.cursorAfter)
    s!"{exampleData.name} t{exampleData.frame}: crafting differed. {repr result.inventory}, {repr result.mouseItem}"

def comparePlacement (terrain : Terrain) (ex : PlacementCase) : IO Unit := do
  let terrain := ex.reset.foldl (fun terrain row =>
    (terrain.replaceTile row[0]! row[1]! (OriginalMining.clearGround ((terrain.tile? row[0]! row[1]!).getD default))).getD terrain) terrain
  let target : Cell := ⟨ex.target[0]!, ex.target[1]!⟩
  let result := OriginalPlacement.advance terrain (bodyOf ex.pos) {} (.ofItem 36) 18 true (some target)
  check (result.stack.any (·.count == 0) && #[result.timing.itemAnimation, result.timing.itemTime] == ex.timing) "Bench placement consumption or timing"
  for expected in ex.tiles do
    let (x, y) := (expected[0]!, expected[1]!)
    check ((result.terrain.tile? x y).any fun tile =>
      tile.id == some 18 && tile.frame == some (Int.ofNat expected[2]!, Int.ofNat expected[3]!)) "Bench footprint or frame"
  let inv := inventoryOf #[#[2, 9, 9, 0]]
  check (((OriginalCrafting.available terrain (bodyOf ex.pos) inv).map (·.index)) == #[299]) "Insufficient wood before bench"
  check (((OriginalCrafting.available result.terrain (bodyOf ex.pos) inv).map (·.index)) == #[299, 973])
    "Workbench recipes must become available nearby"
  let recipes := OriginalCrafting.available result.terrain (bodyOf ex.pos) inv
  let some platforms := recipes[0]? | throw (IO.userError "Missing platform recipe")
  let full := OriginalCrafting.craft inv (some (.ofItem 94 9999)) platforms
  let blocked := OriginalCrafting.craft inv (some (.ofItem 36)) platforms
  check (!(full.crafted || blocked.crafted) && full.inventory == inv && blocked.inventory == inv)
    "Full or different cursor must not consume materials"
  let fitsOnlyOne := OriginalCrafting.craft inv (some (.ofItem 94 9997)) platforms
  check (fitsOnlyOne.mouseItem == some (.ofItem 94 9999) && fitsOnlyOne.inventory[2]! == some (.ofItem 9 8))
    "Only one platform craft should fit the cursor"
  IO.println "Native bench footprint, frames and item counters match. Bench enables recipes. Slot pressure and shortage checks pass."

def main (args : List String) : IO Unit := do
  let [world, source, platformPath, catalogPath] := args | throw (IO.userError "VerifyCrafting WORLD CASES PLATFORM CATALOG")
  let fixture ← IO.ofExcept ((Json.parse (← IO.FS.readFile source) >>= fromJson? (α := Fixture)).mapError IO.userError)
  let terrain ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile world)).map (·.terrain) |>.mapError IO.userError)
  for entry in fixture.craft do compareRecipe terrain entry
  IO.println s!"{fixture.craft.size} native craft events matched inventory and cursor"
  comparePlacement terrain fixture.place
  let platform ← IO.ofExcept ((Json.parse (← IO.FS.readFile platformPath) >>= Json.getArr?).mapError IO.userError)
  let tile (n : Nat) : OriginalWorld.Tile :=
    { id := if n == 0 then none else some (if n == 1 then 19 else 1) }
  for row in platform do
    let mask ← IO.ofExcept ((row.getObjValAs? (Array Nat) "mask").mapError IO.userError)
    let frameX ← IO.ofExcept ((row.getObjValAs? Int "fx").mapError IO.userError)
    check (OriginalPlacement.flatPlatformFrame (tile mask[0]!) (tile mask[1]!) == frameX) "Platform framing differed"
  IO.println s!"{platform.size} native flat platform frames matched"
  let catalog ← IO.ofExcept ((Json.parse (← IO.FS.readFile catalogPath) >>= fromJson? (α := Array (Array Nat))).mapError IO.userError)
  for row in catalog do
    check (OriginalItemStats.maxStack row[0]!.toUInt16 == row[2]! &&
      OriginalItemStats.hasUseStyle row[0]!.toUInt16 == (row[3]! != 0)) "Runtime item stats differed"
  IO.println s!"{catalog.size} native item defaults matched"
