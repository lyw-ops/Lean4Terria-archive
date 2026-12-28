import Lean4Terria.OriginalLiquidRender
import Lean4Terria.OriginalTileRules

/-! Differential replay of `Lean4Terria.OriginalLiquidRender` against vanilla 1.4.5.8 `LiquidRenderer` caches (../traces).
Each cache element is rendered to one canonical line (Float32 as 8 hex digits of its bits) on both sides. -/

open Lean4Terria Lean4Terria.OriginalLiquidRender OriginalCollision

def hex8 (u : UInt32) : String :=
  let s := String.ofList (Nat.toDigits 16 u.toNat)
  "".pushn '0' (8 - s.length) ++ s
def fb (f : Float32) : String := hex8 f.toBits
def bb (b : Bool) : String := if b then "1" else "0"

def cellLine (c : Cell) : String :=
  " ".intercalate [fb c.liquidLevel, fb c.visibleLiquidLevel, fb c.opacity, bb c.isSolid, bb c.isHalfBrick, bb c.hasLiquid,
    bb c.hasVisibleLiquid, bb c.hasWall, bb c.hasLeftEdge, bb c.hasRightEdge, bb c.hasTopEdge, bb c.hasBottomEdge,
    fb c.leftWall, fb c.rightWall, fb c.topWall, fb c.bottomWall, fb c.visibleLeftWall, fb c.visibleRightWall,
    fb c.visibleTopWall, fb c.visibleBottomWall, toString c.type, toString c.visibleType, toString c.frameX, toString c.frameY]
def drawLine (d : DrawCell) : String :=
  " ".intercalate [bb d.isVisible, fb d.opacity, toString d.type, bb d.isSurfaceLiquid, bb d.hasWall,
    toString d.srcX, toString d.srcY, toString d.srcW, toString d.srcH, fb d.offsetX, fb d.offsetY]

structure Scene where
  name : String
  box : Int × Int × Nat × Nat
  tiles : Array (Nat × Nat × Nat × Bool × Bool × Nat)    -- x, y, type, active, halfBrick, slope
  walls : Array (Nat × Nat × Nat)
  liquids : Array (Nat × Nat × Nat × Nat)
  second : Array (Nat × Nat × Nat × Nat) := #[]           -- liquid writes before a second PrepareDraw on the same caches
  cache : Array String
  draw : Array String
  shimmer : Array String

def kindOf : Nat → OriginalWorld.LiquidKind
  | 1 => .lava | 2 => .honey | 3 => .shimmer | _ => .water

def compareLines (name what : String) (got exp : Array String) : IO Nat := do
  let mut bad := 0
  for i in [0:exp.size] do
    let g := got[i]?.getD "<missing>"
    if g != exp[i]! then
      bad := bad + 1
      if bad ≤ 3 then IO.println s!"  {name} {what}[{i}]\n    lean    {g}\n    vanilla {exp[i]!}"
  return bad

def runScene (terrain : OriginalWorld.Terrain) (worldSurface : Float) (sc : Scene) : IO (Nat × Nat) := do
  let mut t := terrain
  for (x, y, id, active, half, slope) in sc.tiles do
    let shape : OriginalWorld.TileShape := if half then .halfBlock else if slope > 0 then .slope slope.toUInt8 else .full
    let tile : OriginalWorld.Tile := if active then { id := some id.toUInt16, frame := some (0, 0), shape := shape } else {}
    t := (t.replaceTile x y tile).getD t
  for (x, y, wall) in sc.walls do
    let old := (t.tile? x y).getD default
    t := (t.replaceTile x y { old with wall := wall.toUInt16 }).getD t
  let setLiquids (t : OriginalWorld.Terrain) (ls : Array (Nat × Nat × Nat × Nat)) : OriginalWorld.Terrain := Id.run do
    let mut t := t
    for (x, y, amount, kind) in ls do
      let old := (t.tile? x y).getD default
      let liquid := if amount == 0 then none else some { kind := kindOf kind, amount := amount.toUInt8 }
      t := (t.replaceTile x y { old with liquid }).getD t
    return t
  t := setLiquids t sc.liquids
  let (x, y, w, h) := sc.box
  let p := prepare (Grid.ofTerrain t OriginalTileRules.collision) worldSurface x y w h
  let p := if sc.second.isEmpty then p else
    prepare (Grid.ofTerrain (setLiquids t sc.second) OriginalTileRules.collision) worldSurface x y w h (previous := p)
  let cacheLines := (p.cache.extract 1 (sc.cache.size + 1)).map cellLine
  let drawLines := (p.draw.extract 0 sc.draw.size).map drawLine
  let shLines := (p.shimmer.extract 0 sc.shimmer.size).map fun (sx, sy, d) => s!"{sx} {sy} " ++ drawLine d
  let b1 ← compareLines sc.name "cache" cacheLines sc.cache
  let b2 ← compareLines sc.name "draw" drawLines sc.draw
  let b3 ← compareLines sc.name "shimmer" shLines sc.shimmer
  return (sc.cache.size + sc.draw.size + sc.shimmer.size, b1 + b2 + b3)

structure ClockFrame where
  wind : UInt32
  fs : UInt32
  wfs : UInt32
  af : Nat
  waf : Nat
  deriving Inhabited

def runClock (frames : Array ClockFrame) : IO (Nat × Nat) := do
  let mut c : Clock := {}
  let mut bad := 0
  for i in [0:frames.size] do
    let f : ClockFrame := frames[i]!
    c := c.update (Float32.ofBits f.wind)
    if c.frameState.toBits != f.fs || c.waterfallFrameState.toBits != f.wfs || c.animationFrame != f.af || c.waterfallAnimationFrame != f.waf then
      bad := bad + 1
      if bad ≤ 3 then IO.println s!"  clock t{i+1}: lean {fb c.frameState} {fb c.waterfallFrameState} {c.animationFrame} {c.waterfallAnimationFrame} vanilla {hex8 f.fs} {hex8 f.wfs} {f.af} {f.waf}"
  return (frames.size, bad)

/-SCENES-/

#eval show IO Unit from do
  let bytes ← IO.FS.readBinFile ".lake/original-liquid-render/1.4.5.8/probe/source/seed42_small.wld"
  let terrain ← IO.ofExcept ((OriginalWorld.decode bytes).mapError IO.userError)
  let mut total := 0
  let mut failed := 0
  for sc in scenes do
    let (n, bad) ← runScene terrain terrain.header.surface sc
    IO.println s!"{sc.name}: {n - bad}/{n} cache elements match"
    total := total + n
    failed := failed + bad
  let (n, bad) ← runClock clockFrames
  IO.println s!"clock: {n - bad}/{n} frames match"
  IO.println s!"TOTAL {total - failed}/{total} cache elements, clock {n - bad}/{n}"
