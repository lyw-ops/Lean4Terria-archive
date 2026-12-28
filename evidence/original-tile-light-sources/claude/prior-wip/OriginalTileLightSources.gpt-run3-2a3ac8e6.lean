import Lean4Terria.OriginalLightMap
/-!
# Original TileLightScanner source stage (WIP, complete-source boundary explicit)

Desktop Terraria 1.4.5.8 Classic/save326.  Original executable identity:
`d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`.

The implementation below transcribes the scanner orchestration, surface/hell/wall/liquid
methods and the static tile-light families directly from the complete CIL dump.  It uses the
released `OriginalLightMap` Float32/Vector3/FastRandom definitions rather than Float/double
or an IL interpreter.  World arrays, tile getters, paint, HSL/shimmer/portal and animation
callees are required providers.  A provider that cannot yet reproduce a native dynamic callee
returns an explicit `pending` result; it is never silently treated as zero.
-/
namespace Lean4Terria.OriginalTileLightSources
open Lean4Terria.OriginalLightMap
abbrev F := Float32
abbrev RGB := Vector3
abbrev RNG := FastRandom

inductive Pending where
  | tileTable (tileType : UInt16)
  | tileDynamic (tileType : UInt16) (operation : String)
  | wallDynamic (wall : UInt16) (operation : String)
  | tableLookup (table : String) (index : Int32)
  | unsupported (operation : String)
  deriving Inhabited, Repr, BEq
inductive Result (α : Type) where
  | done (value : α)
  | pending (reason : Pending)
  deriving Inhabited, Repr

instance : Pure (Result) where pure x := .done x
instance : Bind Result where bind x f := match x with | .done v => f v | .pending p => .pending p
instance : Monad Result where
  map f x := match x with | .done v => .done (f v) | .pending p => .pending p
  pure x := .done x
  bind x f := match x with | .done v => f v | .pending p => .pending p

def done (x : α) : Result α := .done x

/-- Real `Tile` fields and virtual getters read by the six native methods. -/
structure TileView where
  active : Bool
  tileType : UInt16
  wall : UInt16
  frameX : Int32
  frameY : Int32
  liquid : UInt8
  lava : Bool
  shimmer : Bool
  halfBrick : Bool
  slope : UInt8
  invisibleBlock : Bool
  invisibleWall : Bool
  wallColor : UInt8
  tileColor : UInt8
  deriving Inhabited, Repr, BEq

/-- Required world/static/dynamic inputs.  There are deliberately no fabricated defaults. -/
structure SourceContext where
  tileAt : Int32 → Int32 → Result TileView
  tileLighted : UInt16 → Result Bool
  allowLightInWater : UInt16 → Result Bool
  tileNoSunLight : UInt16 → Result Bool
  wallLight : UInt16 → Result Bool
  worldSurface : F
  underworldLayer : Int32
  tileColor : RGB
  liquidAlpha13 : F
  shimmerDarken : F
  globalTimeWrappedHourly : F
  discoR : Int32
  discoG : Int32
  discoB : Int32
  mouseTextColor : UInt8
  demonTorch : F
  dayTime : Bool
  raining : Bool
  time : Float
  sundialCooldown : Int32
  moondialCooldown : Int32
  cageFrames : Int32
  jellyfishCageMode : Int32 → Int32 → Result UInt8
  paintColor : UInt8 → Result RGB
  wallBlocked : TileView → Result Bool
  shimmerBaseColor : Int32 → Int32 → Result RGB
  portalColor : Int32 → Int32 → Result RGB
  hslToRgb : F → F → F → UInt8 → Result RGB
  solidTile3 : Int32 → Int32 → Result Bool

structure Scanner where
  random : RNG
  deriving Inhabited, Repr, BEq

private def max3 (a b : RGB) : RGB := Vector3.max a b
private def put (a : RGB) (v : RGB) : RGB := max3 a v
private def rgb (r g b : F) : RGB := ⟨r,g,b⟩
private def disco (c : SourceContext) (k : F) : RGB :=
  rgb ((c.discoR.toFloat32 / 255) * k) ((c.discoG.toFloat32 / 255) * k) ((c.discoB.toFloat32 / 255) * k)
private def visibleWall (c : SourceContext) (t : TileView) : Result Bool := do
  let a ← c.wallLight t.wall
  return a || t.wall == 73 || t.wall == 227 || (t.invisibleWall && (← c.wallBlocked t))
private def neighborLiquid (c : SourceContext) (x y : Int32) : Result UInt8 := do
  return (← c.tileAt x y).liquid
