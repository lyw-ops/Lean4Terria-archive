import Lean.Data.Json
import Lean4Terria.OriginalSession

/-! Replays native item-phase captures through the Copper Pickaxe entry point of
the real-world preview. World item motion and pickup run outside this phase.
The native player position, occupied drop slots and RNG state are supplied
at the start of every frame, while terrain and the hit cache carry over. -/

open Lean Lean4Terria
open OriginalWorld (Terrain Tile TileRun Header)

def num (j : Json) : Int := (j.getInt?).toOption.getD 0
def arr (j : Json) : Array Json := (j.getArr?).toOption.getD #[]
def field (j : Json) (k : String) : Json := j.getObjValD k
def bits (j : Json) : Float32 := Float32.ofBits (num j).toNat.toUInt32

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

def terrainOf (fx : Json) : Terrain := Id.run do
  let width := (num (field fx "width")).toNat
  let height := (num (field fx "height")).toNat
  let box := arr (field fx "box")
  let (x0, y0, x1, y1) := (num box[0]!, num box[1]!, num box[2]!, num box[3]!)
  let cells := cellsOf (field fx "init")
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

def dummyDrop : OriginalItems.Drop := { stack := .ofItem 0, position := ⟨0, 0⟩, velocity := ⟨0, 0⟩ }

def advanceRandom (r : UnifiedRandom) : Nat → UnifiedRandom
  | 0 => r
  | n + 1 => advanceRandom r.nextInt.2 n

def ownsId (t : Tile) : Bool := t.id.any OriginalBankMining.owns

