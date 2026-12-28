import Lean4Terria.OriginalWorld
import Lean4Terria.OriginalSceneWaterStyle
import Lean4Terria.OriginalWallWork.Tables
import Lean4Terria.OriginalTileRules
open Lean4Terria
open OriginalCollision (single)

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected world")
  let archive ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile ⟨path⟩)).mapError IO.userError)
  let t := archive.terrain
  let h := t.header
  IO.println s!"Dungeon {h.dungeon}, surface {h.surface}, rock {h.rockLayer}, world {h.width} {h.height}, header {h.sectionOffsets[0]!}"
  let world := OriginalSceneWaterStyle.World.ofTerrain t false false
  let mut count := 0
  for y in [h.surface.toUInt64.toNat + 1:min h.height (h.surface.toUInt64.toNat + 320)] do
    for x in [(h.dungeon.1 - 80).toNat:(h.dungeon.1 + 80).toNat] do
      let wall := (t.tile? x (y - 2)).map (·.wall) |>.getD 0
      if !OriginalWallWork.Tables.wallDungeon wall then continue
      let (ground, dry) := match t.tile? x y with
        | some tile => ((tile.id.map (fun id => #[41,43,44].contains id)).getD false, !tile.liquid.isSome)
        | none => (false, false)
      if !ground || !dry then continue
      if !([x-1,x,x+1].all fun px => [y-1,y-2,y-3].all fun py =>
          (t.tile? px py).any (fun tile => tile.id.isNone && tile.liquid.isNone)) then continue
      let center : Float32 × Float32 := (single (16 * x + 8 : Nat), single (16 * y - 21 : Nat))
      let metrics := OriginalSceneWaterStyle.scan world none 0 center none
      if metrics.dungeonTileCount < 250 || !metrics.belowSurface then continue
      IO.println s!"{x},{y} wall {wall} dungeon tiles {metrics.dungeonTileCount}"
      count := count + 1
      if count == 28 then return