private def anyNeighborLiquid (c : SourceContext) (x y : Int32) : Result Bool := do
  let a ← neighborLiquid c x (y-1); let b ← neighborLiquid c x (y+1)
  let d ← neighborLiquid c (x-1) y; let e ← neighborLiquid c (x+1) y
  return a != 0 || b != 0 || d != 0 || e != 0

/-- Surface source in the exact order of IL_0000..IL_041c. -/
private def applySurface (c : SourceContext) (t : TileView) (x y : Int32) (light : RGB) : Result RGB := do
  let tr := c.tileColor.x / 255; let tg := c.tileColor.y / 255; let tb := c.tileColor.z / 255
  let average := (tr + tg + tb) / 3
  let active := t.active
  let allow ← c.allowLightInWater t.tileType
  let wallVisible ← visibleWall c t
  let mut r := light
  if active && allow && r.x < average && wallVisible then r := put r (rgb tr tg tb)
  let noSun ← c.tileNoSunLight t.tileType
  if active && noSun && t.slope == 0 && !t.halfBrick && !t.invisibleBlock then
    pure ()
  else if active && noSun && (t.slope != 0 || t.halfBrick || t.invisibleBlock) then
    if (← anyNeighborLiquid c x y) then return .done light
  if r.x < average && wallVisible && t.liquid < 200 then r := put r (rgb tr tg tb)
  let a := r.scale (1 - c.shimmerDarken)
  if t.active && !t.halfBrick && noSun then return .done a
  let wallSpecial := (t.wall >= 88 && t.wall <= 93) || t.wall == 241
  if !wallSpecial || t.liquid >= 255 then return .done a
  r := put a (rgb tr tg tb)
  let i : Nat := if t.wall == 241 then 6 else (t.wall.toNat - 88)
  let r := match i with
    | 0 => rgb (r.x*0.9) (r.y*0.15) (r.z*0.9)
    | 1 => rgb (r.x*0.9) (r.y*0.9) (r.z*0.15)
    | 2 => rgb (r.x*0.15) (r.y*0.15) (r.z*0.9)
    | 3 => rgb (r.x*0.15) (r.y*0.9) (r.z*0.15)
    | 4 => rgb (r.x*0.9) (r.y*0.15) (r.z*0.15)
    | 5 => disco c 1
    | 6 => rgb (r.x*0.9) (r.y*0.5) 0
    | _ => r
  return .done r

private def applyHell (c : SourceContext) (t : TileView) (light : RGB) : Result RGB := do
  let q : F := 0.55 + (Float.sin (c.globalTimeWrappedHourly.toFloat * 2.0)).toFloat32 * 0.08
  let wallVisible ← visibleWall c t
  let mut r := light
  if (!t.active || !((← c.tileNoSunLight t.tileType)) || t.slope != 0 || t.halfBrick) &&
      wallVisible && t.liquid < 200 && r.x < q then
    r := put r (rgb q (q*0.6) (q*0.2))
  let noSun ← c.tileNoSunLight t.tileType
  if t.active && !t.halfBrick && noSun then return .done r
  let special := (t.wall >= 88 && t.wall <= 93) || t.wall == 241
  if !special || t.liquid >= 255 then return .done r
  let base := rgb q (q*0.6) (q*0.2)
  let i : Nat := if t.wall == 241 then 6 else t.wall.toNat - 88
  let v := match i with
    | 0 => rgb (base.x*0.9) (base.y*0.15) (base.z*0.9)
    | 1 => rgb (base.x*0.9) (base.y*0.9) (base.z*0.15)
    | 2 => rgb (base.x*0.15) (base.y*0.15) (base.z*0.9)
    | 3 => rgb (base.x*0.15) (base.y*0.9) (base.z*0.15)
    | 4 => rgb (base.x*0.9) (base.y*0.15) (base.z*0.15)
    | 5 => disco c 1
    | 6 => rgb (base.x*0.9) (base.y*0.5) 0
    | _ => base
  return .done (put r v)

