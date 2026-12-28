import Lean4Terria.OriginalWorldExport
import Lean4Terria.OriginalSession

open Lean4Terria OriginalWorld

def main (args : List String) : IO Unit := do
  let [src, dst] := args | throw (IO.userError "Expected source and destination")
  let archive ← IO.ofExcept (decodeArchive (← IO.FS.readBinFile src))
  let chests ← IO.ofExcept archive.readChests
  let mut terrain := archive.terrain
  let x0 := terrain.header.spawnX
  let y0 := terrain.header.spawnY
  let left := x0 - 32
  let right := x0 + 33
  let basins : Array (Nat × LiquidKind) := #[(x0-28, .water), (x0-14, .honey), (x0+5, .lava), (x0+19, .shimmer)]
  for x in [left:right] do
    for y in [y0 - 5:y0 + 9] do
      let basin : Option (Nat × LiquidKind) := basins.find? fun (start, _) => start ≤ x && x < start + 10
      let mut tile : Tile := if y < y0 then {} else { id := some 1 }
      if let some (start, kind) := basin then
        if y0 + 1 ≤ y && y ≤ y0 + 5 then
          tile := { liquid := some ⟨kind, 255⟩, wall := if x < start + 5 then 1 else 0 }
          if y == y0 + 5 && (x == start || x == start + 9) then
            tile := { tile with id := some 1, shape := if x == start then .slope 1 else .slope 2 }
        else if y == y0 then
          tile := if x == start || x == start + 9 then { id := some 1, shape := .halfBlock } else {}
      terrain := (terrain.replaceTile x y tile).getD terrain
  archive.exportCopy terrain dst (some (chests.filter fun c =>
    !(left ≤ c.x.toNat && c.x.toNat < right && y0 - 5 ≤ c.y.toNat && c.y.toNat < y0 + 9)))
  IO.println s!"spawn tile ({x0}, {y0}), basins {basins.map Prod.fst}"
