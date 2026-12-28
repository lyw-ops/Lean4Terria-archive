import Lean.Data.Json
import Lean4Terria.OriginalPlayerLiquidHealth
import Lean4Terria.OriginalTileRules

/-!
`health-replay WORLD.wld VANILLA.json OUT.json` — rebuild the arena of a vanilla capture over the decoded world (as
the probe writes it: FILL box, SETTILE, SETLIQ), start from the capture's frame-0 player fields, and run
`OriginalPlayerLiquidHealth.Health.step` per frame with the position and `velocity.X` that frame started with
(the previous frame's end state). Output per frame: the health fields, events, draws.
-/

open Lean Lean4Terria Lean4Terria.OriginalPlayerLiquidHealth

def arr (j : Json) : Array Json := (j.getArr?).toOption.getD #[]
def field (j : Json) (k : String) : Json := (j.getObjVal? k).toOption.getD .null
def int (j : Json) : Int := match j with
  | .bool b => if b then 1 else 0
  | j => (j.getInt?).toOption.getD 0
def ints (j : Json) : Array Int := (arr j).map int
def gI (j : Json) (k : String) : Int := int (field j k)
def gB (j : Json) (k : String) : Bool := (j.getObjValAs? Bool k).toOption.getD false
def f32 (j : Json) : Float32 := match j.getNum? with
  | .ok n => n.toFloat.toFloat32
  | .error _ => 0
def vec (j : Json) : OriginalCollision.Vector := let a := arr j; ⟨f32 a[0]!, f32 a[1]!⟩

def healthOf (p : Json) (bt bm hc : Json) : Health :=
  { statLife := gI p "statLife", statLifeMax := gI p "statLifeMax", statLifeMax2 := gI p "statLifeMax2",
    breath := gI p "breath", breathMax := gI p "breathMax", breathCD := gI p "breathCD",
    lifeRegen := gI p "lifeRegen", lifeRegenCount := gI p "lifeRegenCount", lifeRegenTime := f32 (field p "lifeRegenTime"),
    immune := gB p "immune", immuneTime := gI p "immuneTime", immuneNoBlink := gB p "immuneNoBlink",
    hurtCooldowns := ints hc, lavaTime := gI p "lavaTime", lavaMax := gI p "lavaMax",
    buffType := (ints bt).map (·.toNat), buffTime := ints bm, onFire := gB p "onFire", lavaWet := gB p "lavaWet",
    dead := gB p "dead", respawnTimer := gI p "respawnTimer" }

def main (args : List String) : IO UInt32 := do
  let [wld, inp, outp] := args | IO.eprintln "usage: health-replay WORLD.wld VANILLA.json OUT.json"; return 2
  let terrain ← IO.ofExcept (OriginalWorld.decode (← IO.FS.readBinFile wld))
  let sc ← IO.ofExcept (Json.parse (← IO.FS.readFile inp))
  -- the arena as the probe writes it
  let mut cells : Std.HashMap (Nat × Nat) OriginalWorld.Tile := {}
  let a := field sc "arena"
  let box := ints (field a "box")
  if box.size == 4 then
    for x in [box[0]!.toNat : box[2]!.toNat + 1] do
      for y in [box[1]!.toNat : box[3]!.toNat + 1] do
        cells := cells.insert (x, y) {}
  for t in arr (field a "tiles") do
    let v := ints t
    let shape : OriginalWorld.TileShape := if v[4]! != 0 then .halfBlock else if v[3]! != 0 then .slope v[3]!.toNat.toUInt8 else .full
    cells := cells.insert (v[0]!.toNat, v[1]!.toNat) { id := some v[2]!.toNat.toUInt16, shape }
  for t in arr (field a "liquids") do
    let v := ints t
    let kind : OriginalWorld.LiquidKind := match v[3]! with | 1 => .lava | 2 => .honey | 3 => .shimmer | _ => .water
    let c := cells.getD (v[0]!.toNat, v[1]!.toNat) {}
    cells := cells.insert (v[0]!.toNat, v[1]!.toNat) { c with liquid := some { kind, amount := v[2]!.toNat.toUInt8 } }
  let base := OriginalCollision.Grid.ofTerrain terrain OriginalTileRules.collision
  let tileAt : Nat → Nat → OriginalWorld.Tile := fun x y => (cells.get? (x, y)).getD (base.tileAt x y)
  let grid : OriginalCollision.Grid := { base with tileAt }
  let st := field sc "start"
  let mut h := healthOf (field st "player") (field st "buffType") (field st "buffTime") (field st "hurtCooldowns")
  let mut pos := vec (field (field st "player") "position")
  let mut vx := (vec (field (field st "player") "velocity")).x
  let mut rng : Rng := { stream := UnifiedRandom.seed 42 }
  let mut out : Array Json := #[]
  -- HEALTH_ORDER=end feeds each frame its own end-of-frame position and velocity instead (order check)
  let atEnd := (← IO.getEnv "HEALTH_ORDER") == some "end"
  for f in arr (field sc "frames") do
    let p := field f "player"
    if atEnd then
      pos := vec (field p "position")
      vx := (vec (field p "velocity")).x
    let before := rng.draws
    let (h', events, rng') := h.step grid { position := pos, velocityX := vx, statDefense := gI p "statDefense" } rng
    h := h'
    rng := rng'
    out := out.push (Json.mkObj [
      ("t", field f "t"),
      ("statLife", toJson h.statLife), ("statLifeMax2", toJson h.statLifeMax2), ("breath", toJson h.breath),
      ("breathCD", toJson h.breathCD), ("lifeRegen", toJson h.lifeRegen), ("lifeRegenCount", toJson h.lifeRegenCount),
      ("lifeRegenTimeBits", toJson h.lifeRegenTime.toBits.toNat), ("immune", toJson h.immune), ("immuneTime", toJson h.immuneTime),
      ("hurtCooldowns", toJson h.hurtCooldowns), ("lavaTime", toJson h.lavaTime), ("lavaMax", toJson h.lavaMax),
      ("buffType", toJson h.buffType), ("buffTime", toJson h.buffTime), ("lavaWet", toJson h.lavaWet),
      ("dead", toJson h.dead), ("respawnTimer", toJson h.respawnTimer),
      ("events", toJson (events.map fun e => toString (repr e))), ("draws", toJson (rng.draws - before))])
    -- the next frame starts where this one ended (vanilla's own movement)
    pos := vec (field p "position")
    vx := (vec (field p "velocity")).x
  IO.FS.writeFile outp (Json.compress (Json.mkObj [("frames", Json.arr out)]))
  return 0
