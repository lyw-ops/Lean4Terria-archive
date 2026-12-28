import Lean4Terria.OriginalWorldExport
import Lean4Terria.OriginalPlayerFile

open Lean4Terria

def main (args : List String) : IO Unit := do
  let [worldFile, playerFile, worldCopy, playerCopy] := args | throw (IO.userError "supply two inputs and two fresh destinations")
  let archive ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile ⟨worldFile⟩)).mapError IO.userError)
  let source := archive.terrain
  let cx := source.header.spawnX
  let floor := source.header.spawnY
  let mut terrain := source
  for x in [cx-10:cx+11] do
    for y in [floor-14:floor+4] do
      let solid := y ≥ floor || ([cx-6, cx-3, cx+3, cx+6].contains x && y ≥ floor-5)
      let cell : OriginalWorld.Tile := if solid then { id := some 1 } else {}
      terrain := (terrain.replaceTile x y cell).getD terrain
  let towns := (← IO.ofExcept (archive.readNpcs.mapError IO.userError)).town
  let residents := towns.zipIdx.map fun (resident, slot) =>
    let x := if resident.typeId == 22 then cx-5 else cx+4
    let pos := (16 * x + 6, 16 * floor - 40)
    (slot, { resident with position := (pos.1.toFloat32, pos.2.toFloat32), homeTile := (x, floor) })
  archive.exportCopy terrain ⟨worldCopy⟩ (progress := { clock := some (10800, false, 0), residents })
  let player ← OriginalPlayerFile.read ⟨playerFile⟩
  let inventory := OriginalItems.starterInventory.set! 3 (some (OriginalItems.Stack.ofItem 9 28))
  player.exportCopy inventory ⟨playerCopy⟩ (mouseItem := none) (health := some { statLife := 100 })
  IO.println s!"Pocket loaded around spawn tile ({cx},{floor})."
