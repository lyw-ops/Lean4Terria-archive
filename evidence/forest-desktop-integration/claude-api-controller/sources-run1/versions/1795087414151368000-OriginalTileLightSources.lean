/-!
# Original `TileLightScanner` source stage

Desktop Terraria 1.4.5.8 / Classic save326; native identity
`d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e`.
This module is a readable source-stage transcription.  Tile tables and dynamic
callees are callbacks so real grid/state is supplied by the eventual caller.
-/
namespace Lean4Terria.OriginalTileLightSources
abbrev F := Float32
structure RGB where r : F; g : F; b : F deriving Inhabited, Repr, BEq
namespace RGB
def zero : RGB := ⟨0,0,0⟩
def max (a b : RGB) : RGB := ⟨if a.r < b.r then b.r else a.r, if a.g < b.g then b.g else a.g, if a.b < b.b then b.b else a.b⟩
def scale (a : RGB) (k : F) : RGB := ⟨a.r*k,a.g*k,a.b*k⟩
def addMax (a : RGB) (r g b : F) : RGB := max a ⟨r,g,b⟩
end RGB
structure TileView where
  active : Bool := false; tileType : UInt16 := 0; wall : UInt16 := 0
  frameX : Int32 := 0; frameY : Int32 := 0; liquid : UInt8 := 0
  lava : Bool := false; shimmer : Bool := false; halfBrick : Bool := false
  slope : UInt8 := 0; invisibleBlock : Bool := false; invisibleWall : Bool := false
  wallColor : UInt8 := 0 deriving Inhabited, Repr, BEq
structure SourceContext where
  tileLighted : UInt16 → Bool := fun _ => false
  allowLightInWater : UInt16 → Bool := fun _ => false
  tileNoSunLight : UInt16 → Bool := fun _ => false
  wallLight : UInt16 → Bool := fun _ => false
  neighborLiquid : Int32 → Int32 → UInt8 := fun _ _ => 0
  worldSurface : Int32 := 0; underworldLayer : Int32 := 0
  tileColor : RGB := ⟨1,1,1⟩; liquidAlpha13 : F := 0
  shimmerDarken : F := 0; globalTimeWrappedHourly : F := 0
  discoR : UInt8 := 0; discoG : UInt8 := 0; discoB : UInt8 := 0
  mouseTextColor : UInt8 := 0; drawInvisibleWalls : Bool := false
  tileSource : TileView → Int32 → Int32 → UInt64 → Option RGB := fun _ _ _ _ => none
  wallPaintColor : UInt8 → RGB := fun _ => RGB.zero
  wallBlocked : TileView → Bool := fun _ => false
  localRandomNext : UInt64 → Int32 → Int32 → Int32 × UInt64 := fun seed lo _ => (lo,seed)
  globalRandomFloat : UInt64 → F × UInt64 := fun seed => (0,seed)
