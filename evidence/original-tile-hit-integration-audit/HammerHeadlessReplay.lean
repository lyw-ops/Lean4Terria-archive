import Lean.Data.Json
import Lean4Terria.OriginalHammerForeground

/-! Differential replay of the vanilla foreground-hammer traces (`../native/work/fg_*.json`) through
`Lean4Terria.OriginalHammerForeground`.

Start: the box after the 10 settle frames (tile types, half / slope, frames of frame-important tiles,
frame numbers, walls and wall frames as vanilla framed them), a fresh `HitTile`, the captured
`poundRelease` and swing timing. Per frame the harness supplies only the player-side input as vanilla
saw it: use key held, `Player.tileTargetX/Y`, the mouse pixel, and the player position at the end of
the previous frame; and the `UpdatePlayers` stream advanced by every earlier sample plus this frame's
samples outside the item phase. The Lean code carries terrain, frame numbers, wall frames, hit cache,
`poundRelease`, timing and world items.

Compared every frame: type / half / slope / wall of every box cell; `frameNumber` of every active,
not frame-important cell (this checks the value of the re-roll sample); wall frames of every wall
cell; `itemAnimation`, `itemTime`, `poundRelease`; `HitTile` slots 0-7 and 493-500 (X, Y, damage,
type, timeToLive), the same `order` entries and `bufferLocation`; new world items (slot, item,
Float32 position and velocity); the player push (new `position.Y` bits and `gfxOffY`); and the sample
count: on a frame where Lean draws, vanilla's count minus Lean's must equal the player baseline of the
latest frame where Lean drew nothing.

usage: lean --run HammerReplay.lean [--quiet] fg_*.json -/

open Lean Lean4Terria
open OriginalWorld (Terrain Tile TileRun Header)
open OriginalHammerForeground

def num (j : Json) : Int := (j.getInt?).toOption.getD 0
def arr (j : Json) : Array Json := (j.getArr?).toOption.getD #[]
def field (j : Json) (k : String) : Json := j.getObjValD k
def jbool (j : Json) : Bool := (j.getBool?).toOption.getD false
def str (j : Json) : String := (j.getStr?).toOption.getD ""
def flt (j : Json) : Float := match j with
  | .num n => n.toFloat
  | _ => 0
/-- Float32 from a hex string ("0x47009000"). -/
def bits (j : Json) : Float32 :=
  let digits := (str j).toList.drop 2
  let v : Nat := digits.foldl (fun acc c => acc * 16 + (if c.isDigit then c.toNat - '0'.toNat else c.toLower.toNat - 'a'.toNat + 10)) 0
  Float32.ofBits v.toUInt32

/-- cell: [x, y, type (−1 none), half, slope, frameX, frameY, frameNumber, wall, wallFrameX, wallFrameY,
wallFrameNumber, inActive] -/
def tileOf (c : Array Json) : Tile :=
  let t := num c[2]!
  let id : Option UInt16 := if t < 0 then none else some t.toNat.toUInt16
  { id
    frame := if id.any Tables.frameImportant then some (num c[5]!, num c[6]!) else none
    wall := (num c[8]!).toNat.toUInt16
    shape := if num c[3]! == 1 then .halfBlock else if num c[4]! == 0 then .full else .slope (num c[4]!).toNat.toUInt8
    actuated := num c[12]! == 1 }

