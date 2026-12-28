import Lean.Data.Json
import Lean4Terria.OriginalSession

open Lean Lean4Terria

private def field (j : Json) (key : String) := j.getObjValD key
private def int (j : Json) := j.getInt?.toOption.getD 0
private def nat (j : Json) := (int j).toNat
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def flag (j : Json) := j.getBool?.toOption.getD false
private def vec (j : Json) : UInt32 × UInt32 := ((nat (arr j)[0]!).toUInt32, (nat (arr j)[1]!).toUInt32)
private def bits (v : OriginalCollision.Vector) := (v.x.toBits, v.y.toBits)
private def check [BEq α] [Repr α] (field : String) (actual expected : α) : IO Unit := do
  unless actual == expected do throw (IO.userError s!"{field}: Lean {repr actual}, native {repr expected}")

def main (args : List String) : IO Unit := do
  let [worldPath, nativePath] := args | throw (IO.userError "Expected .wld and native trace")
  let archive ← IO.ofExcept <| OriginalWorld.decodeArchive (← IO.FS.readBinFile worldPath)
  let loadRandom := UnifiedRandom.seed 20261117
  let mut state ← IO.ofExcept <| OriginalSession.startArchive archive loadRandom
  let trace ← IO.ofExcept <| Json.parse (← IO.FS.readFile nativePath)
  let mut baseline : Option (Nat × Nat × Int × Int) := none
  let mut firstBird : Option (Nat × Nat × Int × Int) := none
  let mut birdFrames := 0
  let mut activeFrames := 0
  let mut passes := 0
  for row in arr trace do
    let frame := nat (field row "frame")
    let tag := s!"seed {archive.terrain.header.seed} tick {frame}"
    let oldNearby := state.combat.nearbyActiveNPCs.toBits
    state := state.step {} 0 false none
    let some forest := state.forest | throw (IO.userError s!"{tag}: forest missing")
    let added := arr (field row "added")
    let actual := forest.lastSpawn
    let spawns := match actual with | some (.spawned group) => group | _ => []
    let expected := added.toList.map fun entry =>
      let native := (arr entry)[1]!
      let netId := int (field native "netID")
      let pos := vec (field native "position")
      let x := Float32.ofBits pos.1 + (nat (field native "width")).toFloat32 / 2
      let y := Float32.ofBits pos.2 + (nat (field native "height")).toFloat32
      (netId, x.toInt32.toInt, y.toInt32.toInt)
    check (tag ++ " position") (bits state.player.body.position) (vec (field row "player"))
    check (tag ++ " spawn") spawns expected
    check (tag ++ " town count") forest.townNPCs (nat (field row "nativeTown"))
    check (tag ++ " AFK") forest.afkCounter (nat (field row "afk"))
    check (tag ++ " spawn RNG") (forest.spawnRandom.inext, forest.spawnRandom.table.map Int32.toInt)
      (nat (field row "cursor"), (arr (field row "rng")).map int)
    if let some problem := forest.stopped then throw (IO.userError s!"{tag}: {problem}")
    if let some problem := state.combat.npcBoundary then throw (IO.userError s!"{tag}: {repr problem}")
    check (tag ++ " active counts") (oldNearby, state.combat.nearbyActiveNPCs.toBits)
      ((nat (field row "beforeNPCs")).toUInt32, (nat (field row "afterNPCs")).toUInt32)
    check (tag ++ " NPC RNG") (state.combat.npcRandom.inext, state.combat.npcRandom.table.map Int32.toInt)
      (nat (field row "npcCursor"), (arr (field row "npcRng")).map int)
    if let [(id, x,y)] := spawns then
      let slot := nat (arr added[0]!)[0]!
      let actor := state.combat.actors[slot]?.getD .empty
      if id == -3 then
        check (tag ++ " new green slime slot") actor.slime?.isSome true
        baseline := baseline.or (some (frame, slot, x, y))
      else if id == 46 then
        check (tag ++ " new bunny slot") (actor.bunny?.map (·.type)) (some 46)
      else
        check (tag ++ " new bird slot") (actor.bird?.map (·.kind.typeId)) (some id)
        firstBird := firstBird.or (some (frame, slot, x, y))
    let natives := arr (field row "actors")
    for (actor, slot) in state.combat.actors.zipIdx do
      let native := natives[slot]!
      check (tag ++ " slot active") actor.active (flag (field native "active"))
      if actor.active then
        check (tag ++ " NPC type") actor.typeId (int (field native "type"))
      if let some slime := actor.slime? then
        activeFrames := activeFrames + 1
        check (tag ++ " green position") (bits slime.position) (vec (field native "position"))
        check (tag ++ " green velocity") (bits slime.velocity) (vec (field native "velocity"))
        check (tag ++ " green life") slime.life (int (field native "life"))
        check (tag ++ " green directions") (slime.direction, slime.directionY)
          (int (field native "direction"), int (field native "directionY"))
        check (tag ++ " green lifetime") slime.timeLeft (int (field native "timeLeft"))
        check (tag ++ " green sprite row") slime.frameY (26 * int (field native "frameY"))
        let ai := [slime.ai0.toBits, slime.ai1.toBits, slime.ai2.toBits, slime.ai3.toBits]
        check (tag ++ " green AI") ai (List.range 4 |>.map fun i => (nat (field native s!"ai{i}")).toUInt32)
      if let some bird := actor.bird? then
        birdFrames := birdFrames + 1
        check (tag ++ " bird position") (bits bird.position) (vec (field native "position"))
        check (tag ++ " bird velocity") (bits bird.velocity) (vec (field native "velocity"))
        check (tag ++ " bird life") bird.life (int (field native "life"))
        check (tag ++ " bird directions") (bird.direction, bird.directionY, bird.spriteDirection)
          (int (field native "direction"), int (field native "directionY"), int (field native "spriteDirection"))
        check (tag ++ " bird collisions") (bird.wet, bird.collideX, bird.collideY)
          (flag (field native "wet"), flag (field native "collideX"), flag (field native "collideY"))
        check (tag ++ " bird rotation") bird.rotation.toBits (nat (field native "rotation")).toUInt32
        check (tag ++ " bird lifetime") bird.timeLeft (int (field native "timeLeft"))
        check (tag ++ " bird row and animation timer") (bird.frameY, bird.frameCounter.toBits)
          (nat (field native "frameY"), (nat (field native "frameCounter")).toUInt64)
        check (tag ++ " bird AI") bird.ai0.toBits (nat (field native "ai0")).toUInt32
      if let some bunny := actor.bunny? then
        check (tag ++ " bunny position") (bits bunny.position) (vec (field native "position"))
        check (tag ++ " bunny velocity") (bits bunny.velocity) (vec (field native "velocity"))
        check (tag ++ " bunny wet and collisions") (bunny.wet, bunny.collideX, bunny.collideY)
          (flag (field native "wet"), flag (field native "collideX"), flag (field native "collideY"))
        check (tag ++ " bunny directions") (bunny.direction, bunny.directionY, bunny.spriteDirection)
          (int (field native "direction"), int (field native "directionY"), int (field native "spriteDirection"))
        check (tag ++ " bunny frame") bunny.frameY (40 * int (field native "frameY"))
        check (tag ++ " bunny lifetime") bunny.timeLeft (int (field native "timeLeft"))
    passes := passes + 1
  let some (frame, slot, x,y) := baseline | throw (IO.userError "No green slime was spawned")
  let some (birdFrame, birdSlot, bx, birdY) := firstBird | throw (IO.userError "No bird was spawned")
  IO.println s!"Seed {archive.terrain.header.seed}: {passes} live production frames and both RNG streams matched. Green Slime slot {slot} at frame {frame} and ({x},{y}), {activeFrames} updates. Bird slot {birdSlot} at frame {birdFrame} and ({bx},{birdY}), {birdFrames} updates."
