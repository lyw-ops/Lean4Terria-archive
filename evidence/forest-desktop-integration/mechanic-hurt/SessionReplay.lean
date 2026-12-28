import Lean.Data.Json
import Lean4Terria.OriginalSession

/-! Production replay of original bound-Mechanic updates, damage and death.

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
  | .boundMechanic m _ => some m.body.position
  | .oldShakingChest m => some m.body.position
  | .dungeonSpikeBall m => some m.body.position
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
    oldDirection := int (f "oldDirection"), oldDirectionY := int (f "oldDirectionY"), spriteDirection := int (f "spriteDirection")
    -- The host's local player is slot 1 (`Main.myPlayer = 1`); the desktop's is slot 0.
    target := (fun t => if t == 1 then 0 else t) (int (f "target"))
    oldTarget := (fun t => if t == 1 then 0 else t) (int (f "oldTarget"))
    targetRect := (int r[0]!, int r[1]!, int r[2]!, int r[3]!)
    ai0 := ai[0]!, ai1 := ai[1]!, ai2 := ai[2]!, ai3 := ai[3]!
    collideX := flag (f "collideX"), collideY := flag (f "collideY")
    life := int (f "life"), timeLeft := int (f "timeLeft"), aiAction := int (f "aiAction")
    gfxOffY := f32 (f "gfxOffY"), stepSpeed := f32 (f "stepSpeed"), stairFall := flag (f "stairFall")
    frameY := int (arr (f "frame"))[1]!, frameCounter := (f32 (f "frameCounter")).toFloat }