def terrainOf (box : Array Json) (cells : Array Json) : Terrain := Id.run do
  let (x0, y0, x1, y1) := (num box[0]!, num box[1]!, num box[2]!, num box[3]!)
  let header : Header :=
    { name := "fixture", seed := "42", generatorVersion := 0, id := 0, width := 4200, height := 1200,
      gameMode := 0, spawnX := 0, spawnY := 0, surface := 300, rockLayer := 400, sectionOffsets := #[] }
  let mut m : Std.HashMap (Int × Int) Tile := {}
  for c in cells do
    let c := arr c
    m := m.insert (num c[0]!, num c[1]!) (tileOf c)
  let empty : Tile := default
  let mut columns : Array (Array TileRun) := #[]
  for x in [0:4200] do
    if (x : Int) < x0 || (x : Int) > x1 then columns := columns.push #[{ endY := 1200, tile := empty }]
    else
      let mut runs : Array TileRun := #[{ endY := y0.toNat, tile := empty }]
      for y in [y0.toNat:y1.toNat + 1] do runs := runs.push { endY := y + 1, tile := (m.get? (x, y)).getD empty }
      runs := runs.push { endY := 1200, tile := empty }
      columns := columns.push runs
  return { header, columns }

def wallFramesOf (cells : Array Json) : OriginalWallWork.WallFrames := Id.run do
  let mut f : OriginalWallWork.WallFrames := {}
  for c in cells do
    let c := arr c
    if num c[8]! > 0 then f := f.insert ((num c[0]!).toNat, (num c[1]!).toNat) ⟨(num c[9]!).toNat, (num c[10]!).toNat, (num c[11]!).toNat⟩
  return f

def frameNumbersOf (cells : Array Json) : TileFrameNumbers := Id.run do
  let mut f : TileFrameNumbers := {}
  for c in cells do
    let c := arr c
    if num c[2]! ≥ 0 then f := f.insert ((num c[0]!).toNat, (num c[1]!).toNat) (num c[7]!).toNat
  return f

def advanceRandom (r : UnifiedRandom) : Nat → UnifiedRandom
  | 0 => r
  | n + 1 => advanceRandom r.nextInt.2 n

def hitSlots : List Nat := (List.range 8) ++ (List.range' 493 8)

structure Sim where
  work : OriginalWallWork.Work
  frames : TileFrameNumbers
  hits : HitTile := {}
  poundRelease : Bool
  timing : OriginalItemUse.Timing

def replay (quiet : Bool) (path : String) : IO (Nat × Nat) := do
  let fx ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let name := str (field fx "scenario")
  let box := arr (field fx "box")
  let ticks := arr (field fx "ticks")
  let start := 10
  let init := ticks[start - 1]!
  let seed := num (field fx "world_seed")
  let mut drawn := (ticks.extract 0 start).foldl (fun n t => n + (num (field t "rng_draws")).toNat) 0
  let cells0 := arr (field init "cells")
  let mut sim : Sim :=
    { work := { terrain := terrainOf box cells0, frames := wallFramesOf cells0, random := UnifiedRandom.seed seed }
      frames := frameNumbersOf cells0, poundRelease := jbool (field init "poundRelease")
      timing := { itemAnimation := (num (field init "itemAnimation")).toNat, itemTime := (num (field init "itemTime")).toNat } }
  let mut prev := init
  let mut lastQuiet := (num (field init "rng_draws")).toNat
  let mut prevHeld := false
  let mut mouse : Float32 × Float32 := (0, 0)
  let mut ok := 0
  let mut bad := 0
  let mut shown := 0
  let mut events : Array String := #[]
  for fr in ticks.extract start ticks.size do
    let t := num (field fr "t")
    let nDraws := (num (field fr "rng_draws")).toNat
    let held := (arr (field fr "keys")).any (str · == "MouseLeft")
    let mt := arr (field fr "mouse_tile")
    if mt.size ≥ 2 then
      let (ox, oy) := if mt.size == 4 then (num mt[2]!, num mt[3]!) else (8, 8)
      mouse := (Float32.ofInt (num mt[0]! * 16 + ox), Float32.ofInt (num mt[1]! * 16 + oy))
    let tt := arr (field fr "tileTarget")
    let target : Option OriginalMining.Cell := some ⟨(num tt[0]!).toNat, (num tt[1]!).toNat⟩
    let pos := arr (field prev "pos_bits")
    let body : OriginalPlayerCollision.Body := { position := ⟨bits pos[0]!, bits pos[1]!⟩, velocity := ⟨0, 0⟩ }
    let slots := (arr (field prev "items")).map fun e => (num (arr e)[0]!).toNat
    let items : OriginalItems.WorldItems := (Array.range (if slots.isEmpty then 0 else slots.foldl max 0 + 1)).map fun i =>
      if slots.contains i then some { stack := .ofItem 0, position := ⟨0, 0⟩, velocity := ⟨0, 0⟩ } else none
    let input : Input := { held, pressed := held && !prevHeld, target, mouse }
    let run (random : UnifiedRandom) :=
      let w := { sim.work with random, items, draws := 0, changed := #[] }
      OriginalHammerForeground.hammer w (fun _ _ => none) sim.frames sim.hits sim.poundRelease body sim.timing 2746 input
    let probe := run (UnifiedRandom.seed 1)
    let c := probe.work.draws
    let baseline := nDraws - c
    let r := run (advanceRandom (UnifiedRandom.seed seed) (drawn + baseline))
    let mut issues : Array String := #[]
    if c > nDraws then issues := issues.push s!"samples lean {c} > native {nDraws}"
    else if c > 0 && baseline != lastQuiet then issues := issues.push s!"samples lean {c}+{lastQuiet} native {nDraws}"
    if let some u := r.unsupported then issues := issues.push s!"unsupported target {u}"
    for cj in arr (field fr "cells") do
      let cv := arr cj
      let (x, y) := ((num cv[0]!).toNat, (num cv[1]!).toNat)
      let l := (r.work.terrain.tile? x y).getD default
      let lt : Int := (l.id.map (·.toNat : UInt16 → Int)).getD (-1)
      let lh : Int := if l.shape == .halfBlock then 1 else 0
      let ls : Int := match l.shape with | .slope k => k.toNat | _ => 0
      if lt != num cv[2]! || lh != num cv[3]! || ls != num cv[4]! || l.wall.toNat != (num cv[8]!).toNat then
        issues := issues.push s!"cell {x},{y} lean {lt}/h{lh}/s{ls}/w{l.wall} native {num cv[2]!}/h{num cv[3]!}/s{num cv[4]!}/w{num cv[8]!}"
      else
        if lt ≥ 0 && !Tables.frameImportant lt.toNat.toUInt16 then
          let lf := (r.frames.get? (x, y)).getD 99
          if lf != (num cv[7]!).toNat then issues := issues.push s!"frameNumber {x},{y} lean {lf} native {num cv[7]!}"
        if l.wall > 0 then
          let lw := r.work.frames.get? (x, y)
          let nw : OriginalWallWork.WallFrame := ⟨(num cv[9]!).toNat, (num cv[10]!).toNat, (num cv[11]!).toNat⟩
          if lw != some nw then issues := issues.push s!"wall frame {x},{y} lean {repr lw} native ({nw.frameX},{nw.frameY},{nw.number})"
    if r.timing.itemAnimation != (num (field fr "itemAnimation")).toNat || r.timing.itemTime != (num (field fr "itemTime")).toNat then
      issues := issues.push s!"timing lean {r.timing.itemAnimation}/{r.timing.itemTime} native {num (field fr "itemAnimation")}/{num (field fr "itemTime")}"
    if r.poundRelease != jbool (field fr "poundRelease") then
      issues := issues.push s!"poundRelease lean {r.poundRelease} native {jbool (field fr "poundRelease")}"
    -- HitTile
    for h in arr (field fr "hits") do
      let k := (num (field h "slot")).toNat
      let e := r.hits.data[k]!
      let n : HitEntry := { x := num (field h "X"), y := num (field h "Y"), damage := num (field h "damage"),
                            type := (num (field h "type")).toNat, timeToLive := num (field h "timeToLive") }
      if e != n then issues := issues.push s!"hit slot {k} lean {repr e} native {repr n}"
    for k in hitSlots do
      let n := num (field (field fr "order") (toString k))
      if (r.hits.order[k]! : Int) != n then issues := issues.push s!"order[{k}] lean {r.hits.order[k]!} native {n}"
    if (r.hits.bufferLocation : Int) != num (field fr "bufferLocation") then
      issues := issues.push s!"bufferLocation lean {r.hits.bufferLocation} native {num (field fr "bufferLocation")}"
    -- world items spawned this frame
    let prevSlots := (arr (field prev "items")).map fun e => (num (arr e)[0]!).toNat
    let spawns := (arr (field fr "items")).filter fun e => !prevSlots.contains (num (arr e)[0]!).toNat
    let lean := (r.work.items.toList.zipIdx.filterMap fun (d, i) => if prevSlots.contains i then none else d.map (i, ·)).toArray
    if lean.size != spawns.size then issues := issues.push s!"spawn count lean {lean.size} native {spawns.size}"
    for (sp, (i, d)) in spawns.zip lean do
      let sp := arr sp
      let wi := field (field fr "world_item_slots") (toString (num sp[0]!))
      let p := arr (field wi "position_bits"); let v := arr (field wi "velocity_bits")
      if !((num sp[0]!).toNat == i && (num sp[1]!).toNat == d.stack.item.toNat &&
          d.position.x.toBits == (bits p[0]!).toBits && d.position.y.toBits == (bits p[1]!).toBits &&
          d.velocity.x.toBits == (bits v[0]!).toBits && d.velocity.y.toBits == (bits v[1]!).toBits) then
        issues := issues.push s!"spawn lean slot {i} item {d.stack.item}"
    -- player push
    let gPrev := flt (field prev "gfxOffY")
    let gNow := flt (field fr "gfxOffY")
    let posNow := arr (field fr "pos_bits")
    match r.push with
    | some p =>
      if p.y.toBits != (bits posNow[1]!).toBits || (gPrev == 0 && p.gfxOffY.toFloat != gNow) then
        issues := issues.push s!"push lean y {p.y} gfx {p.gfxOffY} native y {bits posNow[1]!} gfx {gNow}"
    | none =>
      if gPrev ≤ 0 && gNow > 0 then issues := issues.push s!"native push (gfxOffY {gNow}) without a Lean push"
    -- event log for the report
    if r.shaped.isSome || r.wallHit.isSome || r.push.isSome || !spawns.isEmpty then
      let cellStr := match r.shaped with
        | some cell =>
          let l := (r.work.terrain.tile? cell.x cell.y).getD default
          let sh := match l.shape with | .full => "full" | .halfBlock => "half" | .slope k => s!"s{k}"
          s!" shape ({cell.x},{cell.y})→{sh}#{(r.frames.get? (cell.x, cell.y)).getD 0}"
        | none => ""
      let wallStr := match r.wallHit with
        | some cell => s!" wall-hit ({cell.x},{cell.y}) w{((r.work.terrain.tile? cell.x cell.y).getD default).wall}"
        | none => ""
      let pushStr := match r.push with
        | some p => s!" push y={p.y} gfx+{p.gfxOffY}"
        | none => ""
      events := events.push s!"    t{t} {str (field fr "phase")} lean draws {c} (+{baseline}) anim/time {r.timing.itemAnimation}/{r.timing.itemTime} pr {r.poundRelease}{cellStr}{wallStr}{pushStr}{if spawns.isEmpty then "" else s!" drops {spawns.size}"} {if issues.isEmpty then "=" else "≠"}"
    if issues.isEmpty then ok := ok + 1
    else
      bad := bad + 1
      if shown < 4 then IO.println s!"MISMATCH {name} t{t} {str (field fr "phase")}: {issues.toList.take 5}"
      shown := shown + 1
    if c == 0 then lastQuiet := nDraws
    drawn := drawn + nDraws
    sim := { work := r.work, frames := r.frames, hits := r.hits, poundRelease := r.poundRelease, timing := r.timing }
    prevHeld := held
    prev := fr
  IO.println s!"{if bad == 0 then "ok  " else "FAIL"} {name}: {ok}/{ok + bad} frames"
  if !quiet then for e in events do IO.println e
  return (ok, bad)

def main (args : List String) : IO UInt32 := do
  let (quiet, files) := match args with
    | "--quiet" :: rest => (true, rest)
    | rest => (false, rest)
  let mut ok := 0
  let mut bad := 0
  for p in files do
    let (o, b) ← replay quiet p
    ok := ok + o; bad := bad + b
  IO.println s!"total {ok}/{ok + bad} frames match"
  return if bad == 0 then 0 else 1
