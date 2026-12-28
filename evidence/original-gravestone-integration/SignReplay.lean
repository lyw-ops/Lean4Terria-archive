import Lean4Terria.OriginalWorldExport

open Lean4Terria.OriginalWorld

private def replace (terrain : Terrain) (x y : Nat) (change : Tile → Tile) : IO Terrain := do
  let some tile := terrain.tile? x y | throw (IO.userError "Missing tile")
  let some terrain := terrain.replaceTile x y (change tile) | throw (IO.userError "Cannot edit tile")
  return terrain

def main (args : List String) : IO Unit := do
  let [world, output] := args | throw (IO.userError "Expected a source and export directory")
  let archive ← IO.ofExcept (decodeArchive (← IO.FS.readBinFile world))
  let dir : System.FilePath := output
  let signs ← IO.ofExcept archive.readSigns
  unless signs.isEmpty do throw (IO.userError "Expected a world with no saved signs")
  let mut terrain := archive.terrain
  for (x, style) in [(2057, 2), (2061, 8)] do
    for dx in [:2] do
      for dy in [:2] do
        terrain ← replace terrain (x + dx) (294 + dy) fun t =>
          { t with
            id := some 85, shape := .full, actuated := false
            frame := some (Int.ofNat (style * 36 + dx * 18), Int.ofNat (dy * 18)) }
      terrain ← replace terrain (x + dx) 296 fun t =>
        { t with id := some 1, frame := none, shape := .full, actuated := false }
  let long := String.join (List.replicate 44 "墓🙂")
  let signs : Array Sign := #[⟨s!"Death Probe was slain by Green Slime.\n11/17/2026\n{long}", 2057, 294⟩,
    ⟨"", 2061, 294⟩]
  let modified := signs.push ⟨"duplicate", 2057, 294⟩ |>.push ⟨"out of furniture", 2062, 296⟩
  let path := dir / "signs.wld"
  archive.exportCopy terrain path (some (← IO.ofExcept archive.readChests)) (some modified)
  let updated ← IO.ofExcept (decodeArchive (← IO.FS.readBinFile path))
  unless (← IO.ofExcept updated.readSigns) == modified do
    throw (IO.userError "Lean round-trip changed sign text, slot order, or location")
  unless (← IO.ofExcept updated.readNpcs) == (← IO.ofExcept archive.readNpcs) do
    throw (IO.userError "Lean round-trip changed NPCs")
  archive.exportCopy archive.terrain (dir / "unchanged.wld")
  IO.println s!"Lean round-trip accepted {modified.size} sign records, with UTF-8, an empty inscription, and intact saved NPCs."
