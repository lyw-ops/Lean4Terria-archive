import Lean.Data.Json
import Lean4Terria.OriginalSession

/-! Production replay of an original natural Dungeon Slime birth.

`OriginalSession.startArchive` loads the same private world file the original host loaded and
`State.step` runs every frame with no input. Only the fixture of `session_capture.py` is applied
before the first step (player tile, zero velocity, `fallStart`, long immunity, one scene scan).
Nothing recorded by the original is written into the runtime: each tick only compares the
production state with the original one. -/

open Lean Lean4Terria
open OriginalCollision (Vector)

private def arr (j : Json) : Array Json := j.getArr?.toOption.getD #[]
private def int (j : Json) : Int := j.getInt?.toOption.getD 0
private def nat (j : Json) : Nat := (int j).toNat
private def flag (j : Json) : Bool := j.getBool?.toOption.getD (int j != 0)
private def f32 (j : Json) : Float32 := Float32.ofBits (nat j).toUInt32
private def field (j : Json) (name : String) : Json := j.getObjValD name

private def vec (j : Json) : Vector :=
  let a := arr j
  ⟨f32 a[0]!, f32 a[1]!⟩

private def bits (v : Vector) : UInt32 × UInt32 := (v.x.toBits, v.y.toBits)

private def check [BEq α] [Repr α] (label : String) (actual expected : α) : IO Unit := do
  unless actual == expected do
    throw (IO.userError s!"{label}: Lean {repr actual}, original {repr expected}")

private def table (j : Json) : Array Int := (arr (field j "table")).map int

private def netId : OriginalCombat.Actor → Int
  | .angryBones enemy => enemy.netId
  | actor => actor.typeId

private def positionOf : OriginalCombat.Actor → Option Vector
  | .angryBones e => some e.body.position
  | .darkCaster e => some e.body.position
  | .cursedSkull e => some e.body.position
  | .dungeonSlime s => some s.position
  | .greenSlime s => some s.position
  | .boundMechanic m => some m.body.position
  | .townResident r _ => some r.position
  | .skeletronPart p => some p.position
  | _ => none

private def readSlime (j : Json) : OriginalGreenSlime.Slime :=
  let f := field j
  let ai := (arr (f "ai")).map f32
  let r := arr (f "targetRect")
  { active := flag (f "active"), position := vec (f "position"), velocity := vec (f "velocity")
    oldPosition := vec (f "oldPosition"), oldVelocity := vec (f "oldVelocity")
    width := nat (f "width"), height := nat (f "height")
    direction := int (f "direction"), directionY := int (f "directionY")
    oldDirection := int (f "oldDirection"), oldDirectionY := int (f "oldDirectionY")
    -- The host's local player is slot 1 (`Main.myPlayer = 1`); the desktop's is slot 0.
    target := (fun t => if t == 1 then 0 else t) (int (f "target"))
    oldTarget := (fun t => if t == 1 then 0 else t) (int (f "oldTarget"))
    targetRect := (int r[0]!, int r[1]!, int r[2]!, int r[3]!)
    ai0 := ai[0]!, ai1 := ai[1]!, ai2 := ai[2]!, ai3 := ai[3]!
    collideX := flag (f "collideX"), collideY := flag (f "collideY")
    life := int (f "life"), timeLeft := int (f "timeLeft"), aiAction := int (f "aiAction")
    gfxOffY := f32 (f "gfxOffY"), stepSpeed := f32 (f "stepSpeed"), stairFall := flag (f "stairFall")
    frameY := int (arr (f "frame"))[1]!, frameCounter := (f32 (f "frameCounter")).toFloat }

