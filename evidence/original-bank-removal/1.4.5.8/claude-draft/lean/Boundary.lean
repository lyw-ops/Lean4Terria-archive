import Lean.Data.Json
import Lean4Terria.OriginalBankMining

/-! Support re-check matrix (`../fixture-boundary/support_matrix.json`, vanilla direct calls with
`Main.rand = new UnifiedRandom(1)` per case) replayed through `OriginalBankMining`:

* `frame`: `WorldGen.TileFrame(cell)` → `OriginalBankMining.tileFrame`
* `kill` (dirt under an object): `WorldGen.KillTile(cell)` → the dirt drop (16 × 16 at the cell),
  the cell cleared, then `OriginalBankMining.afterKill`
* `kill_bench` (a Work Bench cell): cleared, then `afterKill` (the bench drops through `Check2x1`)

Compared: type, half brick, slope and actuation of every cell; frames of owned objects (18, 29, 97,
463, 491); every world item (slot, item, position and velocity bits); the sample count. -/

open Lean Lean4Terria
open OriginalWorld (Terrain Tile TileRun Header)

def num (j : Json) : Int := (j.getInt?).toOption.getD 0
def arr (j : Json) : Array Json := (j.getArr?).toOption.getD #[]
def field (j : Json) (k : String) : Json := j.getObjValD k
def str (j : Json) : String := (j.getStr?).toOption.getD ""

def tileOf (c : Array Json) : Tile :=
  let fx := num c[3]!; let fy := num c[4]!; let sl := num c[5]!
  { id := some (num c[2]!).toNat.toUInt16
    frame := if fx == -1 && fy == -1 then none else some (fx, fy)
    shape := if num c[6]! == 1 then .halfBlock else if sl == 0 then .full else .slope sl.toNat.toUInt8
    actuated := num c[7]! == 1 }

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

def owned (t : Tile) : Bool := t.id.any OriginalBankMining.owns

def main (args : List String) : IO UInt32 := do
  let path := args.headD "../fixture-boundary/support_matrix.json"
  let fx ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let width := (num (field fx "width")).toNat
  let height := (num (field fx "height")).toNat
  let seed := num (field fx "seed")
  let mut ok := 0
  let mut bad := 0
  for c in arr (field fx "cases") do
    let name := str (field c "name")
    let box := arr (field c "box")
    let (x0, y0, x1, y1) := (num box[0]!, num box[1]!, num box[2]!, num box[3]!)
    let terrain := terrainOf width height x0 y0 x1 y1 (cellsOf (field c "before"))
    let cellJ := arr (field c "cell")
    let (cx, cy) := (num cellJ[0]!, num cellJ[1]!)
    let w : OriginalBankMining.World := { terrain, items := #[], random := UnifiedRandom.seed seed }
    let kind := str (field c "call")
    let w' : OriginalBankMining.World :=
      if kind == "frame" then OriginalBankMining.tileFrame w cx cy
      else
        let cell : OriginalMining.Cell := ⟨cx.toNat, cy.toNat⟩
        let before := (w.terrain.tile? cell.x cell.y).getD default
        -- KillTile_DropItems: dirt yields item 2 in a 16 × 16 rectangle; owned objects drop in their checks
        let w := if before.id == some 0 then
            let (items, random) := OriginalItems.spawnStack w.items cell (.ofItem 2) w.random
            { w with items, random, draws := w.draws + 2 }
          else w
        let terrain := (w.terrain.replaceTile cell.x cell.y (OriginalMining.clearGround before)).getD w.terrain
        OriginalBankMining.afterKill { w with terrain } cell
    let mut issues : Array String := #[]
    let native := cellsOf (field c "after")
    for x in [x0.toNat:x1.toNat + 1] do
      for y in [y0.toNat:y1.toNat + 1] do
        let l := (w'.terrain.tile? x y).getD default
        let n := (native.get? (x, y)).getD default
        if l.id != n.id || l.actuated != n.actuated || l.shape != n.shape then
          issues := issues.push s!"cell {x},{y} lean {repr l.id}/{repr l.shape} native {repr n.id}/{repr n.shape}"
        else if (owned l || owned n) && l.frame != n.frame then
          issues := issues.push s!"cell {x},{y} frame lean {repr l.frame} native {repr n.frame}"
    let items := arr (field c "items")
    let lean := (w'.items.toList.zipIdx.filterMap fun (d, i) => d.map (i, ·)).toArray
    if lean.size != items.size then issues := issues.push s!"items lean {lean.size} native {items.size}"
    for (s, (i, d)) in items.zip lean do
      let p := arr (field s "pos"); let v := arr (field s "vel")
      if !((num (field s "slot")).toNat == i && (num (field s "type")).toNat == d.stack.item.toNat &&
          d.position.x.toBits.toNat == (num p[0]!).toNat && d.position.y.toBits.toNat == (num p[1]!).toNat &&
          d.velocity.x.toBits.toNat == (num v[0]!).toNat && d.velocity.y.toBits.toNat == (num v[1]!).toNat) then
        issues := issues.push s!"item {num (field s "type")} lean slot {i} {d.stack.item} pos {d.position.x},{d.position.y} vel {d.velocity.x},{d.velocity.y}"
    if w'.draws != (num (field c "draws")).toNat then
      issues := issues.push s!"samples lean {w'.draws} native {num (field c "draws")}"
    if issues.isEmpty then ok := ok + 1
    else
      bad := bad + 1
      IO.println s!"MISMATCH {name}: {issues.toList.take 5}"
  IO.println s!"support matrix: {ok}/{ok + bad} cases match"
  return if bad == 0 then 0 else 1
