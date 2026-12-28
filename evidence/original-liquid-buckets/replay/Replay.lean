import Lean.Data.Json
import Lean4Terria.OriginalLiquidBuckets

/-!
`bucket-replay WORLD.wld VANILLA.json OUT.json`

Replays a probe scenario (`probe/blib.py`) with `Lean4Terria.OriginalLiquidBuckets`:
`OriginalLiquid.Runtime.load` with the probe's loader seed, the arena tiles and liquids written as the
probe writes them (no queueing), the starting inventory / mouse item, then per frame, from the vanilla
frame's inputs (`controlUseItem`, `tileTargetX/Y`, `position`, `selectedItem`):
`OriginalLiquidBuckets.advance` on the player stream, then `Runtime.frame` (the `UpdateWorld` liquid
schedule), `takeChanges`. Output per frame: timing, carried items, mouse item, sound, overflow, bucket
draws on the player stream, liquid draws, queue / buffer, changed cells (packed as the probe's op 85).
-/

open Lean Lean4Terria Lean4Terria.OriginalLiquid Lean4Terria.OriginalLiquidBuckets

def getI (j : Json) (k : String) : Int := (j.getObjValAs? Int k).toOption.getD 0
def getB (j : Json) (k : String) : Bool := (j.getObjValAs? Bool k).toOption.getD false
def arr (j : Json) : Array Json := (j.getArr?).toOption.getD #[]
def ints (j : Json) : Array Int := (arr j).map fun v => match v with
  | .bool b => if b then 1 else 0
  | v => (v.getInt?).toOption.getD 0

def packCell (c : OriginalLiquid.Cell) : Int :=
  c.liquid + c.kind * 256 + (if c.skip then 1024 else 0) + (if c.checking then 2048 else 0) +
    (if c.active then 4096 else 0) + (if c.halfBrick then 8192 else 0) + (if c.actuated then 16384 else 0) +
    c.slope * 32768 + c.type * 262144

def bits (j : Json) : Float32 :=
  let s := (j.getStr?).toOption.getD "0x0"
  let n := (s.drop 2).foldl (fun acc ch => acc * 16 + (if ch.isDigit then ch.toNat - 48 else ch.toLower.toNat - 87)) 0
  Float32.ofBits n.toUInt32

def stackJson (s : Option OriginalItems.Stack) : Json :=
  match s with
  | some s => toJson #[(s.item.toNat : Int), s.count, s.prefixId.toNat]
  | none => toJson #[(0 : Int), 0, 0]

def main (args : List String) : IO UInt32 := do
  let [wld, inp, outp] := args | IO.eprintln "usage: bucket-replay WORLD.wld VANILLA.json OUT.json"; return 2
  let terrain ← match OriginalWorld.decode (← IO.FS.readBinFile wld) with
    | .ok t => pure t
    | .error e => IO.eprintln e; return 1
  let sc ← match Json.parse (← IO.FS.readFile inp) with
    | .ok j => pure j
    | .error e => IO.eprintln e; return 1
  let loaderSeed := getI sc "loader_seed"
  let (r0, _) := Runtime.load terrain (getI sc "world_seed") (UnifiedRandom.seed loaderSeed)
    (hooks := objectHooks)
  let (_, r0) := r0.takeChanges
  -- load-time notes (known unported liquid-death styles, see the integration report) are not per frame
  let r0 := { r0 with liquid := { r0.liquid with unsupported := #[] } }
  -- the probe's arena: FILL (fresh tiles), SETTILE, SETLIQ
  let mut r := r0
  if let .ok a := sc.getObjVal? "arena" then
    if !a.isNull then
      let box := ints ((a.getObjVal? "box").toOption.getD .null)
      let setup : M Unit := do
        for x in [box[0]!.toNat : box[2]!.toNat + 1] do
          for y in [box[1]!.toNat : box[3]!.toNat + 1] do
            setCell x y {}
        for t in arr ((a.getObjVal? "tiles").toOption.getD .null) do
          let v := ints t
          let shape : OriginalWorld.TileShape := if v[4]! != 0 then .halfBlock else if v[3]! != 0 then .slope v[3]!.toNat.toUInt8 else .full
          setCell v[0]! v[1]! { id := some v[2]!.toNat.toUInt16, shape }
        for t in arr ((a.getObjVal? "liquids").toOption.getD .null) do
          let v := ints t
          modCell v[0]! v[1]! fun c => { c with liquid := v[2]!.toNat, kind := v[3]!.toNat }
      r := (r.run setup).2
      let (_, r') := r.takeChanges
      r := r'
  -- carried items as the probe set them (inventory dump after setup)
  let mut inventory : OriginalItems.Inventory := Array.replicate 58 none
  for e in arr ((sc.getObjVal? "inv0").toOption.getD .null) do
    let v := ints e
    if v[0]! < 58 then inventory := inventory.set! v[0]!.toNat (some (.ofItem v[1]!.toNat.toUInt16 v[2]!.toNat))
  let m0 := ints ((sc.getObjVal? "mouse0").toOption.getD .null)
  let mut mouse : Option OriginalItems.Stack := if m0[0]! > 0 then some (.ofItem m0[0]!.toNat.toUInt16 m0[1]!.toNat) else none
  let mut timing : OriginalItemUse.Timing := {}
  let mut player := UnifiedRandom.seed (getI sc "world_seed")
  let mut out : Array Json := #[]
  let mut prevSel : Option Nat := none
  for f in arr ((sc.getObjVal? "frames").toOption.getD .null) do
    let p := (f.getObjVal? "player").toOption.getD .null
    let pos := arr ((p.getObjVal? "position_bits").toOption.getD .null)
    let body : OriginalPlayerCollision.Body := { position := ⟨bits pos[0]!, bits pos[1]!⟩, velocity := ⟨0, 0⟩ }
    let tx := getI p "tileTargetX"
    let ty := getI p "tileTargetY"
    -- `selectedItem` as ItemCheck saw it: the previous frame's value
    let selected := prevSel.getD (getI f "selected").toNat
    prevSel := some (getI f "selected").toNat
    let carry : Carry := { inventory, mouse, selected }
    let res := advance r player timing carry
      { held := getB p "controlUseItem", target := if tx ≥ 0 && ty ≥ 0 then some ⟨tx.toNat, ty.toNat⟩ else none, body }
    timing := res.timing
    inventory := res.carry.inventory
    mouse := res.carry.mouse
    player := res.playerRandom
    let r1 := { res.liquids with liquid := { res.liquids.liquid with draws := 0 } }.frame
    let (cs, r2) := r1.takeChanges
    r := r2
    let cells := cs.filterMap fun c =>
      let a := packCell c.after
      if a != packCell c.before then some (toJson #[(c.x : Int), c.y, a]) else none
    let s := r.liquid
    out := out.push (Json.mkObj [
      ("t", toJson (getI f "t")),
      ("itemAnimation", toJson timing.itemAnimation), ("itemTime", toJson timing.itemTime),
      ("inv", toJson ((List.range 58).filterMap fun i => match inventory[i]! with
        | some st => if st.count > 0 then some (toJson #[(i : Int), st.item.toNat, st.count]) else none
        | none => none)),
      ("mouse", stackJson (mouse.filter (·.count > 0))),
      ("sound", match res.sound with | some so => toJson #[(so.type : Int), so.style, so.x, so.y] | none => Json.null),
      ("overflow", match res.overflow with | some o => toJson #[(o.stack.item.toNat : Int), o.stack.count, o.drawX, o.drawY] | none => Json.null),
      ("used", toJson res.used), ("bucket_draws", toJson res.playerDraws), ("liquid_draws", toJson s.draws),
      ("queue", toJson ((s.liquid.extract 0 s.numLiquid).map fun e => #[e.x, e.y, e.kill, e.delay])),
      ("buffer", toJson ((s.buffer.extract 0 s.numBuffer).map fun (x, y) => #[x, y])),
      ("cells", toJson cells), ("unsupported", toJson s.unsupported)])
    r := { r with liquid := { r.liquid with unsupported := #[] } }
  IO.FS.writeFile outp (Json.compress (Json.mkObj [("frames", Json.arr out)]))
  return 0
