import Lean4Terria.OriginalCrafting
import Lean4Terria.OriginalPlayerFile
import Lean4Terria.OriginalSession
import Lean4Terria.OriginalWorldExport

open Lean4Terria
open OriginalItems (Stack Inventory)
open OriginalMining (Cell)
open OriginalSession (State)

def ensure (ok : Bool) (message : String) : IO Unit :=
  unless ok do throw (IO.userError message)

def itemSlot (state : State) (item : UInt16) : IO Nat := do
  let some index := state.inventory.findIdx? (fun slot => slot.any (fun stack => stack.item == item && stack.count > 0))
    | throw (IO.userError s!"Missing item {item}")
  return index

def count (state : State) (item : UInt16) : Nat :=
  state.inventory.foldl (fun n slot =>
    n + ((slot.filter (·.item == item)).map (·.count)).getD 0) 0

def craft (state : State) (id : Nat) : IO State := do
  let choices := OriginalCrafting.available state.terrain state.player.body state.inventory
  let some choice := choices.find? (·.index == id) | throw (IO.userError s!"Missing recipe {id}")
  let result := OriginalCrafting.craft state.inventory state.mouseItem choice
  ensure result.crafted s!"Could not craft {id}"
  return { state with inventory := result.inventory, mouseItem := result.mouseItem }

def main (args : List String) : IO Unit := do
  let [wld, plr, output] := args | throw (IO.userError "EndToEnd WORLD PLAYER OUTPUT")
  let output : System.FilePath := ⟨output⟩
  let world ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile ⟨wld⟩)).mapError IO.userError)
  let player ← OriginalPlayerFile.read ⟨plr⟩
  let fresh ← IO.ofExcept ((OriginalSession.start world.terrain).mapError IO.userError)
  let mut state := { fresh with inventory := player.inventory }
  let axe ← itemSlot state 3506
  let tree : Cell := ⟨2052, 295⟩
  for _ in [:321] do state := state.step {} axe true (some tree)
  for _ in [:35] do state := state.step { left := true } axe false none
  for _ in [:80] do state := state.step {} axe false none
  ensure ((state.terrain.tile? tree.x tree.y).any (·.id.isNone)) "The forest tree did not fall."
  let lumber := count state 9
  ensure (lumber ≥ 11) s!"Collected only {lumber} wood."
  IO.println s!"Chopped the native tree and collected {lumber} wood."
  state ← craft state 1014
  ensure (state.mouseItem == some (.ofItem 36) && count state 9 == lumber - 10)
    "Workbench result and cost did not match."
  player.exportCopy state.inventory (output / "midway.plr") state.mouseItem
  let halfway ← OriginalPlayerFile.read (output / "midway.plr")
  ensure (halfway.mouseItem == state.mouseItem && halfway.inventory == state.inventory)
    "Midway mouse-item save was not preserved."
  state := state.returnMouseItem
  let slot ← itemSlot state 36
  state := state.step {} slot true (some tree)
  ensure ((state.terrain.tile? tree.x tree.y).any (fun tile => tile.id == some 18 && tile.frame == some (0,0)))
    "Workbench left cell missing."
  ensure ((state.terrain.tile? (tree.x+1) tree.y).any (fun tile => tile.id == some 18 && tile.frame == some (18,0)))
    "Workbench right cell missing."
  ensure (count state 36 == 0) "Workbench was not consumed."
  for _ in [:18] do state := state.step {} slot false none
  let adjacent := OriginalCrafting.available state.terrain state.player.body state.inventory
  ensure (adjacent.any (·.index == 973)) "Bench did not enable Wood Wall recipe."
  state ← craft state 299
  state := state.returnMouseItem
  let slot ← itemSlot state 94
  let target : Cell := ⟨2054, 295⟩
  state := state.step {} slot true (some target)
  ensure ((state.terrain.tile? target.x target.y).any (fun tile => tile.id == some 19))
    "Crafted platform was not placed."
  ensure (count state 94 == 1 && count state 9 == lumber - 11) "Platform output or consumption differed."
  world.exportCopy state.terrain (output / "crafted.wld")
  player.exportCopy state.inventory (output / "crafted.plr") state.mouseItem
  IO.println s!"Placed both halves of the bench and one of two crafted platforms. Final bag has {count state 9} wood."
  IO.println "Saved both .wld and .plr, including a separate native save with the workbench still on the cursor."
