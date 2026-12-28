import Lean.Data.Json
import Lean4Terria.OriginalCombat
import Lean4Terria.OriginalTileRules


open Lean Lean4Terria
open OriginalDarkCaster (Arena Enemy Step)
open OriginalCollision (Vector Grid TileRules)
open OriginalWorld (LiquidKind)

private def arr (j : Json) : Array Json := j.getArr?.toOption.getD #[]
private def int (j : Json) : Int := j.getInt?.toOption.getD 0
private def nat (j : Json) : Nat := (int j).toNat
private def flag (j : Json) : Bool := j.getBool?.toOption.getD (int j != 0)
private def str (j : Json) : String := j.getStr?.toOption.getD ""
private def f64 (j : Json) : Float := (j.getNum?.toOption.getD 0).toFloat
private def f32 (j : Json) : Float32 := Float32.ofBits (nat j).toUInt32

private def vec (j : Json) : Vector :=
  let a := arr j
  ⟨f32 a[0]!, f32 a[1]!⟩

private def rect (j : Json) : Int × Int × Int × Int :=
  let a := arr j
  (int a[0]!, int a[1]!, int a[2]!, int a[3]!)

private def readRng (j : Json) : Array Int32 × Nat :=
  ⟨(arr (j.getObjValD "table")).map (Int32.ofInt ∘ int), nat (j.getObjValD "index")⟩

private def readPlayer (j : Json) : OriginalGreenSlime.Player :=
  let f := j.getObjValD
  { index := 1, active := flag (f "active"), dead := flag (f "dead"), ghost := flag (f "ghost")
    position := vec (f "position"), width := nat (f "width"), height := nat (f "height")
    aggro := int (f "aggro"), itemAnimation := int (f "itemAnimation") }

private def readEnemy (j : Json) : Enemy :=
  let f := j.getObjValD
  let ai := arr (f "ai")
  { kind := if int (f "netID") == 32 then .caster else .waterSphere, body :=
      { active := flag (f "active"), position := vec (f "position"), velocity := vec (f "velocity")
        oldPosition := vec (f "oldPosition"), oldVelocity := vec (f "oldVelocity")
        width := nat (f "width"), height := nat (f "height")
        direction := int (f "direction"), directionY := int (f "directionY")
        oldDirection := int (f "oldDirection"), oldDirectionY := int (f "oldDirectionY")
        spriteDirection := int (f "spriteDirection"), target := int (f "target")
        oldTarget := int (f "oldTarget"), targetRect := rect (f "targetRect")
        ai0 := f32 ai[0]!, ai1 := f32 ai[1]!, ai2 := f32 ai[2]!, ai3 := f32 ai[3]!
        collideX := flag (f "collideX"), collideY := flag (f "collideY"), wet := flag (f "wet")
        life := int (f "life"), lifeMax := int (f "lifeMax"), damage := int (f "damage")
        defDamage := int (f "defDamage"), defense := int (f "defense")
        timeLeft := int (f "timeLeft"), npcSlots := f32 (f "npcSlots")
        scale := f32 (f "scale"), rotation := f32 (f "rotation"), gfxOffY := f32 (f "gfxOffY")
        stepSpeed := f32 (f "stepSpeed"), stairFall := flag (f "stairFall")
        soundDelay := int (f "soundDelay"), aiAction := int (f "aiAction")
        justHit := flag (f "justHit"), netUpdate := flag (f "netUpdate")
        despawnEncouraged := flag (f "despawnEncouraged")
        frameY := (rect (f "frame")).2.1, frameCounter := (f32 (f "frameCounter")).toFloat } }

private def readFlags (j : Json) : Array Bool := Id.run do
  let a := arr j
  let mut flags := Array.replicate (nat (arr a.back!)[1]!) false
  for v in a do
    if let .ok index := v.getNat? then flags := flags.set! index true
  return flags

