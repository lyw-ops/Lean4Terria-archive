import Lean.Data.Json
import Lean4Terria.OriginalOldSlime
import Lean4Terria.OriginalTileRules

/-! Independent continuous NPC685 replay. Each scenario starts from its declared
NPC.NewNPC anchor and seed. Both NPC state and the complete RNG state are carried
forward by Lean; captured before/after states are assertions, never feedback. -/

open Lean Lean4Terria
open OriginalGreenSlime (Slime Rng)
open OriginalCollision (Vector Grid)
open OriginalWorld (LiquidKind)

private def arr (j : Json) : Array Json := j.getArr?.toOption.getD #[]
private def int (j : Json) : Int := j.getInt?.toOption.getD 0
private def nat (j : Json) : Nat := (int j).toNat
private def flag (j : Json) : Bool := j.getBool?.toOption.getD (int j != 0)
private def f64 (j : Json) : Float := (j.getNum?.toOption.getD 0).toFloat
private def f32 (j : Json) : Float32 := Float32.ofBits (nat j).toUInt32

private def vec (j : Json) : Vector :=
  let a := arr j
  ⟨f32 a[0]!, f32 a[1]!⟩

private def rect (j : Json) : Int × Int × Int × Int :=
  let a := arr j
  (int a[0]!, int a[1]!, int a[2]!, int a[3]!)

private def readRng (j : Json) : Rng :=
  ⟨(arr (j.getObjValD "table")).map (Int32.ofInt ∘ int), nat (j.getObjValD "index")⟩

private def readPlayer (j : Json) : OriginalGreenSlime.Player :=
  let f := j.getObjValD
  { index := 1, active := flag (f "active"), dead := flag (f "dead"), ghost := flag (f "ghost")
    position := vec (f "position"), width := nat (f "width"), height := nat (f "height")
    aggro := int (f "aggro"), itemAnimation := int (f "itemAnimation") }

private def readSlime (j : Json) : Slime :=
  let f := j.getObjValD
  let ai := arr (f "ai")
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
    frameY := (rect (f "frame")).2.1, frameCounter := (f32 (f "frameCounter")).toFloat }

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

private def bits (f : Float32) : Float × UInt32 := (f.toFloat, f.toBits)

private def compare (a b : Slime) : Except String Unit := do
  expect "position" (bits a.position.x, bits a.position.y) (bits b.position.x, bits b.position.y)
  expect "velocity" (bits a.velocity.x, bits a.velocity.y) (bits b.velocity.x, bits b.velocity.y)
  expect "oldPosition" (bits a.oldPosition.x, bits a.oldPosition.y) (bits b.oldPosition.x, bits b.oldPosition.y)
  expect "oldVelocity" (bits a.oldVelocity.x, bits a.oldVelocity.y) (bits b.oldVelocity.x, bits b.oldVelocity.y)
  expect "size" (a.width, a.height) (b.width, b.height)
  expect "directions" (a.direction, a.directionY, a.oldDirection, a.oldDirectionY)
    (b.direction, b.directionY, b.oldDirection, b.oldDirectionY)
  expect "collisions" (a.collideX, a.collideY, a.stairFall) (b.collideX, b.collideY, b.stairFall)
  expect "tracking" (a.target, a.oldTarget, a.targetRect) (b.target, b.oldTarget, b.targetRect)
  expect "active / timeLeft" (a.active, a.timeLeft, a.despawnEncouraged) (b.active, b.timeLeft, b.despawnEncouraged)
  expect "gfxOffY / stepSpeed" (bits a.gfxOffY, bits a.stepSpeed) (bits b.gfxOffY, bits b.stepSpeed)
  expect "rotation / scale / slots" (bits a.rotation, bits a.scale, bits a.npcSlots)
    (bits b.rotation, bits b.scale, bits b.npcSlots)
  expect "animation" (a.frameY, bits a.frameCounter.toFloat32) (b.frameY, bits b.frameCounter.toFloat32)
  expect "AI slots" (a.ai0.toBits, a.ai1.toBits, a.ai2.toBits, a.ai3.toBits)
    (b.ai0.toBits, b.ai1.toBits, b.ai2.toBits, b.ai3.toBits)
  expect "life / effects" (a.life, a.lifeMax, a.damage, a.defense, a.soundDelay, a.netUpdate, a.justHit, a.aiAction)
    (b.life, b.lifeMax, b.damage, b.defense, b.soundDelay, b.netUpdate, b.justHit, b.aiAction)

