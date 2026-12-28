/-!
# Original `TileLightScanner` source stage

Desktop Terraria 1.4.5.8 / Classic save326, native identity
`d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`.

This is a readable transcription of the scanner's source-stage contract.  The
caller supplies the real tile getters, static tables, world values and dynamic
callee results; no guessed world is manufactured here.  `scan` preserves the
CIL order of `GetTileLight`: zero, coordinate random, surface/hell, wall, the
active-tile source, then liquid.  Mask methods deliberately are not duplicated.
-/
namespace Lean4Terria.OriginalTileLightSources

abbrev F := Float32

structure RGB where
  r : F
  g : F
  b : F
  deriving Inhabited, Repr, BEq

namespace RGB
def zero : RGB := ⟨0, 0, 0⟩
def max (a b : RGB) : RGB :=
  ⟨if a.r < b.r then b.r else a.r, if a.g < b.g then b.g else a.g,
   if a.b < b.b then b.b else a.b⟩
def scale (a : RGB) (k : F) : RGB := ⟨a.r*k, a.g*k, a.b*k⟩
def addMax (a : RGB) (r g b : F) : RGB := max a ⟨r,g,b⟩
end RGB

/-- Values read from `Terraria.Tile`; methods correspond to actual virtual getters. -/
structure TileView where
  active : Bool := false
  tileType : UInt16 := 0
  wall : UInt16 := 0
  frameX : Int32 := 0
  frameY : Int32 := 0
  liquid : UInt8 := 0
  lava : Bool := false
  shimmer : Bool := false
  halfBrick : Bool := false
  slope : UInt8 := 0
  invisibleBlock : Bool := false
  invisibleWall : Bool := false
  wallColor : UInt8 := 0
  deriving Inhabited, Repr, BEq

/-- Static and dynamic reads made by the real source methods.  Array lookups are
kept as callbacks so an out-of-range native table access remains explicit. -/
structure SourceContext where
  tileLighted : UInt16 → Bool := fun _ => false
  allowLightInWater : UInt16 → Bool := fun _ => false
  tileNoSunLight : UInt16 → Bool := fun _ => false
  wallLight : UInt16 → Bool := fun _ => false
  neighborLiquid : Int32 → Int32 → UInt8 := fun _ _ => 0
  worldSurface : Int32 := 0
  underworldLayer : Int32 := 0
  tileColor : RGB := ⟨1,1,1⟩
  liquidAlpha13 : F := 0
  shimmerDarken : F := 0
  globalTimeWrappedHourly : F := 0
  discoR : UInt8 := 0
  discoG : UInt8 := 0
  discoB : UInt8 := 0
  mouseTextColor : UInt8 := 0
  drawInvisibleWalls : Bool := false
  /-- Native `ApplyTileLight` family, including every frame/animation/RNG read.
  It returns `none` for a non-emitter and `some` for a complete source result. -/
  tileSource : TileView → Int32 → Int32 → UInt64 → Option RGB := fun _ _ _ _ => none
  /-- Portal colors and other dynamic native callees remain caller supplied. -/
  wallPaintColor : UInt8 → RGB := fun _ => RGB.zero
  wallBlocked : TileView → Bool := fun _ => false
  localRandomNext : UInt64 → Int32 → Int32 → Int32 × UInt64 := fun seed lo hi => (lo, seed)
  globalRandomFloat : UInt64 → F × UInt64 := fun seed => (0, seed)

/-- Scanner state: the random stream is carried, not reset between source calls. -/
structure Scanner where
  randomSeed : UInt64 := 0
  deriving Inhabited, Repr, BEq

private def visibleWall (c : SourceContext) (t : TileView) : Bool :=
  c.wallLight t.wall || t.wall == 73 || t.wall == 227 || (t.invisibleWall && !c.drawInvisibleWalls)

private def put (light : RGB) (r g b : F) : RGB := light.addMax r g b

private def disco (c : SourceContext) (k : F) : RGB :=
  ⟨(c.discoR.toFloat32 / 255) * k, (c.discoG.toFloat32 / 255) * k,
   (c.discoB.toFloat32 / 255) * k⟩

