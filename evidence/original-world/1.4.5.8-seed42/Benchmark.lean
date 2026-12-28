import Lean4Terria.Water

open Lean4Terria

private def sample (width height : Nat) : World × Water := Id.run do
  let mut tiles := ByteArray.emptyWithCapacity (width * height)
  let mut water := ByteArray.emptyWithCapacity (width * height)
  for y in [:height] do
    for x in [:width] do
      let solid := x % 64 == 0 || x % 64 == 63 || y % 40 == 39
      let fill := !solid && x % 64 < 12 && y % 40 ≥ 35
      tiles := tiles.push ((if solid then Tile.stone else Tile.air).code)
      water := water.push (if fill then 255 else 0)
  return (⟨width, height, tiles⟩, ⟨water⟩)

private def measureWater (world : World) (initial : Water) (label : String) : IO Unit := do
  let mut water := initial
  let mut samples := #[]
  for i in [:25] do
    let start ← IO.monoNanosNow
    water := water.advance world (i % 2 != 0)
    let stop ← IO.monoNanosNow
    if i > 0 then samples := samples.push (stop - start)
  let sorted := samples.qsort (· < ·)
  let checksum := water.levels.data.foldl (fun (total : Nat) level => total + level.toNat) 0
  let ms := fun (ns : Nat) => ns.toFloat / 1000000
  IO.println s!"{world.width}x{world.height} {label}: min={ms sorted[0]!} ms median={ms sorted[12]!} ms p95={ms sorted[22]!} ms water={checksum}"

def main : IO Unit := do
  for (width, height) in [(512, 176), (4200, 1200)] do
    let (world, water) := sample width height
    measureWater world (Water.empty world) "dry"
    measureWater world water "pools"
