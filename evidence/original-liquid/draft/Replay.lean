import Lean.Data.Json
import OriginalLiquid

/-!
`liquid-replay VANILLA.json OUT.json [PLACE_DRAWS]`

Rebuilds a probe scenario from the vanilla capture (`pre`: box terrain, liquids and the
skip / checking flags just before seeding), seeds the queue with the ported
`AddWater` / `SquareTileFrame` in the recorded order, then runs the ported `UpdateLiquid` once per
tick with the same per-frame `cycles` / `curMaxLiquid` the probe set. Writes the Lean trace in the
probe's frame format for `compare.py`.
-/

open Lean OriginalLiquid

def jInt (j : Json) : Except String Int := j.getInt?
def jNat (j : Json) : Except String Nat := j.getNat?
def field (j : Json) (k : String) : Except String Json := j.getObjVal? k
def arr (j : Json) : Except String (Array Json) := j.getArr?

structure Scenario where
  box : Int × Int × Int × Int
  maxTilesY : Int
  cycles : Int
  curMaxLiquid : Int
  quickSettle : Bool
  bucket : Bool
  ticks : Nat
  seedOrder : Array (Int × Int)
  /-- real terrain: each seeding cell is first replaced by a fresh empty `Tile` (the dug block) -/
  dig : Bool
  worldSeed : Int
  cells0 : Array (Array Int)

def readScenario (j : Json) : Except String Scenario := do
  let b ← arr (← field j "box")
  let box := (← jInt b[0]!, ← jInt b[1]!, ← jInt b[2]!, ← jInt b[3]!)
  let p ← field j "params"
  let seeding ← (← field p "seeding").getStr?
  let order ← (← arr (← field j "seed_order")).mapM fun e => do
    let e ← arr e
    return (← jInt e[0]!, ← jInt e[1]!)
  let cells ← (← arr (← field j "pre")).mapM fun c => do (← arr c).mapM jInt
  return { box, maxTilesY := ← jInt (← field j "maxTilesY"), cycles := ← jInt (← field p "cycles"),
           curMaxLiquid := ← jInt (← field p "curMaxLiquid"), quickSettle := ← (← field p "quickSettle").getBool?,
           bucket := seeding == "bucket", ticks := ← jNat (← field p "ticks"), seedOrder := order, dig := ← (← field j "dig").getBool?,
           worldSeed := ← jInt (← field j "world_seed"), cells0 := cells }

def initialState (sc : Scenario) : State := Id.run do
  let (bx0, by0, bx1, by1) := sc.box
  let w := (bx1 - bx0 + 1).toNat
  let h := (by1 - by0 + 1).toNat
  let mut tiles : Array Tile := Array.replicate (w * h) {}
  for c in sc.cells0 do
    -- [x, y, type, flags(1 active, 2 half, 4 inActive), slope, liquid, liquidType, skip|checking<<1]
    let i := (c[1]! - by0).toNat * w + (c[0]! - bx0).toNat
    let fl := c[3]!.toNat
    tiles := tiles.set! i { type := c[2]!.toNat, active := fl % 2 == 1, halfBrick := fl / 2 % 2 == 1,
                            inActive := fl / 4 % 2 == 1, slope := c[4]!.toNat, liquid := c[5]!.toNat,
                            liquidType := c[6]!.toNat, skip := c[7]! % 2 == 1, checking := c[7]! / 2 % 2 == 1 }
  return { cfg := { maxTilesY := sc.maxTilesY }, x0 := bx0, y0 := by0, width := w, height := h, tiles,
           rng := UnifiedRandom.seed sc.worldSeed }

def terrain (t : Tile) : Nat × Bool × Bool × Bool × Nat := (t.type, t.active, t.halfBrick, t.inActive, t.slope)

/-- Same cell filter as the probe: tick 0 lists every non-empty cell; later ticks list cells with
liquid, queue flags, or terrain changed since tick 0. -/
def frameJson (s : State) (tick : Nat) (init : Array Tile) : Json := Id.run do
  let mut cells : Array Json := #[]
  for row in [:s.height] do
    for col in [:s.width] do
      let t := s.tiles[row * s.width + col]!
      let keep := if tick == 0 then t.liquid > 0 || t.active || t.skip || t.checking
        else t.liquid > 0 || t.skip || t.checking || terrain t != terrain init[row * s.width + col]!
      if keep then
        let fl := (if t.active then 1 else 0) + (if t.halfBrick then 2 else 0) + (if t.inActive then 4 else 0)
        let sk := (if t.skip then 1 else 0) + (if t.checking then 2 else 0)
        cells := cells.push (toJson #[s.x0 + col, s.y0 + row, (t.type : Int), fl, t.slope, t.liquid, t.liquidType, sk])
  let queue := (s.liquid.extract 0 s.numLiquid).map fun e => toJson #[e.x, e.y, e.kill, e.delay]
  let buffer := (s.buffer.extract 0 s.numBuffer).map fun (x, y) => toJson #[x, y]
  return Json.mkObj [
    ("tick", toJson tick), ("queue", Json.arr queue), ("buffer", Json.arr buffer), ("cells", Json.arr cells),
    ("statics", Json.mkObj [("numLiquid", toJson s.numLiquid), ("wetCounter", toJson s.wetCounter),
      ("cycles", toJson s.cycles), ("curMaxLiquid", toJson s.curMaxLiquid), ("stuckCount", toJson s.stuckCount),
      ("stuckAmount", toJson s.stuckAmount), ("panicCounter", toJson s.panicCounter),
      ("quickFall", toJson s.quickFall), ("quickSettle", toJson s.quickSettle), ("stuck", toJson s.stuck),
      ("panicMode", toJson s.panicMode), ("numLiquidBuffer", toJson s.numBuffer)]),
    ("draws", toJson s.draws), ("unsupported", toJson s.unsupported)]

def run (sc : Scenario) (o : OriginalLiquid.Options) : Array Json := Id.run do
  let mut s := initialState sc
  -- probe: Liquid.ReInit() (cycles 10, curMaxLiquid = maxLiquid), numLiquidBuffer = 0, then seeding
  let seed : M Unit := do
    for (x, y) in sc.seedOrder do
      if sc.dig then modTile x y fun _ => {}
      if sc.bucket then squareTileFrameLiquid x y else addWater x y
  s := (seed.run s).2
  let init := s.tiles      -- terrain reference for the cell filter: tick 0, after digging
  s := { s with quickSettle := sc.quickSettle }
  let mut out := #[frameJson s 0 init]
  for t in [1:sc.ticks + 1] do
    -- Main.DoUpdate rewrites the liquid statics every frame (gfxQuality fixed by the probe)
    s := { s with cycles := if sc.quickSettle then 1 else sc.cycles, curMaxLiquid := sc.curMaxLiquid, draws := 0 }
    s := ((updateLiquid o).run s).2
    out := out.push (frameJson s t init)
    s := { s with unsupported := #[] }
  return out

def main (args : List String) : IO UInt32 := do
  match args with
  | inp :: outp :: rest =>
    let placeDraws := (rest.head? >>= String.toNat?).getD 0
    let text ← IO.FS.readFile inp
    match Json.parse text >>= readScenario with
    | .error e => IO.eprintln s!"bad scenario {inp}: {e}"; return 1
    | .ok sc =>
      let frames := run sc { placeDraws }
      IO.FS.writeFile outp (Json.compress (Json.mkObj [("frames", Json.arr frames)]))
      return 0
  | _ => IO.eprintln "usage: liquid-replay VANILLA.json OUT.json [PLACE_DRAWS]"; return 2
