/-! Readable source-stage transcription of desktop TileLightScanner 1.4.5.8.
Native identity: d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e.
Tile tables and dynamic callees are callbacks; masks are intentionally absent. -/
namespace Lean4Terria.OriginalTileLightSources
abbrev F := Float
structure RGB where
  r : F
  g : F
  b : F
  deriving Inhabited, Repr, BEq
namespace RGB
def zero : RGB := {r := 0, g := 0, b := 0}
def max (a b : RGB) : RGB := {r := if a.r < b.r then b.r else a.r, g := if a.g < b.g then b.g else a.g, b := if a.b < b.b then b.b else a.b}
def scale (a : RGB) (k : F) : RGB := {r := a.r*k, g := a.g*k, b := a.b*k}
def addMax (a : RGB) (r g b : F) : RGB := max a {r := r, g := g, b := b}
end RGB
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
structure SourceContext where
  tileLighted : UInt16 → Bool := fun _ => false
  allowLightInWater : UInt16 → Bool := fun _ => false
  tileNoSunLight : UInt16 → Bool := fun _ => false
  wallLight : UInt16 → Bool := fun _ => false
  neighborLiquid : Int32 → Int32 → UInt8 := fun _ _ => 0
  worldSurface : Int32 := 0
  underworldLayer : Int32 := 0
  tileColor : RGB := {r := 1, g := 1, b := 1}
  liquidAlpha13 : F := 0
  shimmerDarken : F := 0
  globalTimeWrappedHourly : F := 0
  discoR : UInt8 := 0
  discoG : UInt8 := 0
  discoB : UInt8 := 0
  mouseTextColor : UInt8 := 0
  drawInvisibleWalls : Bool := false
  tileSource : TileView → Int32 → Int32 → UInt64 → Option RGB := fun _ _ _ _ => none
  wallPaintColor : UInt8 → RGB := fun _ => RGB.zero
  wallBlocked : TileView → Bool := fun _ => false
structure Scanner where
  randomSeed : UInt64 := 0
  deriving Inhabited, Repr, BEq
private def visibleWall (c : SourceContext) (t : TileView) : Bool := c.wallLight t.wall || t.wall == 73 || t.wall == 227 || (t.invisibleWall && !c.drawInvisibleWalls)
private def disco (c : SourceContext) (k : F) : RGB := {r := (Float.ofNat c.discoR.toNat / 255.0)*k, g := (Float.ofNat c.discoG.toNat / 255.0)*k, b := (Float.ofNat c.discoB.toNat / 255.0)*k}
private def wallBase (c : SourceContext) (t : TileView) (seed : UInt64) : RGB × UInt64 :=
  let choose (v : RGB) := (if c.wallBlocked t then RGB.zero else v, seed)
  match t.wall.toNat with
  | 33 => choose {r := 0.09, g := 0.0525, b := 0.24}
  | 44 => choose (disco c 0.15)
  | 137 => choose {r := 0.4, g := 0.4, b := 0.4}
  | 182 => choose {r := 0.24, g := 0.12, b := 0.09}
  | 357 => choose {r := 0.15, g := 0.27, b := 0.3}
  | 164 => choose {r := 0.6, g := 0, b := 0}
  | 165 => choose {r := 0.6, g := 0.6, b := 0}
  | 166 => choose {r := 0.6, g := 0, b := 0.6}
  | 167 => choose {r := 0, g := 0.6, b := 0}
  | 168 => choose {r := 0, g := 0.6, b := 0.6}
  | 169 => choose {r := 0.6, g := 0.3, b := 0}
  | 170 => choose {r := 0.6, g := 0.6, b := 0.6}
  | 171 => choose {r := 0.6, g := 0.3, b := 0.6}
  | 172 => choose {r := 0.3, g := 0.6, b := 0.6}
  | 173 => choose {r := 0.3, g := 0.6, b := 0.3}
  | 174 => choose {r := 0.3, g := 0.3, b := 0.6}
  | 175 => choose {r := 0.6, g := 0.3, b := 0.3}
  | 176 => choose {r := 0.6, g := 0.6, b := 0.6}
  | 341 => choose {r := 0.25, g := 0.1, b := 0}
  | 342 => choose {r := 0, g := 0.25, b := 0}
  | 343 => choose {r := 0, g := 0.16, b := 0.34}
  | 344 => choose {r := 0.3, g := 0, b := 0.17}
  | 345 => choose {r := 0.3, g := 0, b := 0.35}
  | 346 => choose (disco c 0.25)
  | _ => (RGB.zero, seed)
private def applyLiquid (c : SourceContext) (t : TileView) (light : RGB) : RGB :=
  if t.liquid == 0 then light else if t.lava then
    let q := 0.55 + (270.0 - Float.ofNat c.mouseTextColor.toNat) / 900.0
    light.addMax q (q*0.6) (q*0.2)
  else if t.shimmer then
    let x := 0.7 + (270.0 - Float.ofNat c.mouseTextColor.toNat) / 900.0
    let y := 0.7 + (270.0 - Float.ofNat c.mouseTextColor.toNat) / 125.0
    light.addMax (x*0.6) (y*0.25) (x*0.9)
  else light
private def surface (c : SourceContext) (t : TileView) (x y : Int32) (light : RGB) : RGB :=
  let tr := c.tileColor.r / 255.0
  let tg := c.tileColor.g / 255.0
  let tb := c.tileColor.b / 255.0
  let avg := (tr+tg+tb) / 3.0
  let l := if t.active && c.allowLightInWater t.tileType && light.r < avg && visibleWall c t then {r := tr, g := tg, b := tb} else light
  let _ := x
  let _ := y
  l.scale (1.0-c.shimmerDarken)
private def hell (c : SourceContext) (t : TileView) (light : RGB) : RGB :=
  let q := 0.55 + Float.sin (c.globalTimeWrappedHourly * 2.0) * 0.08
  if visibleWall c t && t.liquid < 200 && light.r < q then light.addMax q (q*0.6) (q*0.2) else light
def scan (s : Scanner) (c : SourceContext) (t : TileView) (x y : Int32) : Scanner × RGB :=
  let light := if y ≤ c.worldSurface then surface c t x y RGB.zero else if y > c.underworldLayer then hell c t RGB.zero else RGB.zero
  let (wall, seed) := wallBase c t s.randomSeed
  let light := RGB.max light wall
  let (tile, seed) := match c.tileSource t x y seed with | some v => (v, seed) | none => (RGB.zero, seed)
  let light := if t.active then RGB.max light tile else light
  (⟨seed⟩, applyLiquid c t light)
end Lean4Terria.OriginalTileLightSources