/-- The production desktop draws with 34-pixel frames; the dedicated host has frame height 1. -/
private def compareSlime (label : String) (a b : OriginalGreenSlime.Slime) : IO Unit := do
  check (label ++ " position") (bits a.position) (bits b.position)
  check (label ++ " velocity") (bits a.velocity) (bits b.velocity)
  check (label ++ " old position/velocity") (bits a.oldPosition, bits a.oldVelocity) (bits b.oldPosition, bits b.oldVelocity)
  check (label ++ " AI") (a.ai0.toBits, a.ai1.toBits, a.ai2.toBits, a.ai3.toBits) (b.ai0.toBits, b.ai1.toBits, b.ai2.toBits, b.ai3.toBits)
  check (label ++ " direction/target") (a.direction, a.directionY, a.oldDirection, a.oldDirectionY, a.target, a.oldTarget, a.targetRect)
    (b.direction, b.directionY, b.oldDirection, b.oldDirectionY, b.target, b.oldTarget, b.targetRect)
  check (label ++ " collision") (a.collideX, a.collideY, a.stairFall, a.gfxOffY.toBits, a.stepSpeed.toBits)
    (b.collideX, b.collideY, b.stairFall, b.gfxOffY.toBits, b.stepSpeed.toBits)
  check (label ++ " life/timer/action") (a.active, a.life, a.timeLeft, a.aiAction) (b.active, b.life, b.timeLeft, b.aiAction)
  check (label ++ " animation row and counter") (a.frameY / 30, a.frameCounter.toFloat32.toBits)
    (b.frameY, b.frameCounter.toFloat32.toBits)

