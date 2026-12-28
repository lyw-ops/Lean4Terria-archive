import Lean4Terria.OriginalChests

open Lean4Terria

def main (args : List String) : IO Unit := do
  let archive ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile ⟨args[0]!⟩)).mapError IO.userError)
  let mut terrain := archive.terrain
  let mut chests ← IO.ofExcept (archive.readChests.mapError IO.userError)
  for px in #[2055, 2056] do
    let t := (terrain.tile? px 291).getD default
    terrain := (terrain.replaceTile px 291 {t with id := some 0, frame := none, shape := .full}).getD terrain
  let x := 2060
  let y := 294
  for dx in [:2] do
    for dy in [:2] do
      let part := (terrain.tile? (x + dx) (y + dy)).getD default
      terrain := (terrain.replaceTile (x + dx) (y + dy)
        { part with id := some 21, frame := some (Int.ofNat (36 + dx * 18), Int.ofNat (dy * 18)) }).getD terrain
  let items := (Array.replicate 40 none).set! 0 (some (OriginalChests.ofStack (.ofItem 23 7)))
  let items := items.set! 1 (some (OriginalChests.ofStack (.ofItem 3 9)))
  let box : OriginalWorld.Chest := ⟨x, y, "", items⟩
  chests := match chests.findIdx? (fun c => c.x == (x : Int) && c.y == (y : Int)) with
    | none => chests.push box
    | some i => chests.set! i box
  let bytes ← IO.ofExcept ((archive.encode terrain (some chests)).mapError IO.userError)
  IO.FS.writeBinFile ⟨args[1]!⟩ bytes
