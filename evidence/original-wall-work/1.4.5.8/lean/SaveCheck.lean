import Lean.Data.Json
import Lean4Terria.OriginalWallWork

/-! F5-equivalent read / write of walls through `OriginalWorld`.

1. Read `native/work/wall_saved.wld` (vanilla saved it after placing, swapping and hammering walls,
   `native/wall_save.py`) with `OriginalWorld.decodeArchive`; the box walls must equal vanilla's in-memory
   walls before the save (`native/work/wall_save.json`).
2. Edit with the module: Wood Wall into (2060, 292) and (2058, 292) with `place`, then two Wooden Hammer
   phases on (2061, 292) with `hammer` (52 + 52 → removed). Encode with `Archive.encode terrain`
   → `native/work/lean_walls.wld`, expectations → `native/work/lean_walls_expect.json`;
   `native/wall_save.py --verify-lean` reloads it in vanilla. -/

open Lean Lean4Terria

def boxWalls (terrain : OriginalWorld.Terrain) : List (String × Nat) := Id.run do
  let mut out := []
  for x in [2050:2066] do
    for y in [285:298] do
      let t := (terrain.tile? x y).getD default
      if t.wall != 0 then out := out ++ [(s!"{x},{y}", t.wall.toNat)]
  return out

def main : IO UInt32 := do
  let base := "../native/work/"
  let archive ← IO.ofExcept (OriginalWorld.decodeArchive (← IO.FS.readBinFile (base ++ "wall_saved.wld")))
  let vanilla ← IO.ofExcept (Json.parse (← IO.FS.readFile (base ++ "wall_save.json")))
  let expected := ((vanilla.getObjValD "in_memory_before_save").getObj?.toOption.map fun o =>
    o.toList.map fun (k, v) => (k, (v.getNat?).toOption.getD 0)).getD []
  let read := boxWalls archive.terrain
  let readOk := read.length == expected.length && expected.all (read.contains ·)
  IO.println s!"read: {read.length} walls in box, vanilla before save {expected.length}: {if readOk then "same" else "DIFFERENT"}"
  let body : OriginalPlayerCollision.Body := { position := ⟨32912, 4694⟩, velocity := ⟨0, 0⟩ }
  let mut w : OriginalWallWork.Work := { terrain := archive.terrain, frames := {}, random := UnifiedRandom.seed 3 }
  for cell in [(⟨2060, 292⟩ : OriginalMining.Cell), ⟨2058, 292⟩] do
    let p := OriginalWallWork.place w (fun _ _ => none) body {} (.ofItem 93 50) true (some cell)
    IO.println s!"place {cell.x},{cell.y}: used {p.used}"
    w := p.work
  let mut hits : OriginalWallWork.WallHits := {}
  for _ in [0:2] do
    let h := OriginalWallWork.hammer w (fun _ _ => none) hits body {} 2746 true (some ⟨2061, 292⟩) ((2061 * 16 + 8 : Nat).toUInt64.toFloat32, (292 * 16 + 8 : Nat).toUInt64.toFloat32)
    IO.println s!"hammer 2061,292: hit {repr h.hit} damage now {h.hits.damage ⟨2061, 292⟩}"
    w := h.work
    hits := h.hits
  let bytes ← IO.ofExcept (archive.encode w.terrain)
  IO.FS.writeBinFile (base ++ "lean_walls.wld") bytes
  let walls := boxWalls w.terrain
  let json := Json.mkObj [("walls", Json.mkObj (walls.map fun (k, v) => (k, toJson v)))]
  IO.FS.writeFile (base ++ "lean_walls_expect.json") json.compress
  let edited := walls.contains ("2060,292", 4) && walls.contains ("2058,292", 4) && !(walls.any (·.1 == "2061,292"))
  IO.println s!"save check (Lean side): {if readOk && edited then "OK" else "FAILED"}"
  return if readOk && edited then 0 else 1