/-- Compare the actual bound Mechanic after its production slot update. Native target 1 maps to local 0. -/
private def compareMechanic (label : String) (h : OriginalDungeonMechanic.HurtBound) (j : Json) : IO Unit := do
  let a := h.bound.body
  let b := readSlime j
  check (label ++ " position") (bits a.position) (bits b.position)
  check (label ++ " velocity") (bits a.velocity) (bits b.velocity)
  check (label ++ " old position/velocity") (bits a.oldPosition, bits a.oldVelocity) (bits b.oldPosition, bits b.oldVelocity)
  check (label ++ " direction/target") (a.direction, a.directionY, a.oldDirection, a.oldDirectionY, a.spriteDirection, a.target, a.oldTarget, a.targetRect)
    (b.direction, b.directionY, b.oldDirection, b.oldDirectionY, b.spriteDirection, b.target, b.oldTarget, b.targetRect)
  check (label ++ " life/timer/action") (a.active, a.life, a.timeLeft, a.aiAction) (b.active, b.life, b.timeLeft, b.aiAction)
  check (label ++ " collision") (a.collideX, a.collideY, a.stairFall, a.gfxOffY.toBits, a.stepSpeed.toBits)
    (b.collideX, b.collideY, b.stairFall, b.gfxOffY.toBits, b.stepSpeed.toBits)
  check (label ++ " AI fields") (a.ai0.toBits,a.ai1.toBits,a.ai2.toBits,a.ai3.toBits)
    (b.ai0.toBits,b.ai1.toBits,b.ai2.toBits,b.ai3.toBits)
  check (label ++ " animation") (a.frameY, a.frameCounter.toFloat32.toBits) (b.frameY, b.frameCounter.toFloat32.toBits)
  check (label ++ " life regeneration and immunity") (h.friendlyRegen, a.immune[255]!)
    (int (field j "friendlyRegen"), int (field j "immune255"))
  check (label ++ " hit/updated flags") (a.justHit, a.netUpdate) (flag (field j "justHit"), flag (field j "netUpdate"))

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
  let scripted := field trace "scripted"
  if scripted != Json.null then
    let grid := OriginalCollision.Grid.ofTerrain state.terrain OriginalTileRules.collision
    let world : OriginalGreenSlime.World := {
      grid, dayTime := state.dayTime
      worldSurface := state.terrain.header.surface, rockLayer := state.terrain.header.rockLayer }
    let x := int (field scripted "x")
    let y := int (field scripted "y")
    let mechanic := OriginalDungeonMechanic.spawn world x y
    let mechanic := { mechanic with body := { mechanic.body with life := int (field scripted "life") } }
    let some bones := OriginalAngryBones.spawn 31 (x + 6) y | throw (IO.userError "fixture bones")
    let combat := state.combat.setActor (nat (field scripted "slot")) (.boundMechanic mechanic)
    let combat := combat.setActor (nat (field scripted "bonesSlot")) (.angryBones bones)
    state := { state with combat }
  let scriptedDoor := field trace "scriptedDoor"
  if scriptedDoor != Json.null then
    let some bones := OriginalAngryBones.spawn 31 (int (field scriptedDoor "x")) (int (field scriptedDoor "y"))
      | throw (IO.userError "door fixture bones")
    state := { state with combat := state.combat.setActor (nat (field scriptedDoor "slot")) (.angryBones bones) }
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
  let mut oldChestUpdates := 0
  let mut spikeBallUpdates := 0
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
    if field p "statMana" != Json.null then
      check (tag ++ " player mana/regen")
        (state.health.statMana,state.health.statManaMax,state.health.manaRegen,state.health.manaRegenCount)
        (int (field p "statMana"),int (field p "statManaMax2"),int (field p "manaRegen"),int (field p "manaRegenCount"))
    if field p "manaHeat" != Json.null then
      check (tag ++ " persistent mana heat")
        (state.manaHeat.heat.toBits,state.manaHeat.latestBonus.toBits,state.manaHeat.latestDuration.toBits)
        ((nat (field p "manaHeat")).toUInt32,(nat (field p "latestManaPotionDamageBonus")).toUInt32,
          (nat (field p "latestManaPotionDuration")).toUInt32)
      check (tag ++ " continuous full Buff types") state.health.buffType ((arr (field p "buffType")).map nat)
      check (tag ++ " continuous full Buff times") state.health.buffTime ((arr (field p "buffTime")).map int)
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
      if int (field after "type") == 70 then
        let some enemy := (state.combat.actors[slot]?.getD .empty).dungeonSpikeBall?
          | throw (IO.userError s!"{tag}: no Spike Ball in slot {slot}")
        compareMechanic s!"{tag} Spike Ball slot {slot}"
          { bound := ⟨enemy.body⟩,friendlyRegen := 0 } after
        spikeBallUpdates := spikeBallUpdates + 1
        continue
      if int (field after "type") == 685 then
        let some enemy := (state.combat.actors[slot]?.getD .empty).oldShakingChest?
          | throw (IO.userError s!"{tag}: no Old Shaking Chest in slot {slot}")
        compareMechanic s!"{tag} Old Shaking Chest slot {slot}"
          { bound := ⟨enemy.body⟩,friendlyRegen := enemy.friendlyRegen } after
        oldChestUpdates := oldChestUpdates + 1
        continue
      let some mechanic := (state.combat.actors[slot]?.getD .empty).boundMechanicState?
        | throw (IO.userError s!"{tag}: no bound Mechanic in slot {slot}")
      compareMechanic s!"{tag} slot {slot}" mechanic after
      if int (field after "life") < int (field (field record "before") "life") then
        let killed := !flag (field after "active")
        let expected : Array OriginalCombat.AngryBonesSound :=
          if killed then #[.hit, .killed] else #[.hit]
        check (tag ++ " Mechanic sound count") state.combat.mechanicSounds.size expected.size
        for i in [:expected.size] do
          check (tag ++ s!" Mechanic sound {i}")
            (match state.combat.mechanicSounds[i]?.getD .hit with | .hit => false | .killed => true)
            (match expected[i]?.getD .hit with | .hit => false | .killed => true)
        check (tag ++ " death fragment requests") state.combat.mechanicGores.size (if killed then 5 else 0)
      slimeUpdates := slimeUpdates + 1
    if field row "items" != Json.null then
      let expected := (arr (field row "items")).map fun j =>
        (nat (field j "slot"), nat (field j "type"), nat (field j "stack"))
      let actual := state.worldItems.zipIdx.filterMap fun (item, slot) => item.map fun item =>
        (slot, item.stack.item.toNat, item.stack.count)
      check (tag ++ " world item slots/type/count") actual expected
    if field row "gores" != Json.null then
      let nativeGores := (arr (field row "gores")).filter fun p => flag (field p "active")
      let actualGores := state.combat.gorePool.particles.zipIdx.filter (fun (p,_) => p.active)
      check (tag ++ " active Gore slots") (actualGores.map (·.2)) (nativeGores.map fun p => nat (field p "slot"))
      for p in nativeGores do
        let slot := nat (field p "slot")
        let actual := state.combat.gorePool.particles[slot]!
        check (tag ++ s!" Gore {slot} position") (bits actual.position) (bits (vec (field p "position")))
        check (tag ++ s!" Gore {slot} velocity") (bits actual.velocity) (bits (vec (field p "velocity")))
        check (tag ++ s!" Gore {slot} type/flags")
          (actual.typeId,actual.sticky,actual.behindTiles,actual.frameCounter)
          (nat (field p "type"),flag (field p "sticky"),flag (field p "behindTiles"),nat (field p "frameCounter"))
        check (tag ++ s!" Gore {slot} lifetime") (actual.alpha,actual.timeLeft)
          (int (field p "alpha"),int (field p "timeLeft"))
        check (tag ++ s!" Gore {slot} rotation/scale/light")
          (actual.rotation.toBits,actual.scale.toBits,actual.light.toBits)
          ((nat (field p "rotation")).toUInt32,(nat (field p "scale")).toUInt32,(nat (field p "light")).toUInt32)
    check (tag ++ " SpawnNPC cursor") forest.spawnRandom.inext (nat (field (field row "spawnRng") "index"))
    check (tag ++ " UpdateNPCs cursor") state.combat.npcRandom.inext (nat (field (field row "phaseAfter") "index"))
    check (tag ++ " UpdatePlayers cursor") state.itemRandom.state.2 (nat (field (field row "playerRng") "index"))
    check (tag ++ " UpdateTime cursor") forest.timeRandom.state.2 (nat (field (field row "timeRng") "index"))
    check (tag ++ " UpdateNPCs stream") (state.combat.npcRandom.table.map Int32.toInt) (table (field row "phaseAfter"))
    check (tag ++ " UpdatePlayers stream") (state.itemRandom.state.1.map Int32.toInt) (table (field row "playerRng"))
    check (tag ++ " UpdateTime stream") (forest.timeRandom.state.1.map Int32.toInt) (table (field row "timeRng"))
  let finalDoors := arr (field trace "finalDoorCells")
  let mut openCells := 0
  for cell in finalDoors do
    let c := arr cell
    let x := nat c[0]!
    let y := nat c[1]!
    let some tile := state.terrain.tile? x y | throw (IO.userError s!"final terrain {x},{y}")
    let id := if flag c[10]! then some (nat c[2]!).toUInt16 else none
    check s!"final door neighborhood {x},{y} active/type" tile.id id
    if id == some 10 || id == some 11 then
      check s!"final door {x},{y} frame" tile.frame (some (int c[8]!, int c[9]!))
    if id == some 11 then openCells := openCells + 1
    let shape : OriginalWorld.TileShape := if flag c[3]! then .halfBlock
      else if nat c[5]! > 0 then .slope (nat c[5]!).toUInt8 else .full
    check s!"final door neighborhood {x},{y} shape/actuation/wall/paint"
      (tile.shape, tile.actuated, tile.wall.toNat, tile.tilePaint.toNat)
      (shape, flag c[4]!, nat c[11]!, nat c[12]!)
    let liquid := tile.liquid.map fun l => (l.amount.toNat, match l.kind with
      | .water => 0 | .lava => 1 | .honey => 2 | .shimmer => 3)
    let expected := if nat c[6]! == 0 then none else some (nat c[6]!, nat c[7]!)
    check s!"final door neighborhood {x},{y} liquid" liquid expected
  IO.println s!"PASS {finalDoors.size} final door-neighborhood tiles ({openCells} open-door cells), including persisted door frames"
  if oldChestUpdates > 0 then IO.println s!"PASS {oldChestUpdates} full Old Shaking Chest slot updates, independent production caller and RNG"
  if spikeBallUpdates > 0 then IO.println s!"PASS {spikeBallUpdates} full Spike Ball slot updates, independent production caller and RNG"
  IO.println s!"PASS {rows.size} production ticks from startArchive/step: births {births}, \
    {slimeUpdates} bound Mechanic updates, {slotChecks} occupied-slot checks, player/spawn/NPC/time streams every tick"
