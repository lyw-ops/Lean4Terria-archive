import Lean.Data.Json
import Lean4Terria.OriginalCursedSkull
import Lean4Terria.OriginalTileRules


open Lean Lean4Terria
open OriginalCursedSkull (Enemy Step)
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
  { body :=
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

private def replayBirths (births : Array Json) : Except String Unit := do
  for birth in births do
    let f := birth.getObjValD
    let netId := int (f "netID")
    let some n := OriginalCursedSkull.spawn netId (int (f "x")) (int (f "y"))
      | throw s!"missing defaults for netID {netId}"
    let b := n.body
    expect "type and netID" (n.npcType, n.npcType) (int (f "type"), netId)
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
    expect "birth flags and lifetime" (b.active, true, true, b.netUpdate, b.alpha, b.timeLeft)
      (flag (f "active"), flag (f "noGravity"), flag (f "noTileCollide"), flag (f "netUpdate"), nat (f "alpha"), int (f "timeLeft"))

private def runFrame (world : OriginalGreenSlime.World) (p : OriginalGreenSlime.Player) (n : Enemy)
    (cap : Json) : Except String Step := do
  let f := cap.getObjValD
  let before := readRng (f "beforeRng")
  let result ← OriginalCursedSkull.update world #[p] ⟨before.1, before.2⟩ n
  expect "UpdateNPCs entry RNG" before (readRng (f "beforeAIRng"))
  for stage in #["afterAIRng", "afterRng"] do
    expect s!"full RNG at {stage}" result.random.state (readRng (f stage))
  compare result.enemy (readEnemy (f "after"))
  return result

private def succeed (result : Except String α) (label : String) : IO α :=
  IO.ofExcept (result.mapError fun e => IO.userError (label ++ e))

private def replaySpawnPhases (parsed : Json) : Except String Nat := do
  let phases := arr (parsed.getObjValD "spawnPhases")
  if phases.isEmpty then return 0
  let (table, index) := readRng (phases[0]!.getObjValD "before")
  let mut stream : UnifiedRandom := ⟨table, index⟩
  let mut count := 0
  for phase in phases do
    let f := phase.getObjValD
    let label := s!"spawn tick {nat (f "tick")}: "
    expect (label ++ "continuous RNG entry") stream.state (readRng (f "before"))
    for draw in arr (f "draws") do
      let values := arr draw
      let (value, next) := stream.next (int values[0]!) (int values[1]!)
      expect (label ++ "bounded RNG value") value (int values[2]!)
      stream := next
      count := count + 1
    expect (label ++ "full RNG exit") stream.state (readRng (f "after"))
  return count

private def replay (path : String) : IO Unit := do
  let parsed ← succeed (Json.parse (← IO.FS.readFile path)) path
  if let .ok births := parsed.getArr? then
    succeed (replayBirths births) "NPC.NewNPC defaults: "
    IO.println s!"PASS {births.size} NPC.NewNPC defaults"
    return
  let geometry := parsed.getObjValD "geometry"
  let geo := geometry.getObjValD
  let world : OriginalGreenSlime.World := {
    grid := readGrid geometry, worldSurface := f64 (geo "surface"), rockLayer := f64 (geo "rock") }
  let rows := arr (parsed.getObjValD "rows")
  if rows.isEmpty then throw (IO.userError s!"no Cursed Skull updates in {path}")
  let mut slots : Std.HashMap Nat Enemy := {}
  if str (parsed.getObjValD "scenario") == "controlled" then
    let file := (System.FilePath.mk path).parent.getD "." / "births.json"
    let births ← succeed (Json.parse (← IO.FS.readFile file)) path
    for birth in arr births do
      let f := birth.getObjValD
      let some enemy := OriginalCursedSkull.spawn (int (f "netID")) (int (f "x")) (int (f "y"))
        | throw (IO.userError "unsupported controlled NPC")
      slots := slots.insert (nat (f "slot")) enemy
  let mut count := 0
  let mut born := 0
  let mut solid := 0
  let mut despawned := 0
  let mut lunging := 0
  let mut turns := 0
  let spawnDrawCount ← succeed (replaySpawnPhases parsed) path
  for row in rows do
    let f := row.getObjValD
    let p := readPlayer (f "player")
    let tick := nat (f "tick")
    let order := (arr (f "npcs")).map fun cap => nat ((cap.getObjValD "before").getObjValD "whoAmI")
    succeed (expect "ascending native NPC slots" order (order.qsort (· < ·))) s!"{path}, tick {tick}: "
    for birth in arr (f "spawns") do
      let b := birth.getObjValD
      if int (b "netId") != 34 then continue
      unless flag (f "zoneDungeon") do throw (IO.userError s!"birth outside dungeon at {tick}")
      let some enemy := OriginalCursedSkull.spawn 34 (int (b "x")) (int (b "y"))
        | throw (IO.userError "missing Cursed Skull defaults")
      slots := slots.insert (nat (b "slot")) enemy
      born := born + 1
    for cap in arr (f "npcs") do
      let before := cap.getObjValD "before"
      let slot := nat (before.getObjValD "whoAmI")
      let native := readEnemy before
      let label := s!"{path}, tick {tick}, slot {slot}: "
      let some enemy := slots[slot]? | throw (IO.userError (label ++ "missing birth"))
      succeed (compare enemy native) label
      let result ← succeed (runFrame world p enemy cap) label
      slots := slots.insert slot result.enemy
      count := count + 1
      if !result.enemy.body.active then despawned := despawned + 1
      if enemy.body.ai1 ≥ 600 then lunging := lunging + 1
      if enemy.body.spriteDirection != result.enemy.body.spriteDirection then turns := turns + 1
      let center := result.enemy.body.center
      let tile := world.grid.tileAt (OriginalCollision.tileIndex center.x).toNat
        (OriginalCollision.tileIndex center.y).toNat
      if !tile.actuated && tile.id.any (fun id => (world.grid.rules id).solid) then solid := solid + 1
  IO.println s!"PASS seed {nat (parsed.getObjValD "seed")} {born} natural births, {count} sequential updates, {solid} centers in solid tiles, {lunging} accelerated updates, {turns} sprite turns, {despawned} despawns, {spawnDrawCount} native spawn draws"

def main (args : List String) : IO Unit := do
  if args.isEmpty then throw (IO.userError "expected native JSON files")
  for path in args do replay path
