import Lean.Data.Json
import Lean4Terria.OriginalChestMining

/-! Differential replay of the vanilla chest traces (`../fixture/*.json`) through
`Lean4Terria.OriginalChestMining` (`place` for a held container item, `advance` for the Copper
Pickaxe).

Per frame the harness supplies only what the native frame had before `ItemCheck`: player position,
held key, mouse tile, the selected item and its stack, and the `UpdatePlayers` stream advanced by
every earlier sample plus this frame's samples that the module does not own (the native count minus
the module's own count, all drawn before `ItemCheck`). Terrain, the runtime chest table, the item
timing and the hit cache are carried by the Lean code itself. Opening a chest by right-click is
outside the module; on that frame the harness copies the native `player.chest`.

Compared every frame: type of every box cell and frames of container cells; `FindChest` at both
spots; `FindEmptyChest`; `player.chest`; the hit cache (cells, damage and time to live, most recent
first); each new world item (slot, item, position and velocity bits); the sample count. -/

open Lean Lean4Terria
open OriginalWorld (Terrain Tile TileRun Header Chest)

def num (j : Json) : Int := (j.getInt?).toOption.getD 0
def arr (j : Json) : Array Json := (j.getArr?).toOption.getD #[]
def field (j : Json) (k : String) : Json := j.getObjValD k
def bits (j : Json) : Float32 := Float32.ofBits (num j).toNat.toUInt32
def jbool (j : Json) : Bool := (j.getBool?).toOption.getD false

def tileOf (c : Array Json) : Tile :=
  let fx := num c[3]!; let fy := num c[4]!; let sl := num c[5]!
  { id := some (num c[2]!).toNat.toUInt16
    frame := if fx == -1 && fy == -1 then none else some (fx, fy)
    shape := if sl == 0 then .full else .slope sl.toNat.toUInt8 }

def cellsOf (j : Json) : Std.HashMap (Int × Int) Tile := Id.run do
  let mut m := {}
  for c in arr j do
    let c := arr c
    m := m.insert (num c[0]!, num c[1]!) (tileOf c)
  return m

def terrainOf (width height : Nat) (x0 y0 x1 y1 : Int) (cells : Std.HashMap (Int × Int) Tile) : Terrain := Id.run do
  let header : Header := Header.mk "fixture" "42" 0 0 width height 0 0 0 300 400 #[] false
  let empty : Tile := default
  let mut columns : Array (Array TileRun) := #[]
  for x in [0:width] do
    if (x : Int) < x0 || (x : Int) > x1 then
      columns := columns.push #[{ endY := height, tile := empty }]
    else
      let mut runs : Array TileRun := #[{ endY := y0.toNat, tile := empty }]
      for y in [y0.toNat:y1.toNat + 1] do
        runs := runs.push { endY := y + 1, tile := (cells.get? (x, y)).getD empty }
      runs := runs.push { endY := height, tile := empty }
      columns := columns.push runs
  return { header, columns }

def advanceRandom (r : UnifiedRandom) : Nat → UnifiedRandom
  | 0 => r
  | n + 1 => advanceRandom r.nextInt.2 n

def dummyDrop : OriginalItems.Drop := { stack := .ofItem 0, position := ⟨0, 0⟩, velocity := ⟨0, 0⟩ }
def isContainer (t : Tile) : Bool := t.id.any OriginalChestMining.isContainerTile
def toInt (o : Option Nat) : Int := match o with | some i => i | none => -1

structure Sim where
  terrain : Terrain
  chests : Array Chest
  timing : OriginalItemUse.Timing := {}
  hits : OriginalMining.HitCache := {}
  opened : Option Nat := none