private def readGrid (j : Json) : Grid :=
  let f := j.getObjValD
  let cells := (arr (f "tiles")).foldl (init := ({} : Std.HashMap (Nat × Nat) OriginalWorld.Tile)) fun cells value =>
    let a := arr value
    let slope := nat a[5]!
    let amount := nat a[6]!
    let kind : LiquidKind := match nat a[7]! with
      | 1 => .lava | 2 => .honey | 3 => .shimmer | _ => .water
    cells.insert (nat a[0]!, nat a[1]!) {
      id := if flag a[10]! then some (nat a[2]!).toUInt16 else none
      frame := some (int a[8]!, int a[9]!)
      shape := if flag a[3]! then .halfBlock else if slope == 0 then .full else .slope slope.toUInt8
      actuated := flag a[4]!, wall := (nat a[11]!).toUInt16, tilePaint := (nat a[12]!).toUInt8
      liquid := if amount == 0 then none else some ⟨kind, amount.toUInt8⟩ }
  let solid := readFlags (f "tileSolid")
  let top := readFlags (f "tileSolidTop")
  let platform := readFlags (f "platforms")
  { width := nat (f "width"), height := nat (f "height")
    tileAt := fun x y => cells.getD (x, y) {}
    rules := fun id =>
      { solid := solid[id.toNat]?.getD false, solidTop := top[id.toNat]?.getD false
        platform := platform[id.toNat]?.getD false
        closedDoor := (OriginalTileRules.collision id).closedDoor } }

private def expect [BEq α] [Repr α] (field : String) (actual expected : α) : Except String Unit := do
  unless actual == expected do
    throw s!"{field}: Lean {repr actual}; original {repr expected}"

private def floats (f : Float32) : Float × UInt32 := (f.toFloat, f.toBits)

private def compare (actual expected : Enemy) : Except String Unit := do
  let a := actual.body
  let b := expected.body
  expect "netID/type" actual.npcType expected.npcType
  expect "position" (floats a.position.x, floats a.position.y) (floats b.position.x, floats b.position.y)
  expect "velocity" (floats a.velocity.x, floats a.velocity.y) (floats b.velocity.x, floats b.velocity.y)
  expect "oldPosition" (floats a.oldPosition.x, floats a.oldPosition.y) (floats b.oldPosition.x, floats b.oldPosition.y)
  expect "oldVelocity" (floats a.oldVelocity.x, floats a.oldVelocity.y) (floats b.oldVelocity.x, floats b.oldVelocity.y)
  expect "directions" (a.direction, a.directionY, a.spriteDirection, a.oldDirection, a.oldDirectionY)
    (b.direction, b.directionY, b.spriteDirection, b.oldDirection, b.oldDirectionY)
  expect "collisions / gravity" (a.collideX, a.collideY, a.stairFall)
    (b.collideX, b.collideY, b.stairFall)
  expect "tracking" (a.target, a.oldTarget, a.targetRect) (b.target, b.oldTarget, b.targetRect)
  expect "active / timeLeft" (a.active, a.timeLeft, a.despawnEncouraged) (b.active, b.timeLeft, b.despawnEncouraged)
  expect "gfxOffY / stepSpeed" (floats a.gfxOffY, floats a.stepSpeed) (floats b.gfxOffY, floats b.stepSpeed)
  expect "rotation" (floats a.rotation) (floats b.rotation)
  expect "animation" (a.frameY, floats a.frameCounter.toFloat32)
    (b.frameY, floats b.frameCounter.toFloat32)
  expect "AI timers" (a.ai0.toBits, a.ai1.toBits, a.ai2.toBits, a.ai3.toBits)
    (b.ai0.toBits, b.ai1.toBits, b.ai2.toBits, b.ai3.toBits)
  expect "life / effects" (a.life, a.lifeMax, a.soundDelay, a.netUpdate, a.justHit, a.aiAction)
    (b.life, b.lifeMax, b.soundDelay, b.netUpdate, b.justHit, b.aiAction)

private def localEnemy (j : Json) : Enemy :=
  let n := readEnemy j
  { n with body.target := if n.body.target == 1 then 0 else n.body.target
           body.oldTarget := if n.body.oldTarget == 1 then 0 else n.body.oldTarget }

