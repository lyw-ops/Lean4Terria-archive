import Lean.Data.Json
import Lean4Terria.OriginalSession

/-! Full OriginalSession.State.step replay of the original hammer cases.
Each frame supplies the recorded previous body and player-phase random prefix.
The session keeps terrain, hit caches, timing, shape latch and framing across frames. -/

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
      gameMode := 0, spawnX := 0, spawnY := 0, surface := 323, rockLayer := 419, sectionOffsets := #[] }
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

def rngSignature (r : UnifiedRandom) : Int × Int :=
  (r.nextInt.1, r.nextInt.2.nextInt.1)

def replay (path : String) : IO (Nat × Nat) := do
  let fixture ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let name := str (field fixture "scenario")
  let ticks := arr (field fixture "ticks")
  unless ticks.size > 10 do throw (IO.userError s!"No native frames at {path}")
  let init := ticks[9]!
  let cells := arr (field init "cells")
  let seed := num (field fixture "world_seed")
  let mut drawn := (ticks.extract 0 10).foldl (fun n t => n + (num (field t "rng_draws")).toNat) 0
  let mut lastQuiet := (num (field init "rng_draws")).toNat
  let mut sim : OriginalSession.State := {
    terrain := terrainOf (arr (field fixture "box")) cells
    player := { body := { position := ⟨0,0⟩, velocity := ⟨0,0⟩ } }
    inventory := (Array.replicate 50 none).set! 0 (some (.ofItem 2746))
    wallFrames := wallFramesOf cells
    tileFrameNumbers := frameNumbersOf cells
    initialManaHeatPending := false
    poundRelease := jbool (field init "poundRelease")
    itemUse := { itemTime := (num (field init "itemTime")).toNat
                 itemAnimation := (num (field init "itemAnimation")).toNat } }
  let mut prev := init
  let mut mouse : Float32 × Float32 := (0,0)
  let mut good := 0
  let mut bad := 0
  for fr in ticks.extract 10 ticks.size do
    let t := num (field fr "t")
    let nDraws := (num (field fr "rng_draws")).toNat
    let held := (arr (field fr "keys")).any (str · == "MouseLeft")
    let mt := arr (field fr "mouse_tile")
    if mt.size ≥ 2 then
      let (ox, oy) := if mt.size == 4 then (num mt[2]!, num mt[3]!) else (8,8)
      mouse := (Float32.ofInt (num mt[0]! * 16 + ox), Float32.ofInt (num mt[1]! * 16 + oy))
    let tt := arr (field fr "tileTarget")
    let target : Option OriginalMining.Cell := some ⟨(num tt[0]!).toNat, (num tt[1]!).toNat⟩
    let pos := arr (field prev "pos_bits")
    let vel := arr (field prev "vel_bits")
    let body := { sim.player.body with
      position := ⟨bits pos[0]!, bits pos[1]!⟩
      velocity := ⟨bits vel[0]!, bits vel[1]!⟩
      gfxOffY := (flt (field prev "gfxOffY")).toFloat32 }
    let slots := (arr (field prev "items")).map fun e => (num (arr e)[0]!).toNat
    let worldItems : OriginalItems.WorldItems := (Array.range (if slots.isEmpty then 0 else slots.foldl max 0 + 1)).map fun i =>
      if slots.contains i then some { stack := .ofItem 1, position := ⟨100,100⟩, velocity := ⟨0,0⟩ } else none
    let input : Input := { held, pressed := held && !sim.wallUseHeld, target, mouse }
    let preDraw := OriginalHammerForeground.hammer
      { terrain := sim.terrain, items := worldItems, frames := sim.wallFrames, random := UnifiedRandom.seed 1 }
      (fun _ _ => none) sim.tileFrameNumbers sim.hammerHits sim.poundRelease body sim.itemUse 2746 input
    let baseline := nDraws - preDraw.work.draws
    let originalRandom := advanceRandom (UnifiedRandom.seed seed) drawn
    sim := { sim with player := { sim.player with body }, itemRandom := originalRandom, worldItems }
    sim := sim.step {} 0 held target (mouse := some mouse)
    let mut problems : Array String := #[]
    for line in arr (field fr "cells") do
      let row := arr line
      let x := (num row[0]!).toNat
      let y := (num row[1]!).toNat
      let expected := tileOf row
      let actual := (sim.terrain.tile? x y).getD default
      if (actual.id, actual.shape, actual.wall, actual.actuated) !=
          (expected.id, expected.shape, expected.wall, expected.actuated) then
        problems := problems.push s!"tile {x},{y} lean {repr (actual.id, actual.shape, actual.wall)} native {repr (expected.id, expected.shape, expected.wall)}"
      if let some id := expected.id then
        if OriginalPlatformFraming.isPlatform id.toNat && actual.frame != expected.frame then
          problems := problems.push s!"platform frame {x},{y} {repr actual.frame} vs {repr expected.frame}"
        if !Tables.frameImportant id && sim.tileFrameNumbers.get? (x, y) != some (num row[7]!).toNat then
          problems := problems.push s!"frameNumber {x},{y}"
      if expected.wall > 0 then
        let native := some (⟨(num row[9]!).toNat,(num row[10]!).toNat,(num row[11]!).toNat⟩ : OriginalWallWork.WallFrame)
        if sim.wallFrames.get? (x,y) != native then problems := problems.push s!"wallFrame {x},{y}"
    if sim.itemUse.itemTime != (num (field fr "itemTime")).toNat || sim.itemUse.itemAnimation != (num (field fr "itemAnimation")).toNat then
      problems := problems.push s!"timing {sim.itemUse.itemAnimation}/{sim.itemUse.itemTime} vs {num (field fr "itemAnimation")}/{num (field fr "itemTime")}"
    if sim.poundRelease != jbool (field fr "poundRelease") then problems := problems.push "poundRelease"
    for row in arr (field fr "hits") do
      let idx := (num (field row "slot")).toNat
      let native : HitEntry := ⟨num (field row "X"),num (field row "Y"),num (field row "damage"),
        (num (field row "type")).toNat,num (field row "timeToLive")⟩
      if sim.hammerHits.data[idx]! != native then problems := problems.push s!"hit {idx}"
    for idx in hitSlots do
      if sim.hammerHits.order[idx]! != (num (field (field fr "order") (toString idx))).toNat then
        problems := problems.push s!"order {idx}"
    if sim.hammerHits.bufferLocation != (num (field fr "bufferLocation")).toNat then problems := problems.push "buffer"
    let resultingRandom := advanceRandom (UnifiedRandom.seed seed) (drawn + nDraws)
    if rngSignature sim.itemRandom != rngSignature resultingRandom ||
        (preDraw.work.draws > 0 && baseline != lastQuiet) then problems := problems.push "random"
    let drops := sim.worldItems.toList.zipIdx.filterMap fun (drop, i) =>
      if slots.contains i then none else drop.map fun drop => (i, drop.stack.item.toNat)
    let nativeDrops := (arr (field fr "items")).toList.filterMap fun e =>
      let e := arr e
      let i := (num e[0]!).toNat
      if slots.contains i then none else some (i, (num e[1]!).toNat)
    if drops != nativeDrops then problems := problems.push s!"drops {drops} vs {nativeDrops}"
    let nowG := (flt (field fr "gfxOffY")).toFloat32
    if nowG > body.gfxOffY then
      let nativeY := bits (arr (field fr "pos_bits"))[1]!
      if sim.player.body.position.y != nativeY || sim.player.body.gfxOffY != nowG then
        problems := problems.push s!"push lean y {sim.player.body.position.y} gfx {sim.player.body.gfxOffY}; native y {nativeY} gfx {nowG}"
    if problems.isEmpty then good := good + 1
    else
      if bad < 3 then IO.println s!"Mismatch {name} frame {t} {problems.toList.take 6}"
      bad := bad + 1
    if preDraw.work.draws == 0 then lastQuiet := nDraws
    drawn := drawn + nDraws
    prev := fr
  IO.println s!"{name}: {good}/{good + bad} frames"
  return (good, bad)

def main (args : List String) : IO UInt32 := do
  let mut good := 0
  let mut bad := 0
  for path in args do
    let (g,b) ← replay path
    good := good + g
    bad := bad + b
  IO.println s!"Session total: {good}/{good + bad} frames"
  return if bad == 0 then 0 else 1
