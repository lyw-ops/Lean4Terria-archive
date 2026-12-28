import Lean4Terria.OriginalSession
import Lean

open Lean Lean4Terria
open OriginalChestMining (findChest placeFor dresserDrop)
open OriginalCollision (single)
open OriginalSession (State)
open OriginalWorld (Terrain Tile)

private def readJson (path : String) : IO Json := do
  IO.ofExcept (Json.parse (← IO.FS.readFile path))

private def assertEqual [BEq α] [Repr α] (a b : α) (label : String) : IO Unit :=
  unless a == b do throw (IO.userError s!"{label} — got {repr a}, wanted {repr b}")

private def setTile (terrain : Terrain) (x y : Nat) (tile : Tile) : Terrain :=
  (terrain.replaceTile x y tile).getD terrain

private def stepHeld (s : State) (selected x y : Nat) (ticks : Nat) : State :=
  (List.range ticks).foldl (fun s _ => s.step {} selected true (some ⟨x,y⟩)) s

private def withAnchor (state : State) (item : UInt16) (support : String) : State := Id.run do
  let dirt : Tile := { id := some 0 }
  let tile : Tile := match support with
    | "empty" => default
    | "half" => { dirt with shape := .halfBlock }
    | "slope1" => { dirt with shape := .slope 1 }
    | "slope3" => { dirt with shape := .slope 3 }
    | "actuated" => { dirt with actuated := true }
    | "platform" => { id := some 19, frame := some (0,0) }
    | "workbench" => { id := some 18, frame := some (0,0) }
    | _ => dirt
  let terrain := setTile state.terrain 2060 296 tile
  let stand : Nat := if support == "overlap" then 2060 else 2057
  let body := { state.player.body with position := ⟨single (stand * 16), single (296 * 16 - 42 : Nat)⟩ }
  return { state with
    terrain
    player := { state.player with body }
    inventory := state.inventory.set! 0 (some (.ofItem item)) }

def main (args : List String) : IO Unit := do
  let [styleFile, anchorsFile, worldFile] := args | throw (IO.userError "Expected styles, anchors, world")
  let styles ← readJson styleFile
  let expected ← IO.ofExcept (styles.getObjValAs? (Array (Array Nat)) "items")
  let mut found := 0
  for item in [:6196] do
    let row := expected.find? (·[0]! == item)
    let want := row.map fun row => (row[1]!.toUInt16,row[2]!)
    let got := placeFor item.toUInt16
    assertEqual got want s!"Place style for item {item}"
    if got.isSome then found := found + 1
  let drops ← IO.ofExcept (styles.getObjValAs? (Array Nat) "dresserDrops")
  for (expect,style) in drops.zipIdx do
    assertEqual (dresserDrop style) (some expect.toUInt16) s!"Dresser drop for style {style}"
  IO.println s!"{found} default container placement IDs and {drops.size} dresser drop rows checked."
  let terrain ← IO.ofExcept (OriginalWorld.decode (← IO.FS.readBinFile worldFile))
  let start ← IO.ofExcept (OriginalSession.start terrain)
  let archive ← IO.ofExcept (OriginalWorld.decodeArchive (← IO.FS.readBinFile worldFile))
  let chests ← IO.ofExcept archive.readChests
  let anchorCases ← IO.ofExcept (← readJson anchorsFile).getArr?
  for case in anchorCases do
    let (item, typ, style, support, holds) ← IO.ofExcept <|
      Prod.mk <$> case.getObjValAs? Nat "item" <*> (Prod.mk <$> case.getObjValAs? Nat "tile" <*>
        (Prod.mk <$> case.getObjValAs? Nat "style" <*> (Prod.mk <$> case.getObjValAs? String "support" <*> case.getObjValAs? Bool "placed")))
    let state := withAnchor start item.toUInt16 support
    let placed := stepHeld state 0 2060 295 1
    let x : Nat := if typ == 88 then 2059 else 2060
    assertEqual (findChest placed.chests x 294).isSome holds s!"Place {typ} on {support}"
    if holds then
      let frameX : Int := style * (if typ == 88 then 54 else 36)
      assertEqual ((placed.terrain.tile? x 294).bind (·.frame))
        (some (frameX, 0)) s!"Style frame on {support}"
      assertEqual (placed.inventory[0]?.join.map (·.count)) (some 0) "Item consumption"
  let state : State := { start with chests, inventory := start.inventory.set! 2 (some (.ofItem 3509)) }
  let some gold := findChest state.chests 2052 294 | throw (IO.userError "Expected locked chest")
  let freed := stepHeld state 2 2052 294 42
  assertEqual (findChest freed.chests 2052 294) none "Locked empty chest survived"
  assertEqual (freed.chests[gold]?.any (·.isVacant)) true "Slot was not vacant after break"
  let ready := { freed with itemUse := {}, inventory := freed.inventory.set! 0 (some (.ofItem 6121)) }
  let placed := stepHeld ready 0 2053 295 1
  assertEqual (findChest placed.chests 2052 294) (some gold) "A later placement did not reuse slot"
  let some (opened, _) := placed.interactStorage ⟨2053,294⟩
    | throw (IO.userError "Reused dresser did not open")
  let opened := { opened with itemUse := {} }
  let item : OriginalItems.Stack := .ofItem 9 3
  let filled := opened.replaceOpenStorage ((Array.replicate 40 none).set! 0 (some item))
  let protectedBox := stepHeld filled 2 2053 294 42
  assertEqual protectedBox.openStorageItems (some ((Array.replicate 40 none).set! 0 (some item))) "Nonempty dresser broke"
  let protectedFloor := stepHeld { protectedBox with itemUse := {} } 2 2053 296 42
  assertEqual (protectedFloor.terrain.tile? 2053 296 |>.bind (·.id)) (some 0) "Supporting floor broke"
  let emptyBox := protectedBox.replaceOpenStorage (Array.replicate 40 none)
  let broken := stepHeld { emptyBox with itemUse := {} } 2 2053 294 42
  assertEqual broken.openChest none "Destroyed container left its inventory open"
  assertEqual (findChest broken.chests 2052 294) none "Destroyed dresser kept its slot"
  IO.println s!"{anchorCases.size} support and overlap cases plus vacant-slot reuse, open-container removal, and protection passed in State.step."