private def check (world : OriginalGreenSlime.World) (row : Json) (last : Option OriginalCombat.State) :
    Except String OriginalCombat.State := do
  let f := row.getObjValD
  let p := readPlayer (f "player")
  let v := vec ((f "player").getObjValD "velocity")
  let body : OriginalPlayerCollision.Body := {
    position := p.position, velocity := v, width := p.width, height := p.height }
  let records := arr (f "npcs")
  let some first := records[0]? | throw "empty native NPC phase"
  let (table, index) := readRng (first.getObjValD "beforeRng")
  let births := arr (f "spheres")
  let freshSlot := births[0]?.map (fun b => nat (b.getObjValD "slot"))
  let start : OriginalCombat.State ← match last with
    | some s => pure s.updateProtectedSpawnSlots
    | none => do
      let mut actors := Array.replicate (freshSlot.getD 0) (OriginalCombat.Actor.savedNpc 999)
      if let some slot := freshSlot then
        actors := actors.push .empty
        expect "outside actor slot count" actors.size (slot + 1)
      for r in records do
        let n := r.getObjValD "before"
        let slot := nat (n.getObjValD "whoAmI")
        if some slot == freshSlot then continue
        actors := actors ++ Array.replicate (slot + 1 - actors.size) .empty
        actors := actors.set! slot (.darkCaster (localEnemy n))
      pure { actors }
  let start := { start with npcRandom := ⟨table, index⟩ }
  let clock := (f "clock").getObjValD
  let world := { world with dayTime := flag (clock "dayTime"), slimeRain := flag (clock "slimeRain") }
  let actual := start.advanceNpcs world body p.dead p.itemAnimation.toNat {}
  expect "NPC boundary" actual.npcBoundary none
  for r in records do
    let n := r.getObjValD "after"
    let slot := nat (n.getObjValD "whoAmI")
    let some enemy := actual.actors[slot]?.bind OriginalCombat.Actor.darkCaster?
      | throw s!"no caster or water sphere in slot {slot}"
    compare enemy (localEnemy n) |>.mapError (fun why => s!"slot {slot}: {why}")
  let expectedRng := readRng (records.back!.getObjValD "afterRng")
  expect "post-phase RNG" (actual.npcRandom.table, actual.npcRandom.inext) expectedRng
  for b in births do
    let f := b.getObjValD
    let slot := nat (f "slot")
    expect "new slot protection" (actual.protectedSlots[slot]?.getD 0) 2
    if !records.any (fun r => nat ((r.getObjValD "before").getObjValD "whoAmI") == slot) then
      let some enemy := actual.actors[slot]?.bind OriginalCombat.Actor.darkCaster?
        | throw "no lower-slot sphere"
      let some expected := OriginalDarkCaster.spawn 33 (int (f "x")) (int (f "y"))
        | throw "bad native sphere anchor"
      expect "lower-slot sphere held at newborn position" (enemy.body.position.x.toBits, enemy.body.position.y.toBits)
        (expected.body.position.x.toBits, expected.body.position.y.toBits)
      expect "lower-slot sphere held uninitialized" (enemy.body.target, enemy.body.timeLeft) (255, 937)
  return actual

def main (args : List String) : IO Unit := do
  let mut count := 0
  for path in args do
    let data ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
    let geometry := data.getObjValD "geometry"
    let geo := geometry.getObjValD
    let world : OriginalGreenSlime.World :=
      { grid := readGrid geometry, worldSurface := f64 (geo "surface"), rockLayer := f64 (geo "rock") }
    let rows := arr (data.getObjValD "rows")
    let scripted := (data.getObjVal? "scriptedCaster").isOk
    let selected := if scripted then rows else rows.filter (fun r =>
      let records := arr (r.getObjValD "npcs")
      let consecutive := (List.range (records.size - 1)).all fun i =>
        readRng (records[i]!.getObjValD "afterRng") == readRng (records[i + 1]!.getObjValD "beforeRng")
      !(arr (r.getObjValD "spheres")).isEmpty && consecutive)
    let mut state := none
    for row in selected do
      let tick := nat (row.getObjValD "tick")
      let actual ← IO.ofExcept ((check world row (if scripted then state else none)).mapError fun e =>
        IO.userError s!"{path} tick {tick} {e}")
      state := some actual
      count := count + 1
    IO.println s!"PASS {selected.size} common NPC phase(s) from {path}"
  IO.println s!"PASS {count} original phases through the production NPC slot scheduler."