private def wallColour (c : SourceContext) (t : TileView) (seed : RNG) : Result (RGB × RNG) := do
  let blocked ← c.wallBlocked t
  let emit (v : RGB) (painted := false) : Result (RGB × RNG) := do
    if blocked then return (Vector3.zero, seed)
    if painted && t.wallColor != 0 then return ((← c.paintColor t.wallColor), seed)
    return (v, seed)
  let w := t.wall.toNat
  match w with
  | 33 => emit (rgb 0.09 0.052500002 0.24)
  | 44 => emit (disco c 0.15)
  | 137 => emit (rgb 0.2975 0 0)
  | 153 => emit (rgb 0.6 0.6 0)
  | 154 => emit (rgb 0.6 0 0.6)
  | 155 => emit (rgb 0 0.6 0)
  | 156 => emit (rgb 0 0 0.6)
  | 164 => emit (rgb 0.6 0 0)
  | 165 => emit (rgb 0.6 0.6 0)
  | 166 => emit (rgb 0.6 0 0.6)
  | 167 => emit (rgb 0 0.6 0)
  | 168 => emit (rgb 0 0.6 0.6)
  | 169 => emit (rgb 0.6 0.3 0)
  | 170 => emit (rgb 0.6 0.6 0.6)
  | 171 => emit (rgb 0.6 0.3 0.6)
  | 172 => emit (rgb 0.3 0.6 0.6)
  | 173 => emit (rgb 0.3 0.6 0.3)
  | 174 => emit (rgb 0.3 0.3 0.6)
  | 175 => emit (rgb 0.6 0.3 0.3)
  | 176 => emit (rgb 0.6 0.6 0.6)
  | 182 => emit (rgb 0.24 0.12 0.09)
  | 341 => emit (rgb 0.25 0.1 0)
  | 342 => emit (rgb 0 0.25 0)
  | 343 => emit (rgb 0 0.16 0.34)
  | 344 => emit (rgb 0.3 0 0.17)
  | 345 => emit (rgb 0.3 0 0.35)
  | 346 => emit (disco c 0.25)
  | 357 => emit (rgb 0.15 0.27 0.3)
  | _ => return (Vector3.zero, seed)

private def applyWall (c : SourceContext) (t : TileView) (seed : RNG) (light : RGB) : Result (RGB × RNG) := do
  let (v, seed) ← wallColour c t seed
  return (put light v, seed)

private def applyLiquid (c : SourceContext) (t : TileView) (light : RGB) : Result RGB := do
  if t.liquid == 0 then return light
  if t.lava then
    let q : F := 0.55 + (270 - c.mouseTextColor.toFloat32) / 900
    return put light (rgb q (q*0.6) (q*0.2))
  if t.shimmer then
    let x : F := 0.7 + (270 - c.mouseTextColor.toFloat32) / 900
    let y : F := 0.7 + (270 - c.mouseTextColor.toFloat32) / 125
    return put light (rgb (x*0.6) (y*0.25) (x*0.9))
  return light

