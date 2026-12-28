import Lean4Terria.OriginalWorld

open Lean4Terria OriginalWorld

def main (args : List String) : IO Unit := do
  let [before, after, broken, ghosts] := args | throw (IO.userError "Expected two world paths and expected break and spawn counts")
  let some broken := broken.toNat? | throw (IO.userError "Invalid break count")
  let some ghosts := ghosts.toNat? | throw (IO.userError "Invalid ghost count")
  let input ← IO.ofExcept <| decodeArchive (← IO.FS.readBinFile before)
  let saved ← IO.ofExcept <| decodeArchive (← IO.FS.readBinFile after)
  let originals ← IO.ofExcept input.readSigns
  let readback ← IO.ofExcept saved.readSigns
  let removed := originals.filter (!readback.contains ·)
  let added := readback.filter (!originals.contains ·)
  let removedCells := removed.filter fun sign =>
    [0,1].all fun dx => [0,1].all fun dy =>
      (saved.terrain.tile? (sign.x.toNat+dx) (sign.y.toNat+dy)).any (·.id != some 85)
  unless removedCells.size == broken && added.size == ghosts && added.all (fun sign => sign.text.contains "by Ghost.") do
    let stillTiled := removed.filter (!removedCells.contains ·)
    for sign in stillTiled do
      let cells := [0, 1].flatMap fun dx => [0, 1].map fun dy =>
        (saved.terrain.tile? (sign.x.toNat+dx) (sign.y.toNat+dy)).map (fun t => (t.id, t.frame))
      IO.println s!"Removed inscription at {(sign.x, sign.y)} with current cells {repr cells}"
    throw (IO.userError s!"Expected {broken} removed tombstones, found {removedCells.size}, and {ghosts} ghosts, found {added.size}")
  for sign in added do
    let tile := saved.terrain.tile? sign.x.toNat sign.y.toNat
    unless tile.any (·.id == some 85) do throw (IO.userError "A new inscription has no matching tombstone")
  IO.println s!"Removed: {repr removedCells}"
  IO.println s!"Ghost inscriptions: {repr added}"
