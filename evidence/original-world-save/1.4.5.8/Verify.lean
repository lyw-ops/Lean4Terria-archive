import Lean4Terria.OriginalSession
import Lean4Terria.OriginalWorldExport

open Lean4Terria
open OriginalWorld (Archive Terrain Tile TileRun TileShape Liquid LiquidKind)
open OriginalMining (Cell)

private def check (success : Bool) (message : String) : IO Unit :=
  unless success do throw (IO.userError message)

private def edit (terrain : Terrain) (cell : Cell) (f : Tile → Tile) : IO Terrain := do
  let some tile := terrain.tile? cell.x cell.y | throw (IO.userError "Missing fixture cell")
  let some terrain := terrain.replaceTile cell.x cell.y (f tile) | throw (IO.userError "Failed fixture edit")
  return terrain

private def normalize (runs : Array TileRun) : Array TileRun :=
  runs.foldl (init := #[]) fun result run =>
    if result.back?.any (·.tile == run.tile) then result.set! (result.size - 1) run
    else result.push run

private def compareTerrain (first second : Terrain) : IO Unit := do
  check (first.header.name == second.header.name && first.header.id == second.header.id &&
    first.header.width == second.header.width && first.header.height == second.header.height)
    "Export changed the world identity"
  for x in [:first.header.width] do
    let old := first.columns[x]!
    let new := second.columns[x]!
    check (old == new || normalize old == normalize new) s!"Column {x} differs"

private def emit (archive : Archive) (terrain : Terrain) (file : System.FilePath) : IO Unit := do
  archive.exportCopy terrain file
  let bytes ← IO.FS.readBinFile file
  let decoded ← IO.ofExcept ((OriginalWorld.decode bytes).mapError IO.userError)
  compareTerrain terrain decoded

private def exerciseGame (terrain : Terrain) : IO Terrain := do
  let mut state ← IO.ofExcept ((OriginalSession.start terrain).mapError IO.userError)
  let mined : Cell := ⟨2104, 307⟩
  let placed : Cell := ⟨2100, 308⟩
  for _ in [:16] do state := state.step {} 1 true (some mined)
  for _ in [:55] do state := state.step {} 1 false none
  let block := state.inventory[3]?.join
  check (block.any (fun entry => entry.item == 2 && entry.count == 1)) "Mined dirt was not picked up"
  state := state.step {} 3 true (some placed)
  check ((state.inventory[3]?.join).any (·.count == 0)) "Placing the mined block did not consume it"
  check ((state.terrain.tile? mined.x mined.y).any (·.id.isNone)) "Mined grass remains"
  check ((state.terrain.tile? placed.x placed.y).any (·.id == some 0)) "Placed dirt is missing"
  return state.terrain

private def withFlags (terrain : Terrain) : IO Terrain := do
  let mut terrain := terrain
  let samples : Array LiquidKind := #[.water, .lava, .honey, .shimmer]
  for i in [:samples.size] do
    let kind := samples[i]!
    terrain ← edit terrain ⟨2050 + i, 110⟩ fun _ =>
      { id := some 2
        wall := 300
        tilePaint := 11
        wallPaint := 17
        liquid := some ⟨kind, (131 + i).toUInt8⟩
        shape := .slope (i + 1).toUInt8
        wires := 15
        actuator := true
        actuated := i % 2 == 0
        invisibleBlock := i < 2
        invisibleWall := true
        fullbrightBlock := true
        fullbrightWall := i > 1 }
  for y in [20:280] do
    terrain ← edit terrain ⟨2048, y⟩ fun _ => { wall := 301, wallPaint := 19 }
  for y in [20:24] do
    terrain ← edit terrain ⟨2049, y⟩ fun _ => { id := some 423, frame := some (-18, 54) }
  terrain ← edit terrain ⟨2054, 110⟩ fun _ =>
    { id := some 304, frame := some (-18, 36), shape := .halfBlock }
  return terrain

def main (args : List String) : IO Unit := do
  let [source, output] := args | throw (IO.userError "Usage: Verify.lean SOURCE OUTPUT_DIR")
  let source := System.FilePath.mk source
  let output := System.FilePath.mk output
  let bytes ← IO.FS.readBinFile source
  let archive ← IO.ofExcept ((OriginalWorld.decodeArchive bytes).mapError IO.userError)
  let terrain := archive.terrain
  emit archive terrain (output / "unchanged.wld")
  let edited ← exerciseGame terrain
  emit archive edited (output / "played.wld")
  let flagged ← withFlags terrain
  emit archive flagged (output / "extended.wld")
  let previous ← IO.FS.readBinFile (output / "played.wld")
  let collided ← try
      archive.exportCopy archive.terrain (output / "played.wld")
      pure false
    catch
      | .alreadyExists .. => pure true
      | error => throw error
  check collided "Expected an exclusive destination"
  check ((← IO.FS.readBinFile (output / "played.wld")) == previous) "Previous export was overwritten"
  check ((← IO.FS.readBinFile source) == bytes) "Source file was changed"
  IO.println "Three .wld round-trips passed. Full terrain, identity, edits, and exclusive export checked."
