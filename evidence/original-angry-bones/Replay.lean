import Lean.Data.Json
import Lean4Terria.OriginalAngryBones
import Lean4Terria.OriginalTileRules


open Lean Lean4Terria
open OriginalGreenSlime (Rng Slime)
open OriginalAngryBones (Enemy Step)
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

private def readRng (j : Json) : Rng :=
  ⟨(arr (j.getObjValD "table")).map (Int32.ofInt ∘ int), nat (j.getObjValD "index")⟩

private def readPlayer (j : Json) : OriginalGreenSlime.Player :=
  let f := j.getObjValD
  { index := 1, active := flag (f "active"), dead := flag (f "dead"), ghost := flag (f "ghost")
    position := vec (f "position"), width := nat (f "width"), height := nat (f "height")
    aggro := int (f "aggro"), itemAnimation := int (f "itemAnimation") }

private def readEnemy (j : Json) : Enemy :=
  let f := j.getObjValD
  let ai := arr (f "ai")
  { netId := int (f "netID"), body :=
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

private def diagnoseCollision (world : OriginalGreenSlime.World) (cap : Json) : IO Unit := do
  let enemy := readEnemy (cap.getObjValD "beforeCollision")
  let n := enemy.body
  let (gravity, _) := OriginalGreenSlime.gravityFor world n
  let fallThrough := n.directionY == 1
  let v := OriginalCollision.walkDownSlope world.grid n.position n.velocity n.width n.height gravity
  let hit := OriginalCollision.tileCollision world.grid n.position v n.width n.height
    { fallThrough, fall2 := fallThrough, hoik := true }
  let move := if hit.hitAbove then { hit.displacement with y := 0.01 } else hit.displacement
  let slope := OriginalCollision.slopeCollision world.grid (n.position + move) move n.width n.height
    (fallThrough || n.stairFall)
  let expected := (readEnemy (cap.getObjValD "afterCollision")).body
  IO.println s!"Collision from {repr n.position} and {repr v}, fallThrough {fallThrough}, stairFall {n.stairFall}"
  IO.println s!"Lean TileCollision {repr hit}, SlopeCollision {repr slope}"
  IO.println s!"Original afterCollision {repr expected.position}, velocity {repr expected.velocity}, collideX {expected.collideX}"

private def compare (actual expected : Enemy) : Except String Unit := do
  let a := actual.body
  let b := expected.body
  expect "netID/type" (actual.netId, actual.npcType) (expected.netId, expected.npcType)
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

private def replayBirths (births : Array Json) : Except String Unit := do
  for birth in births do
    let f := birth.getObjValD
    let netId := int (f "netID")
    let some n := OriginalAngryBones.spawn netId (int (f "x")) (int (f "y"))
      | throw s!"missing defaults for netID {netId}"
    let b := n.body
    expect "type and netID" (n.npcType, n.netId) (int (f "type"), netId)
    let p := vec (f "position")
    expect "birth position" (floats b.position.x, floats b.position.y) (floats p.x, floats p.y)
    expect "birth size" (b.width, b.height) (nat (f "width"), nat (f "height"))
    expect "birth health" (b.life, b.lifeMax) (int (f "life"), int (f "lifeMax"))
    expect "birth damage and defence" (b.damage, b.defDamage, b.defense, b.defDefense)
      (int (f "damage"), int (f "defDamage"), int (f "defense"), int (f "defDefense"))
    expect "birth value, knockback, scale and slots"
      (floats b.value, floats b.knockBackResist, floats b.scale, floats b.npcSlots)
      (floats (f32 (f "value")), floats (f32 (f "knockBackResist")), floats (f32 (f "scale")), floats (f32 (f "npcSlots")))
    expect "birth directions and target" (b.direction, b.directionY, b.spriteDirection, b.target, b.oldTarget)
      (int (f "direction"), int (f "directionY"), int (f "spriteDirection"), int (f "target"), int (f "oldTarget"))
    expect "birth flags and lifetime" (b.active, false, false, b.netUpdate, b.alpha, b.timeLeft)
      (flag (f "active"), flag (f "noGravity"), flag (f "noTileCollide"), flag (f "netUpdate"), nat (f "alpha"), int (f "timeLeft"))

private def runFrame (world : OriginalGreenSlime.World) (p : OriginalGreenSlime.Player) (n : Enemy) (cap : Json) : Except String Step := do
  let f := cap.getObjValD
  let before := readRng (f "beforeRng")
  let result ← OriginalAngryBones.update world #[p] before n
  let bound := 1000
  let (roll, _) := before.next bound
  let nativeRolls := (arr (f "rolls")).map fun j => (arr j).map int
  let sounded := result.rng != before
  let rolls := if sounded then #[#[0, (bound : Int), (roll : Int)]] else #[]
  expect "UpdateNPCs bounded calls" rolls nativeRolls
  expect "UpdateNPCs entry RNG" before (readRng (f "beforeAIRng"))
  for stage in #["afterAIRng", "beforeCollisionRng", "afterCollisionRng", "afterRng"] do
    expect s!"UpdateNPCs full RNG at {stage}" result.rng (readRng (f stage))
  for stage in #["beforeSlopesRng", "afterSlopesRng"] do
    if let .ok snapshot := cap.getObjVal? stage then
      expect s!"UpdateNPCs full RNG at {stage}" result.rng (readRng snapshot)
  let effect := if sounded && roll == 0 then some n.body.position else none
  expect "ambient sound request" result.ambientSound effect
  compare result.enemy (readEnemy (f "after"))
  return result

private def replay (path : String) (diagnose : Bool) : IO (Nat × Nat) := do
  let parsed ← IO.ofExcept <| (Json.parse (← IO.FS.readFile path)).mapError IO.userError
  if let .ok births := parsed.getArr? then
    IO.ofExcept ((replayBirths births).mapError IO.userError)
    IO.println s!"PASS {births.size} NPC.NewNPC defaults"
    return (0, 0)
  let geo := (parsed.getObjValD "geometry").getObjValD
  let world : OriginalGreenSlime.World :=
    { grid := readGrid (parsed.getObjValD "geometry"), dayTime := false,
      worldSurface := f64 (geo "surface"), rockLayer := f64 (geo "rock") }
  let rows := arr (parsed.getObjValD "rows")
  let mode := str (parsed.getObjValD "scenario")
  let playerTile := (arr (parsed.getObjValD "playerTile")).map int
  let scenario := s!"{mode} seed {nat (parsed.getObjValD "seed")} at {repr playerTile}"
  let total := rows.foldl (fun count r => count + (arr (r.getObjValD "npcs")).size) 0
  if total == 0 then throw (IO.userError s!"{scenario}: no Angry Bones trace")
  let mut prior : Std.HashMap Nat Enemy := {}
  let mut passed := 0
  let mut effects := 0
  for row in rows do
    let f := row.getObjValD
    let p := readPlayer (f "player")
    let clock := (f "clock").getObjValD
    let tick := nat (f "tick")
    for cap in arr (f "npcs") do
      let before := cap.getObjValD "before"
      let native := readEnemy before
      let slot := nat (before.getObjValD "whoAmI")
      let result := do
        let spawned := (arr (f "spawns")).find? fun (b : Json) => nat (b.getObjValD "slot") == slot
        let n ← if let some created := spawned then do
          let birth := created.getObjValD
          expect "native Spawner netID" (int (birth "netId")) native.netId
          expect "original dungeon zone at spawn" (flag (f "zoneDungeon")) true
          let some n := OriginalAngryBones.spawn (int (birth "netId")) (int (birth "x")) (int (birth "y"))
            | throw s!"missing defaults for netID {native.netId}"
          pure n
        else if let some past := prior[slot]? then pure past else do
          if mode == "natural" then throw "missing original Spawner birth record"
          let b := native.body
          let x := (b.position.x + OriginalCollision.single b.width / 2).toInt32.toInt
          let y := (b.position.y + OriginalCollision.single b.height).toInt32.toInt
          let some n := OriginalAngryBones.spawn native.netId x y
            | throw s!"missing defaults for netID {native.netId}"
          pure n
        expect "native NPC type" n.npcType (int (before.getObjValD "type"))
        compare n native
        runFrame { world with dayTime := flag (clock "dayTime"), slimeRain := flag (clock "slimeRain") } p n cap
      match result with
      | .ok next =>
        prior := prior.insert slot next.enemy
        passed := passed + 1
        if next.ambientSound.isSome then effects := effects + 1
      | .error why =>
        if diagnose then diagnoseCollision world cap
        IO.println s!"PARTIAL {scenario} {passed}/{total} updates; first difference tick {tick}, slot {slot}, netID {native.netId}: {why}"
        return (passed, total)
  IO.println s!"PASS {scenario} {passed}/{total} updates, {effects} effect requests"
  return (passed, total)

def main (args : List String) : IO Unit := do
  let diagnose := args.contains "--diagnose"
  let paths := args.filter (· != "--diagnose")
  if paths.isEmpty then throw (IO.userError "pass one or more native.json captures")
  let mut passed := 0
  let mut total := 0
  for path in paths do
    let (ok, count) ← replay path diagnose
    passed := passed + ok
    total := total + count
  IO.println s!"Total {passed}/{total} sequential updates"
  unless passed == total do throw (IO.userError "native replay differed")
