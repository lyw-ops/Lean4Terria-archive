import Lean.Data.Json
import Lean4Terria.OriginalSession

/-! Replay each vanilla wall trace through the public Classic preview tick.
Vanilla supplies starting position, active stack and the random draws already spent outside the item
phase. The session carries terrain, wall frames, timing and its hit cache across frames. Drop origin
and velocity are compared in the wall-phase replay, before this entry point updates world items. -/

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
  let mut sim : OriginalSession.State := {
    terrain := terrainOf box (arr (field init "cells"))
    player := { body := {position := ⟨0, 0⟩, velocity := ⟨0, 0⟩} }
    wallFrames := framesOf (arr (field init "cells"))
    inventory := Array.replicate 50 none }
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
    let sel := (num (field fr "selected")).toNat
    let held := (arr (field fr "keys")).any (str · == "MouseLeft")
    let tgt := arr (field fr "mouse_tile")
    let target : Option OriginalMining.Cell := if tgt.isEmpty then none else
      some ⟨(num tgt[0]!).toNat, (num tgt[1]!).toNat⟩
    let pos := arr (field fr "pos_bits")
    let body := { sim.player.body with position := ⟨bits pos[0]!, bits pos[1]!⟩, velocity := ⟨0, 0⟩ }
    let carry := heldStack prev sel
    let inventory := (Array.replicate 50 none).set! sel (carry.bind fun (stack, cursor) =>
      if cursor then none else some stack)
    let cursor := carry.bind fun (stack, cursor) => if cursor then some stack else none
    let inputState := { sim with
      inventory
      mouseItem := cursor
      itemRandom := random
      player := { sim.player with body }
      worldItems := items }
    let mouse := target.map fun c => ((c.x * 16 + 8).toUInt64.toFloat32, (c.y * 16 + 8).toUInt64.toFloat32)
    let sim' := inputState.step {} sel held target false mouse
    let mut issues : Array String := #[]
    for c in arr (field fr "cells") do
      let c := arr c
      let (x, y) := ((num c[0]!).toNat, (num c[1]!).toNat)
      let l := (sim'.terrain.tile? x y).getD default
      if l.wall.toNat != (num c[3]!).toNat then issues := issues.push s!"wall {x},{y} lean {l.wall} native {num c[3]!}"
      else if l.wall.toNat > 0 then
        let lf := sim'.wallFrames.get? (x, y)
        let nf : OriginalWallWork.WallFrame := ⟨(num c[4]!).toNat, (num c[5]!).toNat, (num c[6]!).toNat⟩
        if lf != some nf then issues := issues.push s!"frame {x},{y} lean {repr lf} native ({nf.frameX},{nf.frameY},{nf.number})"
    if sim'.itemUse.itemAnimation != (num (field fr "itemAnimation")).toNat || sim'.itemUse.itemTime != (num (field fr "itemTime")).toNat then
      issues := issues.push s!"timing lean {sim'.itemUse.itemAnimation}/{sim'.itemUse.itemTime} native {num (field fr "itemAnimation")}/{num (field fr "itemTime")}"
    -- the used stack after the frame (slot or mouse; a 0-count slot reads as cleared once vanilla refreshes it)
    let nativeStack : Nat := match heldStack fr sel with | some (st, _) => st.count | none => 0
    let leanStack : Nat := ((sim'.equipped sel).map (·.count)).getD 0
    if (heldStack prev sel).isSome && nativeStack != leanStack then issues := issues.push s!"stack lean {leanStack} native {nativeStack}"
    -- wall hit cache: native HitTile entries of type 2 in order
    let slotsJ := arr (field fr "hits")
    if !slotsJ.isEmpty then
      let nativeCache := ((arr (field fr "hit_order")).toList.filterMap fun o =>
        (slotsJ.find? fun h => num (field h "slot") == num o && num (field h "type") == 2 && num (field h "damage") != 0).map fun h =>
          (num (field h "X"), num (field h "Y"), num (field h "damage"), num (field h "timeToLive"))).toArray
      let leanCache := sim'.wallHits.entries.map fun e => ((e.cell.x : Int), (e.cell.y : Int), (e.damage : Int), (e.timeToLive : Int))
      if nativeCache != leanCache then issues := issues.push s!"hit cache lean {leanCache} native {nativeCache}"
    let expectedRandom := advanceRandom random (nDraws - baseline)
    let (sample, _) := sim'.itemRandom.nextInt
    if sample != expectedRandom.nextInt.1 then
      issues := issues.push "item random stream"
    if issues.isEmpty then ok := ok + 1
    else
      bad := bad + 1
      IO.println s!"MISMATCH {name} t{t} {str (field fr "phase")}: {issues.toList.take 6}"
    drawn := drawn + nDraws
    sim := sim'
    prev := fr
  IO.println s!"{if bad == 0 then "ok  " else "FAIL"} {name}: {ok}/{ok + bad} frames"
  return (ok, bad)

def main (args : List String) : IO UInt32 := do
  let mut ok := 0
  let mut bad := 0
  for p in args do
    let (o, b) ← replay p
    ok := ok + o; bad := bad + b
  IO.println s!"total {ok}/{ok + bad} frames match"
  return if bad == 0 then 0 else 1
