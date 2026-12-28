import Lean.Data.Json
import Lean4Terria.OriginalWallWork

/-! Differential replay of the vanilla wall traces (`../native/work/place_*.json`, and `hammer_*.json`
once the hammer path is captured) through `Lean4Terria.OriginalWallWork`.

Starting state: the box after the last settle frame (tiles, wall types, wall frames and variants as
vanilla framed them). Per frame the harness supplies the player position, held key, mouse tile and
the selected stack (inventory slot, or `Main.mouseItem` while it holds one) as they were before the
frame, and the `UpdatePlayers` stream advanced by every earlier sample plus this frame's samples
outside the item phase (the trace's idle baseline). The Lean code carries terrain, wall frames,
item timing and the stack itself.

Compared every frame: wall type of every box cell; `wallFrameX/Y` and `wallFrameNumber` of every
cell with a wall; the used stack; `itemAnimation` and `itemTime`; new world items (slot, item,
position, velocity); and the sample count. -/

open Lean Lean4Terria
open OriginalWorld (Terrain Tile TileRun Header)

def num (j : Json) : Int := (j.getInt?).toOption.getD 0
def arr (j : Json) : Array Json := (j.getArr?).toOption.getD #[]
def field (j : Json) (k : String) : Json := j.getObjValD k
/-- Float32 from a hex string ("0x47009000") or an integer. -/
def bits (j : Json) : Float32 :=
  match j.getStr? with
  | .ok s =>
    let digits := s.toList.drop 2
    let v : Nat := digits.foldl (fun acc c => acc * 16 + (if c.isDigit then c.toNat - '0'.toNat else c.toLower.toNat - 'a'.toNat + 10)) 0
    Float32.ofBits v.toUInt32
  | .error _ => Float32.ofBits (num j).toNat.toUInt32
def str (j : Json) : String := (j.getStr?).toOption.getD ""

/-- cell: [x, y, type (−1 none), wall, wallFrameX, wallFrameY, wallFrameNumber, frameX, frameY, half, slope, inActive] -/
def tileOf (c : Array Json) : Tile :=
  let t := num c[2]!
  { id := if t < 0 then none else some t.toNat.toUInt16
    frame := if t ≥ 0 && (OriginalTileRules.collision t.toNat.toUInt16).platform then some (num c[7]!, num c[8]!) else none
    wall := (num c[3]!).toNat.toUInt16
    shape := if num c[9]! == 1 then .halfBlock else if num c[10]! == 0 then .full else .slope (num c[10]!).toNat.toUInt8
    actuated := num c[11]! == 1 }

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

def framesOf (cells : Array Json) : OriginalWallWork.WallFrames := Id.run do
  let mut f : OriginalWallWork.WallFrames := {}
  for c in cells do
    let c := arr c
    if num c[3]! > 0 then f := f.insert ((num c[0]!).toNat, (num c[1]!).toNat) ⟨(num c[4]!).toNat, (num c[5]!).toNat, (num c[6]!).toNat⟩
  return f

def advanceRandom (r : UnifiedRandom) : Nat → UnifiedRandom
  | 0 => r
  | n + 1 => advanceRandom r.nextInt.2 n

/-- The stack the item phase uses: the mouse item if any, else the selected slot. -/
def heldStack (prev : Json) (selected : Nat) : Option (OriginalItems.Stack × Bool) := do
  let mouse := arr (field prev "mouse")
  if num mouse[0]! > 0 then return ((.ofItem (num mouse[0]!).toNat.toUInt16 (num mouse[1]!).toNat), true)
  let slot ← (arr (field prev "inventory")).find? fun e => num (arr e)[0]! == selected
  let e := arr slot
  return ((.ofItem (num e[1]!).toNat.toUInt16 (num e[2]!).toNat), false)

structure Sim where
  work : OriginalWallWork.Work
  timing : OriginalItemUse.Timing := {}
  stack : Option OriginalItems.Stack := none
  hits : OriginalWallWork.WallHits := {}

def frame (s : Sim) (prev fr : Json) (random : UnifiedRandom) (items : OriginalItems.WorldItems) :
    Sim × OriginalWallWork.Work := Id.run do
  let pos := arr (field fr "pos_bits")
  let body : OriginalPlayerCollision.Body := { position := ⟨bits pos[0]!, bits pos[1]!⟩, velocity := ⟨0, 0⟩ }
  let held := (arr (field fr "keys")).any (str · == "MouseLeft")
  let tgt := arr (field fr "mouse_tile")
  let target : Option OriginalMining.Cell := if tgt.isEmpty then none else some ⟨(num tgt[0]!).toNat, (num tgt[1]!).toNat⟩
  let w := { s.work with random, items, draws := 0, changed := #[] }
  let some (stack, _) := heldStack prev (num (field fr "selected")).toNat
    | return ({ s with timing := s.timing.advance false 0 false, work := w }, w)
  if stack.item == OriginalWallWork.Tables.woodenHammer then
    let mouse : Float32 × Float32 := match target with
      | some c => ((c.x * 16 + 8).toUInt64.toFloat32, (c.y * 16 + 8).toUInt64.toFloat32)
      | none => (0, 0)
    let h := OriginalWallWork.hammer w (fun _ _ => none) s.hits body s.timing stack.item held target mouse
    return ({ s with work := h.work, timing := h.timing, hits := h.hits, stack := some stack }, h.work)
  let placed := OriginalWallWork.place w (fun _ _ => none) body s.timing stack held target
  return ({ s with work := placed.work, timing := placed.timing, stack := placed.stack }, placed.work)

def replay (path : String) : IO (Nat × Nat) := do
  let fx ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let name := str (field fx "scenario")
  let box := arr (field fx "box")
  let ticks := arr (field fx "ticks")
  let start := 10
  let init := ticks[start - 1]!
  let seed := num (field fx "world_seed")
  let baseline := (ticks.extract start ticks.size).foldl (fun m t => min m (num (field t "rng_draws")).toNat) 1000000
  let mut drawn := (ticks.extract 0 start).foldl (fun n t => n + (num (field t "rng_draws")).toNat) 0
  let mut sim : Sim := { work := { terrain := terrainOf box (arr (field init "cells")), frames := framesOf (arr (field init "cells")),
                                   random := UnifiedRandom.seed seed } }
  let mut prev := init
  let mut ok := 0
  let mut bad := 0
  for fr in ticks.extract start ticks.size do
    let t := num (field fr "t")
    let nDraws := (num (field fr "rng_draws")).toNat
    let slots := (arr (field prev "items")).map fun e => (num (arr e)[0]!).toNat
    let items : OriginalItems.WorldItems := (Array.range (if slots.isEmpty then 0 else slots.foldl max 0 + 1)).map fun i =>
      if slots.contains i then some { stack := .ofItem 0, position := ⟨0, 0⟩, velocity := ⟨0, 0⟩ } else none
    let random := advanceRandom (UnifiedRandom.seed seed) (drawn + baseline)
    let (sim', w) := frame sim prev fr random items
    let mut issues : Array String := #[]
    for c in arr (field fr "cells") do
      let c := arr c
      let (x, y) := ((num c[0]!).toNat, (num c[1]!).toNat)
      let l := (sim'.work.terrain.tile? x y).getD default
      if l.wall.toNat != (num c[3]!).toNat then issues := issues.push s!"wall {x},{y} lean {l.wall} native {num c[3]!}"
      else if l.wall > 0 then
        let lf := sim'.work.frames.get? (x, y)
        let nf : OriginalWallWork.WallFrame := ⟨(num c[4]!).toNat, (num c[5]!).toNat, (num c[6]!).toNat⟩
        if lf != some nf then issues := issues.push s!"frame {x},{y} lean {repr lf} native ({nf.frameX},{nf.frameY},{nf.number})"
    if sim'.timing.itemAnimation != (num (field fr "itemAnimation")).toNat || sim'.timing.itemTime != (num (field fr "itemTime")).toNat then
      issues := issues.push s!"timing lean {sim'.timing.itemAnimation}/{sim'.timing.itemTime} native {num (field fr "itemAnimation")}/{num (field fr "itemTime")}"
    -- the used stack after the frame (slot or mouse; a 0-count slot reads as cleared once vanilla refreshes it)
    let sel := (num (field fr "selected")).toNat
    let nativeStack : Nat := match heldStack fr sel with | some (st, _) => st.count | none => 0
    let leanStack : Nat := (sim'.stack.map (·.count)).getD 0
    if (heldStack prev sel).isSome && nativeStack != leanStack then issues := issues.push s!"stack lean {leanStack} native {nativeStack}"
    -- wall hit cache: native HitTile entries of type 2 in order
    let slotsJ := arr (field fr "hits")
    if !slotsJ.isEmpty then
      let nativeCache := ((arr (field fr "hit_order")).toList.filterMap fun o =>
        (slotsJ.find? fun h => num (field h "slot") == num o && num (field h "type") == 2 && num (field h "damage") != 0).map fun h =>
          (num (field h "X"), num (field h "Y"), num (field h "damage"), num (field h "timeToLive"))).toArray
      let leanCache := sim'.hits.entries.map fun e => ((e.cell.x : Int), (e.cell.y : Int), (e.damage : Int), (e.timeToLive : Int))
      if nativeCache != leanCache then issues := issues.push s!"hit cache lean {leanCache} native {nativeCache}"
    -- drops spawned this frame
    let prevSlots := (arr (field prev "items")).map fun e => (num (arr e)[0]!).toNat
    let spawns := (arr (field fr "items")).filter fun e => !prevSlots.contains (num (arr e)[0]!).toNat
    let lean := (w.items.toList.zipIdx.filterMap fun (d, i) => if prevSlots.contains i then none else d.map (i, ·)).toArray
    if lean.size != spawns.size then issues := issues.push s!"spawn count lean {lean.size} native {spawns.size}"
    for (sp, (i, d)) in spawns.zip lean do
      let sp := arr sp
      let wi := field (field fr "world_item_slots") (toString (num sp[0]!))
      let p := arr (field wi "position_bits"); let v := arr (field wi "velocity_bits")
      if !((num sp[0]!).toNat == i && (num sp[1]!).toNat == d.stack.item.toNat &&
          d.position.x.toBits == (bits p[0]!).toBits && d.position.y.toBits == (bits p[1]!).toBits &&
          d.velocity.x.toBits == (bits v[0]!).toBits && d.velocity.y.toBits == (bits v[1]!).toBits) then
        issues := issues.push s!"spawn lean slot {i} item {d.stack.item} pos {d.position.x},{d.position.y} vel {d.velocity.x},{d.velocity.y}"
    if w.draws + baseline != nDraws then issues := issues.push s!"samples lean {w.draws}+{baseline} native {nDraws}"
    if issues.isEmpty then ok := ok + 1
    else
      bad := bad + 1
      IO.println s!"MISMATCH {name} t{t} {str (field fr "phase")}: {issues.toList.take 6}"
    drawn := drawn + nDraws
    sim := sim'
    prev := fr
  IO.println s!"{if bad == 0 then "ok  " else "FAIL"} {name}: {ok}/{ok + bad} frames"
  return (ok, bad)

def debug (path : String) : IO Unit := do
  let fx ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let ticks := arr (field fx "ticks")
  let init := ticks[9]!
  let terrain := terrainOf (arr (field fx "box")) (arr (field init "cells"))
  for (x, y) in [(2060, 295), (2060, 296), (2061, 295), (2059, 295)] do
    let t := (terrain.tile? x y).getD default
    IO.println s!"{x},{y} id {repr t.id} wall {t.wall}"
  IO.println s!"held stack {repr ((heldStack init 0).map (·.1))}"
  let w : OriginalWallWork.Work := { terrain, frames := {}, random := UnifiedRandom.seed 1 }
  let body : OriginalPlayerCollision.Body := { position := ⟨32912, 4694⟩, velocity := ⟨0, 0⟩ }
  let p := OriginalWallWork.place w (fun _ _ => none) body {} (.ofItem 93 50) true (some ⟨2060, 295⟩)
  IO.println s!"place: used {p.used} timing {p.timing.itemAnimation}/{p.timing.itemTime} wall {((p.work.terrain.tile? 2060 295).getD default).wall}"
  IO.println s!"placeWall direct: {(OriginalWallWork.placeWall w (fun _ _ => none) 2060 295 4).isSome}"

def main (args : List String) : IO UInt32 := do
  if args.head? == some "--debug" then debug args[1]!; return 0
  let mut ok := 0
  let mut bad := 0
  for p in args do
    let (o, b) ← replay p
    ok := ok + o; bad := bad + b
  IO.println s!"total {ok}/{ok + bad} frames match"
  return if bad == 0 then 0 else 1
