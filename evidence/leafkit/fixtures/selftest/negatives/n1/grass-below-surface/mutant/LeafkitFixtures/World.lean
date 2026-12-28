import Lean.Data.Json

/-! leafkit shared fixtures (Lean side). Builds the same tiles as `.lake/leafkit/fixtures/Fixtures.cs` from the same
descriptor `{"scene","w","h","surface","rock","seed"}` that the probe stores in a case's `in`, and computes the same
FNV-1a 64 `checksum`, so a replay can check `checksum (build d) = in.fixture.tilesChecksum` before trusting its world.
Map `FTile` into your leaf's own tile type. Tiles are unframed (frameX = frameY = 0). -/
namespace LeafkitFixtures.World

def dirt : UInt16 := 0
def stone : UInt16 := 1
def grass : UInt16 := 2
def wood : UInt16 := 30
def woodWall : UInt16 := 4

/-- The semantic fields of `Terraria.Tile` that fixtures set and the checksum covers. -/
structure FTile where
  active : Bool := false
  type : UInt16 := 0
  wall : UInt16 := 0
  liquid : UInt8 := 0
  liquidType : UInt8 := 0
  slope : UInt8 := 0
  halfBrick : Bool := false
  frameX : Int16 := 0
  frameY : Int16 := 0
  actuator : Bool := false
  inActive : Bool := false
  wires : UInt8 := 0
  deriving Repr, Inhabited, BEq

structure Desc where
  scene : String
  w : Nat := 200
  h : Nat := 150
  surface : Nat := 60
  rock : Nat := 90
  seed : Nat := 42
  deriving Repr, Inhabited

/-- Tiles x-major: index `x * h + y` (the checksum walks x outer, y inner, like `Main.tile[x, y]`). -/
structure World where
  w : Nat
  h : Nat
  tiles : Array FTile

def World.get (wd : World) (x y : Nat) : FTile := wd.tiles[x * wd.h + y]!
def World.modify (wd : World) (x y : Nat) (f : FTile → FTile) : World :=
  { wd with tiles := wd.tiles.modify (x * wd.h + y) f }

private def range (a b : Nat) : List Nat := (List.range (b - a)).map (· + a)

def build (d : Desc) : Except String World := do
  let base : World := { w := d.w, h := d.h, tiles := Array.replicate (d.w * d.h) {} }
  let mut wd := base
  for x in range 0 d.w do
    for y in range d.surface d.h do
      let t : UInt16 := if y == d.surface + 1 then grass else if y ≥ d.rock then stone else dirt
      wd := wd.modify x y fun c => { c with active := true, type := t }
  match d.scene with
  | "flat" => pure wd
  | "pool" =>
    for x in range (d.w / 2 - 30) (d.w / 2 - 20) do
      for y in range d.surface (d.surface + 4) do
        wd := wd.modify x y fun _ => { liquid := 255, liquidType := 0 }
    pure wd
  | "house" =>
    let x0 := d.w / 2 + 10; let y0 := d.surface - 6
    for x in range x0 (x0 + 10) do
      for y in range y0 d.surface do
        let edge := x == x0 || x == x0 + 9 || y == y0
        let door := (x == x0 || x == x0 + 9) && y ≥ d.surface - 3
        if edge && !door then wd := wd.modify x y fun c => { c with active := true, type := wood }
        if !edge then wd := wd.modify x y fun c => { c with wall := woodWall }
    pure wd
  | "cave" =>
    for x in range (d.w / 2 - 6) (d.w / 2 + 6) do
      for y in range (d.rock + 5) (d.rock + 11) do
        wd := wd.modify x y fun _ => {}
    pure wd
  | s => throw s!"unknown fixture scene {s}"

private def fnvPrime : UInt64 := 1099511628211
private def byte (h : UInt64) (b : UInt8) : UInt64 := (h ^^^ b.toUInt64) * fnvPrime
private def u16 (h : UInt64) (v : UInt16) : UInt64 := byte (byte h v.toUInt8) (v >>> 8).toUInt8
private def bool (h : UInt64) (b : Bool) : UInt64 := byte h (if b then 1 else 0)

/-- FNV-1a 64, identical to `Probe.TilesChecksum` in Fixtures.cs. -/
def checksum (wd : World) : UInt64 := Id.run do
  let mut h : UInt64 := 14695981039346656037
  for t in wd.tiles do
    h := bool h t.active; h := u16 h t.type; h := u16 h t.wall; h := byte h t.liquid; h := byte h t.liquidType
    h := byte h t.slope; h := bool h t.halfBrick; h := u16 h t.frameX.toUInt16; h := u16 h t.frameY.toUInt16
    h := bool h t.actuator; h := bool h t.inActive; h := byte h t.wires
  return h

open Lean in
def Desc.ofJson? (j : Json) : Except String Desc := do
  let n (k : String) (d : Nat) : Nat := ((j.getObjValD k).getNat?).toOption.getD d
  return { scene := ← (j.getObjValD "scene").getStr?, w := n "w" 200, h := n "h" 150, surface := n "surface" 60,
           rock := n "rock" 90, seed := n "seed" 42 }

end LeafkitFixtures.World