/-- One native frame through the module, with a given stream. -/
def frame (s : Sim) (fr : Json) (random : UnifiedRandom) (items : OriginalItems.WorldItems) :
    Sim × OriginalChestMining.World := Id.run do
  let pos := arr (field fr "pos")
  let body : OriginalPlayerCollision.Body := { position := ⟨bits pos[0]!, bits pos[1]!⟩, velocity := ⟨0, 0⟩ }
  let tgt := arr (field fr "target")
  let cell : OriginalMining.Cell := ⟨(num tgt[0]!).toNat, (num tgt[1]!).toNat⟩
  let held := jbool (field fr "held")
  let item := (num (field fr "item")).toNat.toUInt16
  let count := (num (field fr "stack")).toNat
  let w : OriginalChestMining.World := { terrain := s.terrain, items, random, chests := s.chests }
  if item == 3509 then
    let (pick, w) := OriginalChestMining.advance ⟨s.timing, s.hits⟩ body { surface := 300 } w held (some cell)
    let opened := s.opened.filter fun i => !w.freed.contains i
    return ({ s with terrain := w.terrain, chests := w.chests, timing := pick.toTiming, hits := pick.hits, opened }, w)
  let placed := OriginalChestMining.place s.terrain s.chests body s.timing (.ofItem item count) held (some cell)
  return ({ s with terrain := placed.terrain, chests := placed.chests, timing := placed.timing }, { w with terrain := placed.terrain, chests := placed.chests })

