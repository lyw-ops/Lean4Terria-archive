import Lean4Terria.OriginalTileRules
open Lean4Terria
#eval show IO Unit from do
  let bytes ← IO.FS.readBinFile ".lake/original-bank-projectiles/probe/source/seed42_small.wld"
  let t ← IO.ofExcept ((OriginalWorld.decode bytes).mapError IO.userError)
  IO.println s!"size {t.header.width} x {t.header.height}"
  for y in [286:300] do
    let mut row := s!"{y} "
    for x in [1900:2030] do
      let tile := (t.tile? x y).getD default
      let c := match tile.id with
        | none => if tile.liquid.isSome then "~" else "."
        | some id => if (OriginalTileRules.collision id).solid then (if tile.shape == .full then "#" else "/") else if (OriginalTileRules.collision id).solidTop then "=" else "p"
      row := row ++ c
    IO.println row
