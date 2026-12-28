import Lean.Data.Json
import Lean4Terria.OriginalDungeonSlime
import Lean4Terria.OriginalTileRules

/-! Replays captured original NPC 71 updates through `OriginalDungeonSlime.update`.
Each slot starts from the original birth anchor (`Spawner.SpawnNPC` or the scripted
`NPC.NewNPC`) and then carries the Lean state forward. The `Main.rand` table entering each
71 update comes from the capture (other NPC slots draw between them); every update compares
the state, both mid-update tables and the final table. -/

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

structure Counts where
  updates : Nat := 0
  births : Nat := 0
  jumps : Nat := 0
  bigJumps : Nat := 0
  stuckTurns : Nat := 0
  wallFrames : Nat := 0
  landings : Nat := 0
  slopeAdjust : Nat := 0
  stairSteps : Nat := 0
  platformFrames : Nat := 0
  rearmed : Nat := 0
  despawns : Nat := 0
  frameChanges : Nat := 0
  draws : Nat := 0

private def onPlatform (grid : Grid) (n : Slime) : Bool := Id.run do
  if n.velocity.y != 0 then return false
  let y := OriginalCollision.tileIndex (n.position.y + OriginalCollision.single n.height + 1)
  let mut x := OriginalCollision.tileIndex n.position.x
  while x ≤ OriginalCollision.tileIndex (n.position.x + OriginalCollision.single n.width) do
    if x ≥ 0 && y ≥ 0 then
      let tile := grid.tileAt x.toNat y.toNat
      if tile.id.any (fun id => (grid.rules id).platform) then return true
    x := x + 1
  return false

