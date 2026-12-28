import Lean4Terria.OriginalWorld

open Lean4Terria.OriginalWorld

def main (args : List String) : IO Unit := do
  let [source, destination] := args | throw (IO.userError "Usage: probe WORLD.wld TILES.csv")
  let bytes ← IO.FS.readBinFile source
  let start ← IO.monoNanosNow
  let terrain ← IO.ofExcept (decode bytes |>.mapError IO.userError)
  let stop ← IO.monoNanosNow
  let h := terrain.header
  IO.println s!"format={formatVersion} dimensions={h.width}x{h.height} seed={h.seed} mode={h.gameMode} spawn=({h.spawnX},{h.spawnY})"
  IO.println s!"surface={h.surface} rock={h.rockLayer} sections={h.sectionOffsets} decodeMS={(stop - start).toFloat / 1000000}"
  let mut counts := Array.replicate (65536 : Nat) (0 : Nat)
  let mut runs := 0
  let mut active := 0
  let mut walls := 0
  let mut inactive := 0
  let mut liquids := Array.replicate 4 (0 : Nat)
  let mut shapes := Array.replicate 8 (0 : Nat)
  for column in terrain.columns do
    let mut startY := 0
    for run in column do
      let size := run.endY - startY
      startY := run.endY
      runs := runs + 1
      if let some id := run.tile.id then
        counts := counts.modify id.toNat (· + size)
        active := active + size
      if run.tile.wall != 0 then walls := walls + size
      if run.tile.actuated then inactive := inactive + size
      if let some liquid := run.tile.liquid then
        let code := match liquid.kind with
          | .water => 0
          | .lava => 1
          | .honey => 2
          | .shimmer => 3
        liquids := liquids.modify code (· + size)
      let shape := match run.tile.shape with
        | .full => 0
        | .halfBlock => 1
        | .slope code => code.toNat + 1
      shapes := shapes.modify shape (· + size)
  IO.println s!"runs={runs} active={active} walls={walls} inactive={inactive} distinct={counts.filter (· != 0) |>.size}"
  IO.println s!"liquids={liquids} shapes={shapes}"
  let out ← IO.FS.Handle.mk destination .write
  out.putStrLn "x,y,tile,shape,wall,liquid,amount,frameX,frameY"
  for x in [h.spawnX - 24:h.spawnX + 25] do
    for y in [h.spawnY - 16:h.spawnY + 17] do
      let some tile := terrain.tile? x y | throw (IO.userError s!"Missing tile {x}, {y}")
      let id := tile.id.map (·.toNat) |>.map toString |>.getD ""
      let shape := match tile.shape with
        | .full => 0
        | .halfBlock => 1
        | .slope id => id.toNat + 1
      let liquid := match tile.liquid.map (·.kind) with
        | none => ""
        | some .water => "water"
        | some .lava => "lava"
        | some .honey => "honey"
        | some .shimmer => "shimmer"
      let amount := tile.liquid.map (·.amount) |>.getD 0
      let fx := tile.frame.map (·.1) |>.map toString |>.getD ""
      let fy := tile.frame.map (·.2) |>.map toString |>.getD ""
      out.putStrLn s!"{x},{y},{id},{shape},{tile.wall},{liquid},{amount},{fx},{fy}"
  unless (terrain.tile? h.width h.spawnY).isNone && (terrain.tile? h.spawnX h.height).isNone do
    throw (IO.userError "An out-of-bounds lookup returned a tile")
  match decode (bytes.extract 0 (bytes.size - 400)) with
  | .error _ => pure ()
  | .ok _ => throw (IO.userError "A truncated world was accepted")
