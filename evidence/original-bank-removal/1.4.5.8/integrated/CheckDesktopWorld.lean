import Lean4Terria.OriginalWorld

open Lean4Terria.OriginalWorld

def main (args : List String) : IO Unit := do
  let [beforePath, afterPath] := args | throw (IO.userError "Expected input and output world paths")
  let oldBytes ← IO.FS.readBinFile ⟨beforePath⟩
  let newBytes ← IO.FS.readBinFile ⟨afterPath⟩
  let before ← IO.ofExcept ((decodeArchive oldBytes).mapError IO.userError)
  let after ← IO.ofExcept ((decodeArchive newBytes).mapError IO.userError)
  let oldOffsets := before.terrain.header.sectionOffsets
  let newOffsets := after.terrain.header.sectionOffsets
  unless before.terrain.header == { after.terrain.header with sectionOffsets := oldOffsets } do
    throw (IO.userError "World header changed")
  unless (oldBytes.extract oldOffsets[3]! oldBytes.size).data ==
      (newBytes.extract newOffsets[3]! newBytes.size).data do
    throw (IO.userError "World sections after the chest records changed")
  let initialChests ← IO.ofExcept (before.readChests.mapError IO.userError)
  let savedChests ← IO.ofExcept (after.readChests.mapError IO.userError)
  unless initialChests == savedChests do
    throw (IO.userError "World chests changed")
  let mut edits := #[]
  for ((oldColumn, newColumn), x) in (before.terrain.columns.zip after.terrain.columns).zipIdx do
    if oldColumn == newColumn then continue
    for y in [:before.terrain.header.height] do
      let old := before.terrain.tile? x y
      let new := after.terrain.tile? x y
      if old == new then continue
      edits := edits.push (x, y, old.bind (·.id), new.bind (·.id))
  let expected := ((#[2056, 2057, 2058] : Array Nat).flatMap fun x =>
    (#[293, 294, 295] : Array Nat).map fun y => (x, y, some (491 : UInt16), none)) ++
    #[(2060, 294, some 29, none), (2060, 295, some 18, none),
      (2061, 294, some 29, none), (2061, 295, some 18, none)]
  if edits != expected then
    throw (IO.userError s!"Expected only the furniture footprint to disappear, got {edits}")
  IO.println s!"{edits.size} changed tiles exactly match the Void Vault, Piggy Bank and Work Bench footprints."
  IO.println "All serialized world chest records match."