structure Scanner where randomSeed : UInt64 := 0 deriving Inhabited, Repr, BEq
private def visibleWall (c : SourceContext) (t : TileView) : Bool := c.wallLight t.wall || t.wall == 73 || t.wall == 227 || (t.invisibleWall && !c.drawInvisibleWalls)
private def disco (c : SourceContext) (k : F) : RGB := ⟨(c.discoR.toFloat32/255)*k,(c.discoG.toFloat32/255)*k,(c.discoB.toFloat32/255)*k⟩
private def wallBase (c : SourceContext) (t : TileView) (random : UInt64) : RGB × UInt64 :=
  let blocked := c.wallBlocked t
  let choose (v : RGB) := (if blocked then RGB.zero else v, random)
  match t.wall.toNat with
  | 33 => choose ⟨0.09,0.052500002,0.24⟩
  | 44 => choose (disco c 0.15)
  | 137 => choose ⟨0.4,0.4,0.4⟩
  | 182 => choose ⟨0.24,0.12,0.09⟩
  | 357 => choose ⟨0.15,0.27,0.3⟩
  | 164 => choose ⟨0.6,0,0⟩
  | 165 => choose ⟨0.6,0.6,0⟩
  | 166 => choose ⟨0.6,0,0.6⟩
  | 167 => choose ⟨0,0.6,0⟩
  | 168 => choose ⟨0,0.6,0.6⟩
  | 169 => choose ⟨0.6,0.3,0⟩
  | 170 => choose ⟨0.6,0.6,0.6⟩
  | 171 => choose ⟨0.6,0.3,0.6⟩
  | 172 => choose ⟨0.3,0.6,0.6⟩
  | 173 => choose ⟨0.3,0.6,0.3⟩
  | 174 => choose ⟨0.3,0.3,0.6⟩
  | 175 => choose ⟨0.6,0.3,0.3⟩
  | 176 => choose ⟨0.6,0.6,0.6⟩
  | 341 => choose ⟨0.25,0.1,0⟩
  | 342 => choose ⟨0,0.25,0⟩
  | 343 => choose ⟨0,0.16,0.34⟩
  | 344 => choose ⟨0.3,0,0.17⟩
  | 345 => choose ⟨0.3,0,0.35⟩
  | 346 => choose (disco c 0.25)
  | _ => (RGB.zero,random)
private def applyLiquid (c : SourceContext) (t : TileView) (light : RGB) : RGB :=
  if t.liquid == 0 then light else if t.lava then
    let q : F := 0.55 + (270 - c.mouseTextColor.toInt32).toFloat32 / 900
    light.addMax q (q*0.6) (q*0.2)
  else if t.shimmer then
    let x : F := 0.7 + (270 - c.mouseTextColor.toInt32).toFloat32 / 900
    let y : F := 0.7 + (270 - c.mouseTextColor.toInt32).toFloat32 / 125
    light.addMax (x*0.6) (y*0.25) (x*0.9)
  else light
private def surface (c : SourceContext) (t : TileView) (x y : Int32) (light : RGB) : RGB :=
  let tr := c.tileColor.r/255; let tg := c.tileColor.g/255; let tb := c.tileColor.b/255
  let avg := (tr+tg+tb)/3
  let light := if t.active && c.allowLightInWater t.tileType && light.r < avg && visibleWall c t then ⟨tr,tg,tb⟩ else light
  let light := if t.active && c.tileNoSunLight t.tileType && (t.slope != 0 || t.halfBrick || t.invisibleBlock) && (c.neighborLiquid x (y-1) != 0 || c.neighborLiquid x (y+1) != 0 || c.neighborLiquid (x-1) y != 0 || c.neighborLiquid (x+1) y != 0) then light else light
  light.scale (1-c.shimmerDarken)
private def hell (c : SourceContext) (t : TileView) (light : RGB) : RGB :=
  let q : F := 0.55 + (Float.sin (c.globalTimeWrappedHourly.toFloat * 2)).toFloat32 * 0.08
  if visibleWall c t && t.liquid < 200 && light.r < q then light.addMax q (q*0.6) (q*0.2) else light
/-- Exact `GetTileLight` sequencing: zero; coordinate-random; surface/hell;
wall; active tile family; liquid. The complete family is supplied by `tileSource`. -/
def scan (s : Scanner) (c : SourceContext) (t : TileView) (x y : Int32) : Scanner × RGB :=
  let light := if y ≤ c.worldSurface then surface c t x y RGB.zero else if y > c.underworldLayer then hell c t RGB.zero else RGB.zero
  let (wall, random) := wallBase c t s.randomSeed
  let light := light.max wall
  let (tile, random) := match c.tileSource t x y random with | some v => (v,random) | none => (RGB.zero,random)
  let light := if t.active then light.max tile else light
  (⟨random⟩, applyLiquid c t light)
end Lean4Terria.OriginalTileLightSources
