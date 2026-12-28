import Lean4Terria.OriginalTileRules
open Lean4Terria
#eval show IO Unit from do
  let bytes ← IO.FS.readBinFile ".lake/original-player-wet/1.4.5.8/probe/source/seed42_small.wld"
  let t ← IO.ofExcept ((OriginalWorld.decode bytes).mapError IO.userError)
  IO.println s!"size {t.header.width} x {t.header.height}"
  for y in [288:306] do
    let mut row := s!"{y} "
    for x in [2045:2080] do
      let tile := (t.tile? x y).getD default
      let c := match tile.id with
        | none => if tile.liquid.isSome then "~" else "."
        | some id => if (OriginalTileRules.collision id).solid then (if tile.shape == .full then "#" else "/") else if (OriginalTileRules.collision id).solidTop then "=" else "p"
      row := row ++ c
    IO.println row