private def replay (path : String) : IO Unit := do
  let parsed ← succeed (Json.parse (← IO.FS.readFile path)) path
  let geometry := parsed.getObjValD "geometry"
  let geo := geometry.getObjValD
  let base : OriginalGreenSlime.World :=
    { grid := readGrid geometry, worldSurface := f64 (geo "surface"), rockLayer := f64 (geo "rock") }
  let rows := arr (parsed.getObjValD "rows")
  if rows.isEmpty then throw (IO.userError s!"no NPC updates in {path}")
  let mut slots : Std.HashMap Nat Slime := {}
  let mut c : Counts := {}
  if let .ok scripted := parsed.getObjVal? "scripted" then
    let f := scripted.getObjValD
    let n := OriginalDungeonSlime.spawn (int (f "x")) (int (f "y"))
    if let .ok birth := parsed.getObjVal? "birth" then
      let b := birth.getObjValD
      let p := vec (b "position")
      succeed (do
        expect "birth type" (OriginalDungeonSlime.typeId, OriginalDungeonSlime.typeId) (int (b "type"), int (b "netID"))
        expect "birth position" (bits n.position.x, bits n.position.y) (bits p.x, bits p.y)
        expect "birth size" (n.width, n.height) (nat (b "width"), nat (b "height"))
        expect "birth stats" (n.life, n.lifeMax, n.damage, n.defDamage, n.defense, n.defDefense, n.alpha, n.timeLeft)
          (int (b "life"), int (b "lifeMax"), int (b "damage"), int (b "defDamage"), int (b "defense"),
           int (b "defDefense"), nat (b "alpha"), int (b "timeLeft"))
        expect "birth floats" (bits n.value, bits n.knockBackResist, bits n.scale, bits n.npcSlots)
          (bits (f32 (b "value")), bits (f32 (b "knockBackResist")), bits (f32 (b "scale")), bits (f32 (b "npcSlots")))
        expect "birth directions" (n.direction, n.directionY, n.spriteDirection, n.target, n.oldTarget)
          (int (b "direction"), int (b "directionY"), int (b "spriteDirection"), int (b "target"), int (b "oldTarget"))
        expect "birth flags" (n.active, false, false, n.netUpdate)
          (flag (b "active"), flag (b "noGravity"), flag (b "noTileCollide"), flag (b "netUpdate"))) "NewNPC(71): "
    slots := slots.insert (nat (f "slot")) n
    c := { c with births := c.births + 1 }
  for row in rows do
    let f := row.getObjValD
    let p := readPlayer (f "player")
    let clock := (f "clock").getObjValD
    let tick := nat (f "tick")
    let world := { base with dayTime := flag (clock "dayTime"), slimeRain := flag (clock "slimeRain") }
    for birth in arr (f "spawns") do
      let b := birth.getObjValD
      if int (b "netId") != OriginalDungeonSlime.typeId then continue
      unless flag (f "zoneDungeon") do throw (IO.userError s!"birth outside dungeon at {tick}")
      slots := slots.insert (nat (b "slot")) (OriginalDungeonSlime.spawn (int (b "x")) (int (b "y")))
      c := { c with births := c.births + 1 }
    for cap in arr (f "npcs") do
      let k := cap.getObjValD
      let native := readSlime (k "before")
      let slot := nat ((k "before").getObjValD "whoAmI")
      let label := s!"{path}, tick {tick}, slot {slot}: "
      let some n := slots[slot]? | throw (IO.userError (label ++ "no birth for this slot"))
      succeed (compare n native) (label ++ "entry state: ")
      let entry := readRng (k "beforeRng")
      let step := OriginalDungeonSlime.update world #[p] entry n
      if let some why := step.unsupported then throw (IO.userError (label ++ "unsupported: " ++ why))
      succeed (compareRng "entering AI" entry (readRng (k "beforeAIRng"))) label
      succeed (compareRng "after AI" step.rng (readRng (k "afterAIRng"))) label
      succeed (compareRng "after update" step.rng (readRng (k "afterRng"))) label
      let after := readSlime (k "after")
      succeed (compare step.slime after) (label ++ "after update: ")
      slots := slots.insert slot step.slime
      let ai := readSlime (k "afterAI")
      let bs := readSlime (k "beforeSlopes")
      let as := readSlime (k "afterSlopes")
      c := { c with
        updates := c.updates + 1
        draws := c.draws + (arr (k "rolls")).size
        jumps := c.jumps + (if ai.velocity.y == -6 && n.velocity.y == 0 then 1 else 0)
        bigJumps := c.bigJumps + (if ai.velocity.y == -8 && n.velocity.y == 0 then 1 else 0)
        stuckTurns := c.stuckTurns + (if ai.ai2 == 200 && n.ai2 != 200 && n.ai2 != 201 then 1 else 0)
        wallFrames := c.wallFrames + (if after.collideX then 1 else 0)
        landings := c.landings + (if n.velocity.y > 0 && after.velocity.y == 0 then 1 else 0)
        slopeAdjust := c.slopeAdjust + (if bs.position != as.position || bs.velocity != as.velocity then 1 else 0)
        stairSteps := c.stairSteps + (if after.gfxOffY != 0 then 1 else 0)
        platformFrames := c.platformFrames + (if onPlatform world.grid after then 1 else 0)
        rearmed := c.rearmed + (if after.timeLeft == 749 then 1 else 0)
        despawns := c.despawns + (if !after.active then 1 else 0)
        frameChanges := c.frameChanges + (if after.frameY != n.frameY then 1 else 0) }
  IO.println s!"PASS {((path.splitOn "/").reverse.drop 1).headD path}: {c.births} births, {c.updates} updates, \
    {c.jumps} small jumps, {c.bigJumps} big jumps, {c.stuckTurns} stuck turns, {c.wallFrames} wall frames, \
    {c.landings} landings, {c.slopeAdjust} slope-stage adjustments, {c.stairSteps} stair steps, \
    {c.platformFrames} frames on platforms, {c.rearmed} on-screen timer refreshes, {c.despawns} despawns, \
    {c.frameChanges} frame changes, {c.draws} slime-update draws"

def main (args : List String) : IO Unit := do
  if args.isEmpty then throw (IO.userError "expected native JSON files")
  for path in args do replay path