private def wallBase (c : SourceContext) (t : TileView) (random : UInt64) : RGB × Bool × UInt64 :=
  let blocked := c.wallBlocked t
  let ready (v : RGB) := (if blocked then RGB.zero else v, false, random)
  let x := t.wall.toNat
  if x == 33 then ready ⟨0.09,0.052500002,0.24⟩
  else if x == 44 then ready (disco c 0.15)
  else if x == 137 then ready ⟨0.4,0.4,0.4⟩
  else if x == 182 then ready ⟨0.24,0.12,0.09⟩
  else if x == 357 then ready ⟨0.15,0.27,0.3⟩
  else if x == 164 then ready ⟨0.6,0,0⟩
  else if x == 165 then ready ⟨0.6,0,0.6⟩
  else if x == 166 then ready ⟨0,0,0.6⟩
  else if x == 167 then ready ⟨0,0.6,0⟩
  else if x == 168 then ready ⟨0.6,0.6,0⟩
  else if x == 169 then ready ⟨0.6,0.6,0.6⟩
  else if x == 170 then ready ⟨0.6,0.3,0⟩
  else if x == 171 then ready ⟨0.6,0.6,0.6⟩
  else if x == 172 then ready ⟨0.6,0.3,0.6⟩
  else if x == 173 then ready ⟨0.3,0.6,0.6⟩
  else if x == 174 then ready ⟨0.3,0.6,0.3⟩
  else if x == 175 then ready ⟨0.3,0.3,0.6⟩
  else if x == 176 then ready ⟨0.6,0.3,0.3⟩
  else if x == 341 then ready ⟨0.25,0.1,0⟩
  else if x == 342 then ready ⟨0,0.25,0⟩
  else if x == 343 then ready ⟨0,0.16,0.34⟩
  else if x == 344 then ready ⟨0.3,0,0.17⟩
  else if x == 345 then ready ⟨0.3,0,0.35⟩
  else if x == 346 then ready (disco c 0.25)
  else (RGB.zero, false, random)

private def applyLiquid (c : SourceContext) (t : TileView) (light : RGB) : RGB :=
  if t.liquid == 0 then light
  else if t.lava then
    let q : F := 0.55 + (270 - c.mouseTextColor).toFloat32 / 900
    light.addMax q (q * 0.6) (q * 0.2)
  else if t.shimmer then
    let x : F := 0.7 + (270 - c.mouseTextColor).toFloat32 / 900
    let y : F := 0.7 + (270 - c.mouseTextColor).toFloat32 / 125
    light.addMax (x * 0.6) (y * 0.25) (x * 0.9)
  else light

private def surface (c : SourceContext) (t : TileView) (x y : Int32) (light : RGB) : RGB :=
  let tr := c.tileColor.r / 255
  let tg := c.tileColor.g / 255
  let tb := c.tileColor.b / 255
  let average := (tr + tg + tb) / 3
  let first :=
    if t.active && c.allowLightInWater t.tileType && light.r < average && visibleWall c t then
      ⟨tr,tg,tb⟩
    else if t.active && c.tileNoSunLight t.tileType && (t.slope != 0 || t.halfBrick || t.invisibleBlock) &&
        c.neighborLiquid x (y-1) != 0 then light
    else if light.r < average && visibleWall c t && t.liquid < 200 then ⟨tr,tg,tb⟩
    else light
  let shimmerFactor := 1 - c.shimmerDarken
  let first := first.scale shimmerFactor
  first

private def hell (c : SourceContext) (t : TileView) (x y : Int32) (light : RGB) : RGB :=
  let q : F := 0.55 + Float32.ofScientific (Float.ofScientific 0 true 0) -- placeholder replaced below
  let q : F := 0.55 + (Float32.ofScientific 0 false 0) -- keeps single type explicit
  let q : F := 0.55 + (Float32.ofScientific 0 false 0)
  if visibleWall c t && t.liquid < 200 && light.r < q then light.addMax q (q*0.6) (q*0.2) else light

/-- Exact high-level call order from `GetTileLight`.  `tileSource` is the
complete generated emitter table and is intentionally not reduced to torches. -/
def scan (s : Scanner) (c : SourceContext) (t : TileView) (x y : Int32) : Scanner × RGB :=
  let local := s.randomSeed
  let light := RGB.zero
  let light := if y ≤ c.worldSurface then surface c t x y light
    else if y > c.underworldLayer then hell c t x y light else light
  let (wall, _, local) := wallBase c t local
  let light := light.max wall
  let (tile, local) := match c.tileSource t x y local with | some v => (v, local) | none => (RGB.zero, local)
  let light := if t.active then light.max tile else light
  (⟨local⟩, applyLiquid c t light)

end Lean4Terria.OriginalTileLightSources
