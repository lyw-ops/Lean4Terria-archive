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
  if a.isEmpty then return #[]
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


private def gridWith (source tiles : Json) : Grid :=
  let obj : Json := Json.mkObj [
    ("width", source.getObjValD "width"), ("height", source.getObjValD "height"),
    ("tileSolid", source.getObjValD "tileSolid"), ("tileSolidTop", source.getObjValD "tileSolidTop"),
    ("platforms", source.getObjValD "platforms"), ("tiles", tiles)]
  readGrid obj

private def checkTiles (grid : Grid) (tiles : Json) : Except String Unit := do
  for tile in arr tiles do
    let a := arr tile
    let x := nat a[0]!
    let y := nat a[1]!
    let actual := grid.tileAt x y
    let expected := (gridWith (Json.mkObj []) (Json.arr #[tile])).tileAt x y
    expect s!"tile {x},{y} flags" { actual with frame := none } { expected with frame := none }
    -- Full blocks' frame-number cache is not present in OriginalWorld.Tile.
    -- Their visual reframing belongs to the caller's existing frame cache.
    if actual.id == some 10 || actual.id == some 11 then
      expect s!"door tile {x},{y} frame" actual.frame expected.frame

private def checkSound (sound : OriginalDoor.Sound) : Array Int :=
  #[sound.typeId, sound.x, sound.y, sound.style, 1065353216, 0]

private def sounds (events : Json) : Array (Array Int) :=
  (arr events).filterMap fun event =>
    let a := (arr event).map int
    if a[0]! == -460030 && a[1]! != 14 then some (a.extract 1 a.size) else none

private def replay (path : String) : IO Unit := do
  let j ← IO.ofExcept ((Json.parse (← IO.FS.readFile path)).mapError IO.userError)
  let mut opened := 0
  let mut failed := 0
  let mut boundaries := 0
  for (test, index) in (arr (j.getObjValD "opening")).zipIdx do
    let f := test.getObjValD
    let grid := gridWith j (f "before")
    let y := 597 + int (f "row")
    let result := OriginalDoor.openDoor grid 3300 y (int (f "direction"))
    if flag (f "missing") then
      match result with
      | .error _ => boundaries := boundaries + 1
      | .ok _ => throw (IO.userError s!"OpenDoor {index}: malformed door requires unsupported boundary")
    else
      let result ← IO.ofExcept (result.mapError (fun why => IO.userError s!"OpenDoor {index}: {why}"))
      IO.ofExcept ((do
        expect "open result" result.opened (flag (f "opened"))
        expect "sound" (result.sounds.map checkSound) (sounds (f "events"))
        checkTiles (OriginalDoor.applyGrid grid result.tileEdits) (f "after")
      ).mapError (fun why => IO.userError s!"OpenDoor {index}: {why}"))
      if result.opened then opened := opened + 1 else failed := failed + 1
  let mut count := 0
  let mut knocks := 0
  let mut doorEdits := 0
  for (scenario, index) in (arr (j.getObjValD "scenarios")).zipIdx do
    let f := scenario.getObjValD
    let rows := arr (f "rows")
    let netId := int (f "netId")
    let some kind := OriginalAngryBones.variant? netId | throw (IO.userError "unknown netID")
    let direction := int (f "direction")
    let left := if direction == 1 then 52800 - (kind.width : Int) - 5 else 52816 + 5
    let x := left + (kind.width / 2 : Nat)
    let some spawned := OriginalAngryBones.spawn netId x 9600
      | throw (IO.userError "unknown spawn netID")
    let mut enemy := { spawned with body := { spawned.body with
      direction, spriteDirection := direction, target := 1 } }
    let mut rng := Rng.seed (30100 + (index : Int))
    let mut grid := gridWith j (f "tiles")
    let p := readPlayer (f "player")
    for (row, tick) in rows.zipIdx do
      let cap := row.getObjValD "npc"
      let world : OriginalGreenSlime.World := {
        grid, dayTime := false
        worldSurface := f64 (j.getObjValD "surface"), rockLayer := f64 (j.getObjValD "rock") }
      let checked : Except String (OriginalAngryBones.Step × Grid) := do
        compare enemy (readEnemy (cap.getObjValD "before"))
        expect "entry random" rng (readRng (cap.getObjValD "beforeRng"))
        let result ← OriginalAngryBones.update world #[p] rng enemy
        compare result.enemy (readEnemy (cap.getObjValD "after"))
        expect "exit random" result.rng (readRng (cap.getObjValD "afterRng"))
        expect "before-AI random" rng (readRng (cap.getObjValD "beforeAIRng"))
        expect "after-AI random" result.rng (readRng (cap.getObjValD "afterAIRng"))
        let grid := OriginalDoor.applyGrid grid result.tileEdits
        checkTiles grid (row.getObjValD "tiles")
        -- The native UpdateNPC fixture uses dedServ=true; KillTile therefore
        -- suppresses Dig. The desktop result still carries that sound request.
        expect "native OpenDoor sound" ((result.doorSounds.filter (fun (s : OriginalDoor.Sound) => s.typeId != 0)).map checkSound)
          (sounds (row.getObjValD "events"))
        pure (result, grid)
      let (result, nextGrid) ← IO.ofExcept (checked.mapError (fun why =>
        IO.userError s!"scenario {index} netID {enemy.netId} tick {tick+1}: {why}"))
      enemy := result.enemy
      rng := result.rng
      grid := nextGrid
      knocks := knocks + (result.doorSounds.filter (fun (s : OriginalDoor.Sound) => s.typeId == 0)).size
      doorEdits := doorEdits + result.tileEdits.size
      count := count + 1
  IO.println s!"PASS {opened} successful and {failed} blocked/locked OpenDoor calls; {boundaries} explicit malformed-door boundaries; {count} continuous NPC updates, {knocks} knocks, {doorEdits} tile edits"

private def replayKnocks (path : String) : IO Unit := do
  let j ← IO.ofExcept ((Json.parse (← IO.FS.readFile path)).mapError IO.userError)
  let tests := arr (j.getObjValD "tests")
  for (test, index) in tests.zipIdx do
    let f := test.getObjValD
    let style := int (f "style")
    let row := int (f "row")
    let tile : OriginalWorld.Tile := { id := some 10, frame := some ((style / 36) * 54, (style % 36) * 54 + row * 18) }
    let actual := OriginalDoor.failedHitSounds tile 3300 (597 + row)
    IO.ofExcept ((expect s!"client knock {index}" (actual.map checkSound) (sounds (f "events"))).mapError IO.userError)
    IO.ofExcept ((expect "native random unchanged" ((arr (f "mainAndGenRngBefore")).map int) ((arr (f "mainAndGenRngAfter")).map int)).mapError IO.userError)
  IO.println s!"PASS {tests.size} client knock sounds against real KillTile; locked silence and complete random-state stability"

def main (args : List String) : IO Unit := do
  match args with
  | [path] => replay path
  | [path, knocks] => replay path; replayKnocks knocks
  | _ => throw (IO.userError "expected native.json [client-knocks.json]")