/-- Static direct families visible in the complete switch.  Dynamic families return a typed
pending operation rather than being delegated to a callback or silently erased. -/
private def staticTile (c : SourceContext) (t : TileView) (x y : Int32) : Result RGB :=
  let direct (v : RGB) := .done v
  match t.tileType.toNat with
  | 4 => if t.frameX < 66 then .pending (.tileDynamic t.tileType "TorchID.TorchColor") else .done Vector3.zero
  | 17 => direct (rgb 0.83 0.6 0.5)
  | 20 => if t.frameX / 18 >= 30 && t.frameX / 18 <= 32 then direct (rgb 0.325 0.15 0.05) else .done Vector3.zero
  | 22 => direct (rgb 0.12 0.07 0.32)
  | 26 => if t.frameX == 0 then direct (rgb 0.85 0.5 0.3) else .done Vector3.zero
  | 27 => if t.frameX == 0 then direct (rgb 0.45 1 0.45) else .done Vector3.zero
  | 28 => direct (rgb 0.4 0.6 1.1)
  | 29 => direct (rgb 0.85 0.85 0.3)
  | 30 => direct (rgb 0.6 1.026 0.96000004)
  | 31 => if t.frameX < 36 then direct (rgb 0.3 0.27 0) else .done Vector3.zero
  | 42 => if t.frameX == 0 then direct (rgb 0.9 0.1 0.75) else .done Vector3.zero
  | 49 => if t.frameX == 0 then direct (rgb 0 0.35 0.8) else .done Vector3.zero
  | 61 => if t.frameX == 144 then direct (rgb 0.42 0.81 0.52) else .done Vector3.zero
  | 70 | 71 | 72 => direct (rgb 0.25 0.1 0)
  | 77 => direct (rgb 0.75 0.45 0.25)
  | 83 => if t.frameX < 36 then direct (disco c 1) else .done Vector3.zero
  | 84 => .pending (.tileDynamic t.tileType "time/rain/day and dynamic frame")
  | 92 | 93 | 94 | 95 | 96 | 97 | 98 | 99 | 100 => direct (rgb 0.8 0.3 0.1)
  | 125 | 126 | 127 | 128 | 129 => direct (rgb 0.7 0.3 0.2)
  | 133 => direct (rgb 0.83 0.6 0.5)
  | 140 => if t.frameX == 0 then direct (rgb 0.9 0.1 0.75) else .done Vector3.zero
  | 149 => if t.frameX == 0 then direct (rgb 0.2 0.3 0.32) else .done Vector3.zero
  | 160 => if t.frameX == 0 then direct (rgb 0.2 0.4 0.8) else .done Vector3.zero
  | 171 | 173 | 174 => direct (rgb 0.8 0.3 0.1)
  | 184 => if t.frameX == 0 then direct (rgb 1 1 1) else .done Vector3.zero
  | 190 => direct (rgb 0.7 0.3 0.2)
  | 204 => if t.frameX == 0 then direct (rgb 0.2 0.3 0.32) else .done Vector3.zero
  | 209 => if t.frameX == 0 then direct (rgb 0.9 0.1 0.75) else .done Vector3.zero
  | 215 => .pending (.tileDynamic t.tileType "frame/random torch family")
  | 235 | 236 | 237 | 238 => direct (rgb 0.7 0.2 0.1)
  | 262 | 263 | 264 | 265 | 266 | 267 | 268 | 269 | 270 | 271 => direct (rgb 0.75 0.75 0.75)
  | 286 => direct (rgb 0.1 0.2 0.7)
  | 302 => direct (rgb 0.83 0.6 0.5)
  | 316 | 317 | 318 => .pending (.tileDynamic t.tileType "jellyfishCageMode/frame")
  | 327 => direct (rgb 0.5 0.35 0.1)
  | 336 | 337 | 338 | 339 | 340 | 341 | 342 | 343 | 344 | 345 | 346 | 347 | 348 | 349 | 350 | 351 | 352 | 353 | 354 | 355 | 356 => direct (rgb 0.75 0.6 0.3)
  | 370 => direct (rgb 0.32 0.16 0.12)
  | 372 => direct (rgb 0.4 0.2 0.15)
  | 381 | 390 | 391 => direct (rgb 0.25 0.1 0)
  | 405 => .pending (.tileDynamic t.tileType "frame/random animated source")
  | 415 | 416 | 417 | 418 => direct (rgb 0.7 0.5 0.1)
  | 429 => direct (rgb 0.35 0.1 0.25)
  | 463 | 491 | 500 | 501 | 502 | 503 => direct (rgb 0.7 0.4 0.8)
  | 517 | 519 => .pending (.tileDynamic t.tileType "random/animation")
  | 528 | 529 | 530 | 531 | 533 | 534 | 539 | 540 => direct (rgb 0.3 0.16 0.34)
  | 548 | 564 | 565 | 566 | 572 => direct (rgb 0.7 0.3 0.2)
  | 578 | 579 | 580 | 581 | 582 => direct (rgb 0.3 0.1 0.25)
  | 592 | 593 | 594 | 597 | 598 => direct (rgb 0.7 0.3 0.2)
  | 613 | 614 => direct (rgb 0.7 0.3 0.2)
  | 619 | 620 | 621 | 622 | 623 | 624 | 625 | 626 | 627 | 628 => direct (rgb 0.7 0.3 0.2)
  | 646 | 656 | 657 | 658 | 659 | 660 | 661 | 662 | 663 => direct (rgb 0.7 0.3 0.2)
  | 667 | 687 | 688 | 689 | 690 | 691 | 692 | 693 | 694 | 695 | 696 | 697 | 698 | 699 | 700 | 701 | 702 | 703 => direct (rgb 0.7 0.3 0.2)
  | 708 | 711 | 717 | 718 | 719 => direct (rgb 0.35 0.63 0.7)
  | 739 => direct (rgb 0.35 0.63 0.7)
  | _ => .pending (.tileTable t.tileType)

/-- `GetTileLight`: coordinate modifier is applied before altitude branching, and the active
source is skipped for inactive tiles.  The random stream returned is the post-call stream. -/
def getTileLight (s : Scanner) (c : SourceContext) (t : TileView) (x y : Int32) : Result (Scanner × RGB) := do
  let localRandom := s.random.withModifierXY x y
  let light ← if y.toFloat ≤ c.worldSurface then applySurface c t x y Vector3.zero
    else if y > c.underworldLayer then applyHell c t Vector3.zero else .done Vector3.zero
  let (light, random) ← applyWall c t localRandom light
  let light ← if t.active then
    let tile ← staticTile c t x y
    pure (put light tile)
  else pure light
  let light ← applyLiquid c t light
  return ({random := random}, light)
end Lean4Terria.OriginalTileLightSources
