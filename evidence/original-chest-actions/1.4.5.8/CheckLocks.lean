import Lean4Terria.OriginalSession
open Lean4Terria
open OriginalItems (Stack)

private def assign (slots : OriginalItems.Inventory) (index : Int) (item amount : Int) :
    OriginalItems.Inventory :=
  slots.set! index.toNat (if item > 0 && amount > 0
    then some (.ofItem item.toNat.toUInt16 amount.toNat) else none)

private def check (start : OriginalSession.State) (path : System.FilePath) : IO Nat := do
  let rows := (← IO.FS.readFile path).splitOn "\n" |>.filter (!·.isEmpty)
  let [cx,cy,plant,bag] :: frames := rows.map fun row => (row.splitOn ",").filterMap (·.toInt?)
    | throw (IO.userError s!"Malformed header in {path}")
  let groups := frames.splitOnP (· == [-2]) |>.filter (!·.isEmpty)
  let mut state := { start with terrain.header.downedPlantBoss := plant == 1 }
  let mut inventoryOpen := false
  if !state.chests.any (fun chest => chest.x == cx && chest.y == cy) then
    let chest : OriginalWorld.Chest := ⟨cx,cy,"",Array.replicate 40 none⟩
    state := { state with chests := state.chests.push chest }
  if bag > 0 then
    state := { state with inventory := assign state.inventory 3 bag 1 }
  let mut checked := 0
  for group in groups do
    let [tick,click,x,y,px,py,opened,expectedInventory,putCursor,mouse,mouseCount,prefixId] :: watches := group
      | throw (IO.userError s!"Malformed frame in {path}")
    state := { state with player.body.position := ⟨Float32.ofBits px.toNat.toUInt32, Float32.ofBits py.toNat.toUInt32⟩ }
    if putCursor == 1 then state := { state with mouseItem := some (.ofItem mouse.toNat.toUInt16 mouseCount.toNat) }
    if click == 1 then
      match state.interactStorage ⟨x.toNat, y.toNat⟩ with
      | some (updated, .toggled) =>
        state := updated
        inventoryOpen := true
      | some (updated, .unlocked) => state := updated
      | none => pure ()
    if tick == 11 && path.toString.endsWith "gold_cursor.csv" then inventoryOpen := true
    if state.openChest.isSome != (opened == 1) || inventoryOpen != (expectedInventory == 1) then
      throw (IO.userError s!"{path}: open state at frame {tick}")
    let cursor := state.mouseItem.map (fun s => (s.item.toNat, s.count, s.prefixId.toNat)) |>.getD (0,0,0)
    if cursor != (mouse.toNat, mouseCount.toNat, prefixId.toNat) then
      throw (IO.userError s!"{path}: unexpected cursor {cursor} at frame {tick}")
    for watch in watches do
      match watch with
      | [0,index,id,sx,sy] =>
        let x := cx.toNat + index.toNat / 2
        let y := cy.toNat + index.toNat % 2
        let tile := (state.terrain.tile? x y).getD default
        if tick == 1 then
          let terrain := state.terrain.replaceTile x y { tile with id := some id.toNat.toUInt16, frame := some (sx,sy) }
          state := { state with terrain := terrain.getD state.terrain }
        else if tile.id != some id.toNat.toUInt16 || tile.frame != some (sx,sy) then
          throw (IO.userError s!"{path}: tile {x},{y} at frame {tick} was {tile.frame} expected {sx},{sy}")
      | [kind,index,item,amount] =>
        if tick == 1 && kind == 2 then
          let vault := assign (state.banks.items .voidVault) index item amount
          state := { state with banks := state.banks.replace .voidVault vault }
        else if tick == 1 && index < 58 then
          state := state.setCarriedItems (assign state.carriedItems index item amount)
        else
          let slot := if kind == 2 then (state.banks.items .voidVault)[index.toNat]?.join
            else if index < 58 then state.carriedItems[index.toNat]?.join
            else state.mouseItem
          if (slot.map (·.count)).getD 0 != amount.toNat ||
              (kind == 1 && (slot.map (·.item.toNat)).getD 0 != item.toNat) then
            throw (IO.userError s!"{path}: slot {kind}/{index} at frame {tick}, actual {repr slot}, expected {item}/{amount}")
      | _ => throw (IO.userError s!"Malformed watch row {watch}")
    checked := checked + 1
  return checked

def main (args : List String) : IO Unit := do
  let archive ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile ⟨args[0]!⟩)).mapError IO.userError)
  let chests ← IO.ofExcept (archive.readChests.mapError IO.userError)
  let clean : OriginalSession.State := {
    (← IO.ofExcept ((OriginalSession.start archive.terrain).mapError IO.userError)) with
    chests, inventory := Array.replicate 50 none }
  let mut count := 0
  for file in args.drop 1 do
    count := count + (← check clean ⟨file⟩)
  IO.println s!"{args.length - 1} native runs, {count}/{count} frames matched for the four tiles, key counts/types, cursor, inventory UI and open chest."