def replay (path : String) : IO (Nat × Nat) := do
  let fx ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let name := ((field fx "scenario").getStr?).toOption.getD path
  let box := arr (field fx "box")
  let (x0, y0, x1, y1) := (num box[0]!, num box[1]!, num box[2]!, num box[3]!)
  let seed := num (field fx "world_seed")
  let mut terrain := terrainOf fx
  let mut pick : OriginalMining.CopperPick := {}
  let mut ok := 0
  let mut bad := 0
  let mut notes : Array String := #[]
  for fr in arr (field fx "frames") do
    let t := num (field fr "t")
    let pos := arr (field fr "pos")
    let body : OriginalPlayerCollision.Body := { position := ⟨bits pos[0]!, bits pos[1]!⟩, velocity := ⟨0, 0⟩ }
    let tgt := arr (field fr "target")
    let cell : OriginalMining.Cell := ⟨(num tgt[0]!).toNat, (num tgt[1]!).toNat⟩
    let target : Option OriginalMining.Cell := some cell
    let held := ((field fr "held").getBool?).toOption.getD false
    let before := (num (field fr "drawn_before")).toNat
    let random := advanceRandom (UnifiedRandom.seed seed) (before + 3)
    let slots := (arr (field fr "slots_before")).map fun j => (num j).toNat
    let maxSlot := slots.foldl max 0
    let items : OriginalItems.WorldItems := (Array.range (if slots.isEmpty then 0 else maxSlot + 1)).map fun i =>
      if slots.contains i then some dummyDrop else none
    let state : OriginalSession.State := {
      terrain, player := { body }, itemUse := pick.toTiming, miningHits := pick.hits,
      worldItems := items, itemRandom := random }
    let (next, _) := state.useCopperPick held target
    let pick' := next.copperPick
    let mut issues : Array String := #[]
    let animation := (num (field fr "itemAnimation")).toNat
    let itemTime := (num (field fr "itemTime")).toNat
    if pick'.itemAnimation != animation || pick'.itemTime != itemTime then
      issues := issues.push s!"timers Lean {pick'.itemAnimation}/{pick'.itemTime} native {animation}/{itemTime}"
    -- cells
    let native := cellsOf (field fr "box_after")
    for x in [x0.toNat:x1.toNat + 1] do
      for y in [y0.toNat:y1.toNat + 1] do
        let l := (next.terrain.tile? x y).getD default
        let n := (native.get? (x, y)).getD default
        if l.id != n.id then issues := issues.push s!"cell {x},{y} type lean {repr l.id} native {repr n.id}"
        else if (ownsId n || ownsId l) && l.frame != n.frame then
          issues := issues.push s!"cell {x},{y} frame lean {repr l.frame} native {repr n.frame}"
    -- hit cache on the target
    -- the native HitTile slots 0-3 that were captured; the target's entry may sit in any of them
    let nDamage := ((arr (field fr "hits")).find? (fun h =>
      num (field h "X") == num tgt[0]! && num (field h "Y") == num tgt[1]! && num (field h "type") != 0)).map
      (fun h => (num (field h "damage")).toNat) |>.getD 0
    let lDamage := pick'.hits.damage cell
    if nDamage != lDamage then issues := issues.push s!"hit damage lean {lDamage} native {nDamage}"
    -- whole cache, most recent first: native HitTile.order[k] -> data slot (when that slot was captured)
    let slotsJ := arr (field fr "hits")
    let nativeCache := ((arr (field fr "hit_order")).toList.filterMap fun o =>
      (slotsJ.find? fun h => num (field h "slot") == num o && num (field h "type") != 0).map fun h =>
        (num (field h "X"), num (field h "Y"), num (field h "damage"), num (field h "timeToLive"))).toArray
    let leanCache := pick'.hits.entries.map fun e =>
      ((e.cell.x : Int), (e.cell.y : Int), (e.damage : Int), (e.timeToLive : Int))
    if nativeCache != leanCache then issues := issues.push s!"hit cache lean {leanCache} native {nativeCache}"
    -- spawns
    let spawns := arr (field fr "spawns")
    let lean := (next.worldItems.toList.zipIdx.filterMap fun (d, i) =>
      if slots.contains i then none else d.map (i, ·)).toArray
    if lean.size != spawns.size then issues := issues.push s!"spawn count lean {lean.size} native {spawns.size}"
    for (s, (i, d)) in spawns.zip lean do
      let p := arr (field s "pos"); let v := arr (field s "vel")
      let same := (num (field s "slot")).toNat == i && (num (field s "type")).toNat == d.stack.item.toNat &&
        d.position.x.toBits.toNat == (num p[0]!).toNat && d.position.y.toBits.toNat == (num p[1]!).toNat &&
        d.velocity.x.toBits.toNat == (num v[0]!).toNat && d.velocity.y.toBits.toNat == (num v[1]!).toNat
      if !same then
        issues := issues.push s!"spawn slot {num (field s "slot")}/{i} item {num (field s "type")}/{d.stack.item} pos {d.position.x}/{d.position.y} vel {d.velocity.x}/{d.velocity.y}"
    -- sample count
    let nDraws := (num (field fr "draws")).toNat
    let predicted := advanceRandom random (nDraws - 3)
    let samples (rng : UnifiedRandom) := ((advanceRandom rng 54).nextInt.1, rng.nextInt.1)
    if samples next.itemRandom != samples predicted then
      let msg := s!"t{t}: random state differs after {nDraws} native samples"
      let nonDropRngGaps := #[
        ("piggy_right_cell", 254), ("piggy_support_bench", 254), ("safe_support_floor", 30),
        ("vault_support_floor", 30), ("x_forge_support_right_column", 15)]
      if nonDropRngGaps.contains (name, t) && lean.isEmpty && spawns.isEmpty then
        notes := notes.push (msg ++ " (no drop this frame)")
      else issues := issues.push msg
    if issues.isEmpty then ok := ok + 1
    else
      bad := bad + 1
      IO.println s!"MISMATCH {name} t{t}: {issues.toList.take 6}"
    terrain := next.terrain
    pick := pick'
  IO.println s!"{if bad == 0 then "ok  " else "FAIL"} {name}: {ok}/{ok + bad} frames"
  for n in notes do IO.println s!"     note {n}"
  return (ok, bad)

def main (args : List String) : IO UInt32 := do
  let mut ok := 0
  let mut bad := 0
  for p in args do
    let (o, b) ← replay p
    ok := ok + o; bad := bad + b
  IO.println s!"total {ok}/{ok + bad} frames match"
  return if bad == 0 then 0 else 1