def main (args : List String) : IO Unit := do
  let [worldPath, tracePath] := args | throw (IO.userError "expected world file and session native.json")
  let archive ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile worldPath)).mapError IO.userError)
  let trace ← IO.ofExcept (Json.parse (← IO.FS.readFile tracePath))
  let mut state ← IO.ofExcept ((OriginalSession.startArchive archive (UnifiedRandom.seed (int (field trace "loadSeed")))).mapError IO.userError)
  -- Fixture: stand the player on the listed dungeon tile with long immunity and rescan the scene.
  let tile := arr (field trace "playerTile")
  let position : Vector := ⟨OriginalCollision.single (int tile[0]! * 16 - 2), OriginalCollision.single (int tile[1]! * 16 - 42)⟩
  let body := { state.player.body with
    position := position, velocity := ⟨0, 0⟩, fallStart := OriginalCollision.tileIndex position.y }
  let health := { state.health with immune := true, immuneTime := nat (field trace "immuneTime") }
  state := { state with player := { state.player with body := body }, health := health }
  let scanned := state.forest.map (fun f => f.scanScene state.terrain state.player.body state.combat)
  state := { state with forest := scanned }
  let some forest := state.forest | throw (IO.userError "no forest phase")
  check "dungeon zone after fixture scan" ((forest.playerFlags.lookup "ZoneDungeon").getD false)
    (flag (field trace "initialZoneDungeon"))
  let start := field trace "start"
  let streams := field start "streams"
  check "start SpawnNPC stream" (forest.spawnRandom.table.map Int32.toInt) (table (field streams "SpawnNPC"))
  check "start UpdateNPCs stream" (state.combat.npcRandom.table.map Int32.toInt) (table (field streams "UpdateNPCs"))
  check "start UpdateTime stream" (forest.timeRandom.state.1.map Int32.toInt) (table (field streams "UpdateTime"))
  let startSlots := arr (field start "slots")
  for i in [:startSlots.size] do
    let n := startSlots[i]!
    let actor := state.combat.actors[i]?.getD .empty
    check s!"start slot {i} active" actor.active (flag (field n "active"))
  let rows := arr (field trace "rows")
  let mut slimeUpdates := 0
  let mut births : Array (Nat × Int × Nat) := #[]
  let mut slotChecks := 0
  for row in rows do
    let tick := nat (field row "tick")
    if tick % 400 == 0 then IO.println s!"checking tick {tick}"
    let tag := s!"tick {tick}"
    let priorNpc := state.combat.npcRandom
    state := state.step {} 0 false none
    let some forest := state.forest | throw (IO.userError s!"{tag}: forest absent")
    if let some why := forest.stopped then throw (IO.userError s!"{tag}: {why}")
    if let some why := state.combat.npcBoundary then throw (IO.userError s!"{tag}: NPC boundary {repr why}")
    let p := field row "player"
    check (tag ++ " player position") (bits state.player.body.position) (bits (vec (field p "position")))
    check (tag ++ " player velocity") (bits state.player.body.velocity) (bits (vec (field p "velocity")))
    check (tag ++ " NPC phase input cursor") priorNpc.inext (nat (field (field row "phaseBefore") "index"))
    check (tag ++ " NPC phase input table") (priorNpc.table.map Int32.toInt) (table (field row "phaseBefore"))
    check (tag ++ " immunity timer") state.health.immuneTime (nat (field p "immuneTime"))
    check (tag ++ " player immunity and life") (state.health.immune, state.health.statLife)
      (flag (field p "immune"), int (field p "statLife"))
    check (tag ++ " AFK counter") forest.afkCounter (nat (field p "afkCounter"))
    check (tag ++ " spawn stream") (forest.spawnRandom.table.map Int32.toInt) (table (field row "spawnRng"))
    let expected := (arr (field row "spawns")).map fun b => (int (field b "netId"), int (field b "x"), int (field b "y"))
    let actual := match forest.lastSpawn with
      | some (.spawned list) => list.toArray
      | _ => #[]
    check (tag ++ " spawn anchors") actual expected
    for b in arr (field row "spawns") do
      let slot := nat (field b "slot")
      let actor := state.combat.actors[slot]?.getD .empty
      check (tag ++ s!" spawn slot {slot} type") (netId actor) (int (field b "netId"))
      births := births.push (tick, int (field b "netId"), slot)
    let slots := arr (field row "slots")
    for i in [:slots.size] do
      let n := slots[i]!
      let actor := state.combat.actors[i]?.getD .empty
      check (tag ++ s!" slot {i} active") actor.active (flag (field n "active"))
      if actor.active then
        check (tag ++ s!" slot {i} netID") (netId actor) (int (field n "netID"))
        if let some position := positionOf actor then
          check (tag ++ s!" slot {i} position") (bits position) (bits (vec (field n "position")))
        slotChecks := slotChecks + 1
    for record in arr (field row "npcs") do
      let after := field record "after"
      let slot := nat (field after "whoAmI")
      let some skull := (state.combat.actors[slot]?.getD .empty).cursedSkull?
        | throw (IO.userError s!"{tag}: no Cursed Skull in slot {slot}")
      compareSlime s!"{tag} slot {slot}" skull.body (readSlime after)
      slimeUpdates := slimeUpdates + 1
    check (tag ++ " SpawnNPC cursor") forest.spawnRandom.inext (nat (field (field row "spawnRng") "index"))
    check (tag ++ " UpdateNPCs cursor") state.combat.npcRandom.inext (nat (field (field row "phaseAfter") "index"))
    check (tag ++ " UpdatePlayers cursor") state.itemRandom.state.2 (nat (field (field row "playerRng") "index"))
    check (tag ++ " UpdateTime cursor") forest.timeRandom.state.2 (nat (field (field row "timeRng") "index"))
    check (tag ++ " UpdateNPCs stream") (state.combat.npcRandom.table.map Int32.toInt) (table (field row "phaseAfter"))
    check (tag ++ " UpdatePlayers stream") (state.itemRandom.state.1.map Int32.toInt) (table (field row "playerRng"))
    check (tag ++ " UpdateTime stream") (forest.timeRandom.state.1.map Int32.toInt) (table (field row "timeRng"))
  IO.println s!"PASS {rows.size} production ticks from startArchive/step: births {births}, \
    {slimeUpdates} Cursed Skull updates, {slotChecks} occupied-slot checks, player/spawn/NPC/time streams every tick"
