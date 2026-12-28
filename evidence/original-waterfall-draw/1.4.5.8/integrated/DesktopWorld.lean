import Lean4Terria.OriginalDesktopWaterfall
import Lean4Terria.OriginalWorldExport

open Lean4Terria OriginalWorld OriginalDesktopWaterfall

private def put (terrain : Terrain) (x y : Nat) (tile : Tile) : Terrain :=
  (terrain.replaceTile x y tile).getD terrain

def fixture (terrain : Terrain) : Terrain := Id.run do
  let h := terrain.header
  let x₀ := h.spawnX - 34
  let y₀ := h.spawnY
  let mut terrain := terrain
  for dx in [:68] do
    for y in [y₀ - 17:y₀ + 5] do
      terrain := put terrain (x₀ + dx) y
        (if y ≥ y₀ then { id := some 1 } else {})
  for (kind, dx) in (#[(.water, 7), (.lava, 18), (.honey, 28), (.shimmer, 41)] :
      Array (LiquidKind × Nat)) do
    let x := x₀ + dx
    let y := y₀ - 10
    terrain := put terrain (x - 1) (y - 1) { id := some 1 }
    terrain := put terrain (x - 1) y { id := some 1 }
    for xx in [x - 1:x + 2] do
      terrain := put terrain xx (y + 1) { id := some 1 }
    terrain := put terrain x y { liquid := some ⟨kind, 255⟩ }
    terrain := put terrain (x + 1) y { id := some 1, shape := .halfBlock }
  for (offset, cloud) in (#[(50, 196), (57, 460), (63, 717)] : Array (Nat × UInt16)) do
    terrain := put terrain (x₀ + offset) (y₀ - 13) { id := some cloud }
  for dx in [:2] do
    for dy in [:4] do
      terrain := put terrain (x₀ + 2 + dx) (y₀ - 4 + dy)
        { id := some 207, frame := some (144 + dx * 18, 72 + dy * 18) }
  for x in [x₀ + 14:x₀ + 24] do
    for y in [y₀ - 11:y₀] do
      let t := (terrain.tile? x y).getD default
      terrain := put terrain x y { t with wall := 1 }
  return terrain

private def report (terrain : Terrain) (label : String) : IO Unit := do
  let h := terrain.header
  let view : OriginalDesktopLiquid.Viewport :=
    ⟨(h.spawnX : Int) * 16 - 552, (h.spawnY : Int) * 16 - 373, 1120, 704⟩
  let alpha : Array Float32 := (Array.replicate 15 0).set! 2 1
  let (renderer, output) := ({} : Renderer).prepare view terrain none
    (fun _ _ => 0xffffffff) alpha true true
  let cells := renderer.manager.sources.filter fun src =>
    src.x ≥ (h.spawnX : Int) - 34 && src.x < (h.spawnX : Int) + 34 &&
    src.y ≥ (h.spawnY : Int) - 17 && src.y < (h.spawnY : Int)
  let mut seen := #[]
  for src in cells do
    seen := seen.push src.type
    IO.println s!"source {src.x} {src.y} {src.type}"
  let types : Array Nat := #[0, 1, 14, 25, 11, 22, 26]
  unless seen == types do
    throw (IO.userError s!"Expected {types} but saw {seen}")
  let textures := (OriginalWaterfallDraw.batches output.cmds).map (·.texture)
  IO.println s!"{label} textures {textures}, {output.lights.size} light entries"
  unless textures.contains 3 && textures.contains 25 && textures.contains 27 do
    throw (IO.userError "Missing fountain-style water, shimmer or lava rain")

def main (args : List String) : IO Unit := do
  match args with
  | [src, dst] =>
    let archive ← IO.ofExcept (decodeArchive (← IO.FS.readBinFile src))
    let terrain := fixture archive.terrain
    let chests ← IO.ofExcept archive.readChests
    archive.exportCopy terrain dst (some chests)
    report terrain "Generated"
  | [src] =>
    let terrain ← IO.ofExcept (decode (← IO.FS.readBinFile src))
    report terrain "Reloaded"
  | _ => throw (IO.userError "Expected source and optional destination")
