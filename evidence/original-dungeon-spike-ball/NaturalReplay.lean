import Lean.Data.Json
import Lean4Terria.OriginalDungeonSpikeBall
import Lean4Terria.OriginalTileRules

/-! Natural NPC70 actor-contract replay. NPC state is carried from the actual
birth anchor. Each update receives the caller's original entry RNG because the
other NPC slots consume it between calls. This does not claim an independent
whole-Session replay; every actor exit RNG is checked against the original. -/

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
  let [path] := args | throw (IO.userError "expected original Session native.json")
  let j ← IO.ofExcept ((Json.parse (← IO.FS.readFile path)).mapError IO.userError)
  let grid := readGrid (j.getObjValD "geometry")
  let geo := (j.getObjValD "geometry").getObjValD
  let mut prior : Std.HashMap Nat OriginalDungeonSpikeBall.Enemy := {}
  let mut count := 0
  for row in arr (j.getObjValD "rows") do
    let tick := nat (row.getObjValD "tick")
    let player := readPlayer (row.getObjValD "player")
    let world : OriginalGreenSlime.World := {
      grid, worldSurface := f64 (geo "surface"), rockLayer := f64 (geo "rock")
      dayTime := flag ((row.getObjValD "clock").getObjValD "dayTime"), frameCount := 1 }
    for record in arr (row.getObjValD "npcs") do
      let cap := record.getObjValD
      let before := cap "before"
      let slot := nat (before.getObjValD "whoAmI")
      let enemy ← match prior[slot]? with
        | some enemy => pure enemy
        | none => do
          let some spawn := (arr (row.getObjValD "spawns")).find? (fun b => nat (b.getObjValD "slot") == slot)
            | throw (IO.userError "no declared native spawn event")
          unless int (spawn.getObjValD "netId") == 70 do throw (IO.userError "wrong spawn")
          pure (OriginalDungeonSpikeBall.spawn (int (spawn.getObjValD "x")) (int (spawn.getObjValD "y")))
      let actual ← succeed (OriginalDungeonSpikeBall.update world #[player] (readRng (cap "beforeRng")) enemy)
        s!"tick {tick}: "
      let checks : Except String Unit := do
        compare enemy.body (readSlime before)
        compare actual.enemy.body (readSlime (cap "after"))
        expect "friendly regen" (0 : Int) (int ((cap "after").getObjValD "friendlyRegen"))
        compareRng "afterAI" actual.rng (readRng (cap "afterAIRng"))
        compareRng "after" actual.rng (readRng (cap "afterRng"))
      succeed checks s!"tick {tick}: "
      prior := prior.insert slot actual.enemy
      count := count + 1
  IO.println s!"PASS {count} naturally spawned Spike Ball updates: own NPC state from actual spawn anchor; caller-supplied entry RNG reflects other slots, full exit RNG exact"
