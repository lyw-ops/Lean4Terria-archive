import Lean4Terria.OriginalFraming
import Lean4Terria.OriginalSession

open Lean4Terria
open OriginalWorld (Terrain)
open OriginalMining (Cell HitCache)

def dig (terrain : Terrain) (cache : HitCache) (cell : Cell) (hits : Nat) :
    Terrain × HitCache := Id.run do
  let mut world := terrain
  let mut pick := cache
  for _ in [:hits] do
    let grid := OriginalCollision.Grid.ofTerrain world OriginalTileRules.collision
    let hit := OriginalMining.hitGround grid { surface := terrain.header.surface } pick cell 35
    world := hit.apply world cell
    pick := hit.cache
  return (world, pick)

def main (args : List String) : IO Unit := do
  let [path, frames] := args | throw (IO.userError "Usage: WORLD PATCH.json")
  let bytes ← IO.FS.readBinFile path
  let original ← IO.ofExcept ((OriginalWorld.decode bytes).mapError IO.userError)
  let (first, cache) := dig original {} ⟨2108,304⟩ 3
  let (terrain, _) := dig first cache ⟨2106,305⟩ 2
  let patch ← OriginalFraming.FramePatch.read frames terrain
  let mut matchCount := 0
  let mut count := 0
  for center in (#[⟨2108, 304⟩, ⟨2106, 305⟩] : Array Cell) do
    for x in [center.x-1:center.x+2] do
      for y in [center.y-1:center.y+2] do
        let tile := (terrain.tile? x y).getD default
        let actual := OriginalFraming.terrainFrame terrain x y tile
        let expected := patch.foreground x y tile
        if actual.isSome && expected.isSome then
          count := count + 1
          if actual == expected then matchCount := matchCount + 1
          else IO.println s!"{x},{y} type {repr tile.id}: {repr actual} vs {repr expected}"
  IO.println s!"{matchCount}/{count} live reframed nearby supported ground tiles"