private def compareRng (stage : String) (a b : Rng) : Except String Unit :=
  expect s!"Main.rand table and index {stage}" (a.table, a.inext) (b.table, b.inext)

private def succeed (result : Except String α) (label : String) : IO α :=
  IO.ofExcept (result.mapError fun e => IO.userError (label ++ e))


def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected native.json")
  let j ← IO.ofExcept ((Json.parse (← IO.FS.readFile path)).mapError IO.userError)
  let mut count := 0
  let mut jumps := 0
  let mut turns := 0
  let mut regens := 0
  for scenario in arr (j.getObjValD "scenarios") do
    let f := scenario.getObjValD
    let name := (f "name").getStr?.toOption.getD ""
    let gridJson := Json.mkObj [
      ("tiles",f "tiles"), ("width",j.getObjValD "width"), ("height",j.getObjValD "height"),
      ("tileSolid",j.getObjValD "tileSolid"), ("tileSolidTop",j.getObjValD "tileSolidTop"), ("platforms",j.getObjValD "platforms")]
    let world : OriginalGreenSlime.World := {
      grid := readGrid gridJson, worldSurface := f64 (j.getObjValD "worldSurface")
      rockLayer := f64 (j.getObjValD "rockLayer"), dayTime := flag (f "dayTime"), frameCount := 1 }
    let anchor := arr (f "anchor")
    let spawned := OriginalOldSlime.spawn (int anchor[0]!) (int anchor[1]!)
    let mut enemy := { spawned with body := { spawned.body with life := int (f "life") } }
    let mut rng := Rng.seed (int (f "seed"))
    let initialPlayer := readPlayer (f "initialPlayer")
    let mut passed := 0
    for row in arr (f "rows") do
      let tick := nat (row.getObjValD "tick")
      let p := if name == "offscreen" && tick > 100 then { initialPlayer with position := ⟨1600, 1600⟩ } else initialPlayer
      let records := arr (row.getObjValD "updates")
      let before := enemy.body
      let result := OriginalOldSlime.update world #[p] rng enemy
      let step ← succeed result s!"{name} tick {tick}: "
      if records.isEmpty then
        unless !step.enemy.body.active do throw (IO.userError "native inactive but Lean active")
      else
        let cap := records[0]!.getObjValD
        let checked : Except String Unit := do
          expect "combat friendliness" enemy.toCombatNpc.friendly (flag ((cap "before").getObjValD "friendly"))
          compare before (readSlime (cap "before"))
          compareRng "entry" rng (readRng (cap "beforeRng"))
          compare step.enemy.body (readSlime (cap "after"))
          expect "friendlyRegen" step.enemy.friendlyRegen (int ((cap "after").getObjValD "friendlyRegen"))
          expect "immune255" step.enemy.body.immune[255]! (int ((cap "after").getObjValD "immune255"))
          expect "native identity" (685, true, false, false, 2)
            (int ((cap "before").getObjValD "type"), flag ((cap "before").getObjValD "friendly"),
             flag ((cap "before").getObjValD "townNPC"), flag ((cap "before").getObjValD "dontTakeDamage"), int ((cap "before").getObjValD "rarity"))
          for phase in #["afterAIRng","beforeCollisionRng","afterCollisionRng","afterRng"] do
            compareRng phase step.rng (readRng (cap phase))
        succeed checked s!"{name} tick {tick}: "
        if before.velocity.y == 0 && step.enemy.body.velocity.y < 0 then
          jumps := jumps + 1
          if step.enemy.body.direction != before.direction then turns := turns + 1
        if step.enemy.body.life > before.life then regens := regens + 1
        count := count + 1
        passed := passed + 1
      enemy := step.enemy
      rng := step.rng
    IO.println s!"PASS {name}: {passed} independent sequential updates"
  IO.println s!"PASS {count} native Old Shaking Chest updates; {jumps} jumps, {turns} changed directions, {regens} regeneration events; own state and complete RNG carried from declared spawn/seed"
