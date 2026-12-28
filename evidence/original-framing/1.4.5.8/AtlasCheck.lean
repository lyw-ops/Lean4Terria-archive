import Lean4Terria.OriginalFraming

open Lean4Terria
open OriginalWorld (Terrain)

private def uint16At (bytes : ByteArray) (p : Nat) : Nat :=
  bytes[p]!.toNat + 256 * bytes[p+1]!.toNat

private def checkAtlas (path : String) : IO Unit := do
  let bytes ← IO.FS.readBinFile path
  let mut offset := 0
  let mut count := 0
  for center in (#[0,1,2,38,40,53,59,161] : Array UInt16) do
    let palette := if center ≤ 2 then #[none, some 0, some 1, some 2] else #[none, some center]
    let radix := palette.size
    for caseIndex in [: radix ^ 8] do
      let neighbors := (List.range 8).toArray.map fun i =>
        palette[caseIndex / radix ^ (7 - i) % radix]!
      for variant in [:3] do
        let expected := (uint16At bytes offset, uint16At bytes (offset+2))
        let actual := OriginalGroundAtlas.frame center neighbors variant
        unless actual == some expected do
          throw (IO.userError s!"Atlas frame {center}/{caseIndex}/{variant}: {repr actual} vs {expected}")
        offset := offset + 4
        count := count + 1
  unless offset == bytes.size do throw (IO.userError "Atlas length mismatch")
  IO.println s!"{count}/{count} vanilla frame coordinates"

private def checkPatch (terrain : Terrain) (patch : OriginalFraming.FramePatch) : IO Unit := do
  let mut frameCount := 0
  for x in [patch.left:patch.left+patch.width] do
    for y in [patch.top:patch.top+patch.height] do
      let some tile := terrain.tile? x y | throw (IO.userError "Tile missing")
      let row := patch.cells[(x-patch.left)*patch.height + y-patch.top]!
      let id := (tile.id.map fun n => (n.toNat : Int)).getD (-1)
      let shape := if tile.shape == .halfBlock then 5 else (OriginalCollision.slopeId tile.shape).toNat
      unless row[0]! == id && row[1]! == (shape : Int) && row[2]! == (tile.wall.toNat : Int) do
        throw (IO.userError s!"World frame patch differs from saved geometry at {x}, {y}")
      if (patch.foreground x y tile).isSome then frameCount := frameCount + 1
  IO.println s!"{patch.cells.size} patched cells match saved type, shape and wall, {frameCount} foreground frames"

def main (args : List String) : IO Unit := do
  let [atlas, world, frames] := args | throw (IO.userError "Usage: AtlasCheck ATLAS.bin WORLD.wld PATCH.json")
  checkAtlas atlas
  let bytes ← IO.FS.readBinFile world
  let terrain ← IO.ofExcept ((OriginalWorld.decode bytes).mapError IO.userError)
  let patch ← OriginalFraming.FramePatch.read frames terrain
  checkPatch terrain patch