def replay (path : String) : IO (Nat × Nat) := do
  let fx ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let name := ((field fx "scenario").getStr?).toOption.getD path
  let box := arr (field fx "box")
  let (x0, y0, x1, y1) := (num box[0]!, num box[1]!, num box[2]!, num box[3]!)
  let width := (num (field fx "width")).toNat; let height := (num (field fx "height")).toNat
  let mut cells := cellsOf (field fx "init")
  -- the support variant under the chest's left column (half brick / actuation are not in the cell strings)
  let sv := field fx "support_variant"
  if !sv.isNull then
    if (sv.getStr?).toOption == some "empty" then cells := cells.erase (2060, 296)
    else
      let t : Tile := { id := some (num (field sv "type")).toNat.toUInt16
                        frame := if (field sv "frameX").isNull then none else some (num (field sv "frameX"), num (field sv "frameY"))
                        shape := if jbool (field sv "halfBrick") then .halfBlock
                          else if num (field sv "slope") != 0 then .slope (num (field sv "slope")).toNat.toUInt8 else .full
                        actuated := jbool (field sv "inActive") }
      cells := cells.insert (2060, 296) t
  -- runtime table: seed42's 174 records (placeholder coordinates), then the fixture's PlaceTile chest
  let mut chests : Array Chest := (Array.range (num (field fx "records_before")).toNat).map fun (i : Nat) =>
    { x := 100000 + (i : Int), y := 0, name := "", items := Array.replicate 40 none }
  if jbool (field fx "raw_chest") then
    let mut items : Array (Option OriginalWorld.ChestItem) := Array.replicate 40 none
    for c in arr (field fx "raw_contents") do
      let c := arr c
      items := items.set! (num c[0]!).toNat (some ⟨num c[1]!, (num c[2]!).toNat, 0, false⟩)
    let rawAt := arr (field fx "raw_at")
    chests := chests.push { x := num rawAt[0]!, y := num rawAt[1]!, name := "", items }
  let seed := num (field fx "world_seed")
  let mut sim : Sim := { terrain := terrainOf width height x0 y0 x1 y1 cells, chests,
                         opened := if num (field fx "player_chest_before") ≥ 0 then some (num (field fx "player_chest_before")).toNat else none }
  let mut ok := 0
  let mut bad := 0
  -- samples every native frame draws outside ItemCheck (the idle minimum of the trace)
  let baseline := ((arr (field fx "frames")).map fun fr => (num (field fr "draws")).toNat).foldl min 1000000
  for fr in arr (field fx "frames") do
    let t := num (field fr "t")
    let slots := (arr (field fr "slots_before")).map fun j => (num j).toNat
    let items : OriginalItems.WorldItems := (Array.range (if slots.isEmpty then 0 else slots.foldl max 0 + 1)).map fun i =>
      if slots.contains i then some dummyDrop else none
    let before := (num (field fr "drawn_before")).toNat
    let nDraws := (num (field fr "draws")).toNat
    -- pass 1 to learn the module's own sample count, pass 2 with the stream positioned at ItemCheck
    let (_, probe) := frame sim fr (UnifiedRandom.seed seed) items
    let other := nDraws - probe.draws
    let (sim', w) := frame sim fr (advanceRandom (UnifiedRandom.seed seed) (before + other)) items
    let sim' := if ((field fr "phase").getStr?).toOption == some "rclick" then
        { sim' with opened := if num (field fr "player_chest") ≥ 0 then some (num (field fr "player_chest")).toNat else none }
      else sim'
    let mut issues : Array String := #[]
    let native := cellsOf (field fr "box_after")
    for x in [x0.toNat:x1.toNat + 1] do
      for y in [y0.toNat:y1.toNat + 1] do
        let l := (sim'.terrain.tile? x y).getD default
        let n := (native.get? (x, y)).getD default
        if l.id != n.id then issues := issues.push s!"cell {x},{y} type lean {repr l.id} native {repr n.id}"
        else if (isContainer l || isContainer n) && l.frame != n.frame then
          issues := issues.push s!"cell {x},{y} frame lean {repr l.frame} native {repr n.frame}"
    let fa := toInt (OriginalChestMining.findChest sim'.chests 2060 294)
    let fb := toInt (OriginalChestMining.findChest sim'.chests 2053 294)
    let ff := toInt (OriginalChestMining.firstFree sim'.chests 1 1)
    if fa != num (field fr "chest_A") || fb != num (field fr "chest_B") || ff != num (field fr "first_free") then
      issues := issues.push s!"chests lean A {fa} B {fb} free {ff} native {num (field fr "chest_A")} {num (field fr "chest_B")} {num (field fr "first_free")}"
    if toInt sim'.opened != num (field fr "player_chest") then
      issues := issues.push s!"player.chest lean {toInt sim'.opened} native {num (field fr "player_chest")}"
    let slotsJ := arr (field fr "hits")
    let nativeCache := ((arr (field fr "hit_order")).toList.filterMap fun o =>
      (slotsJ.find? fun h => num (field h "slot") == num o && num (field h "type") != 0 && num (field h "damage") != 0).map fun h =>
        (num (field h "X"), num (field h "Y"), num (field h "damage"), num (field h "timeToLive"))).toArray
    let leanCache := sim'.hits.entries.map fun e => ((e.cell.x : Int), (e.cell.y : Int), (e.damage : Int), (e.timeToLive : Int))
    if nativeCache != leanCache then issues := issues.push s!"hit cache lean {leanCache} native {nativeCache}"
    let spawns := arr (field fr "spawns")
    let lean := (w.items.toList.zipIdx.filterMap fun (d, i) => if slots.contains i then none else d.map (i, ·)).toArray
    if lean.size != spawns.size then issues := issues.push s!"spawn count lean {lean.size} native {spawns.size}"
    for (sp, (i, d)) in spawns.zip lean do
      let p := arr (field sp "pos"); let v := arr (field sp "vel")
      if !((num (field sp "slot")).toNat == i && (num (field sp "type")).toNat == d.stack.item.toNat &&
          d.position.x.toBits.toNat == (num p[0]!).toNat && d.position.y.toBits.toNat == (num p[1]!).toNat &&
          d.velocity.x.toBits.toNat == (num v[0]!).toNat && d.velocity.y.toBits.toNat == (num v[1]!).toNat) then
        issues := issues.push s!"spawn {num (field sp "type")} lean slot {i} item {d.stack.item} pos {d.position.x},{d.position.y} vel {d.velocity.x},{d.velocity.y}"
    if w.draws + baseline != nDraws then issues := issues.push s!"samples lean {w.draws}+{baseline} native {nDraws}"
    if issues.isEmpty then ok := ok + 1
    else
      bad := bad + 1
      IO.println s!"MISMATCH {name} t{t} {((field fr "phase").getStr?).toOption.getD ""}: {issues.toList.take 5}"
    sim := sim'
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
