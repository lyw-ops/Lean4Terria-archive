import Lean4Terria.OriginalDesktopWaterfall

open Lean4Terria OriginalWorld OriginalDesktopWaterfall

private def check (valid : Bool) (message : String) : IO Unit :=
  unless valid do throw (IO.userError message)

def main : IO Unit := do
  let header : Header := {
    name := "Waterfalls", seed := "42", generatorVersion := 0
    id := 1, width := 800, height := 600, gameMode := 0, spawnX := 400, spawnY := 300
    surface := 320, rockLayer := 419, sectionOffsets := #[] }
  let terrain : Terrain := { header, columns := Array.replicate header.width #[⟨header.height, {}⟩] }
  let some terrain := terrain.replaceTile 400 297 { id := some 1, shape := .halfBlock } |
    throw (IO.userError "Missing lip")
  let some terrain := terrain.replaceTile 399 297 { liquid := some ⟨.water, 255⟩ } |
    throw (IO.userError "Missing reservoir")
  let key := 401 * header.height + 297
  let runtime : OriginalLiquid.Runtime := {
    liquid := {
      terrain, rng := UnifiedRandom.seed 42
      overlay := ({} : Std.HashMap Nat OriginalLiquid.Cell).insert key { liquid := 0, kind := 1 } } }
  let view : OriginalDesktopLiquid.Viewport := ⟨5848, 4427, 1120, 704⟩
  let prepare (renderer : Renderer) (liquids : Option OriginalLiquid.Runtime) (forced : Bool) :=
    renderer.prepare view terrain liquids (fun _ _ => 0xffffffff) #[] forced true
  let (wet, _) := prepare {} none true
  let (stale, _) := prepare {} (some runtime) true
  let sources (r : Renderer) := r.manager.sources.map (·.type)
  check (sources wet == #[0]) "Fresh dry neighbour should preserve the water waterfall"
  check (sources stale == #[1]) "Runtime's zero-volume lava type should select a lavafall"
  let mut later := wet
  for frame in [:29] do
    later := (prepare later (some runtime) false).1
    check (sources later == #[0] && later.manager.findWaterfallCount == frame + 1)
      s!"Unexpected rescan at interval {frame + 1}"
  later := (prepare later (some runtime) false).1
  check (sources later == #[1] && later.manager.findWaterfallCount == 0)
    "Expected the changed waterfall source on draw 30"
  IO.println "Live dry-cell type selects lava; forced refresh and all 30 scan intervals match"
