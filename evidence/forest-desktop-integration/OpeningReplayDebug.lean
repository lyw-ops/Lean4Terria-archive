import Lean.Data.Json
import Lean4Terria.OriginalSession

open Lean Lean4Terria OriginalForestGuide
open OriginalCollision (Grid Vector)
open OriginalWorld (Tile)

private def field (j : Json) (key : String) := j.getObjValD key
private def int (j : Json) := j.getInt?.toOption.getD 0
private def nat (j : Json) := (int j).toNat
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def str (j : Json) := j.getStr?.toOption.getD ""
private def flag (j : Json) := j.getBool?.toOption.getD false
private def bits (j : Json) : UInt32 := (nat j).toUInt32
private def vec (j : Json) : Vector :=
  let v := arr j
  ⟨Float32.ofBits (bits v[0]!), Float32.ofBits (bits v[1]!)⟩
private def vecBits (v : Vector) := (v.x.toBits, v.y.toBits)

private def check [BEq α] [Repr α] (path : String) (actual expected : α) : IO Unit :=
  unless actual == expected do
    throw (IO.userError s!"{path}: Lean {repr actual}, native {repr expected}")

private def nativeSamples (table : Array Int) (index : Nat) : Array Int := Id.run do
  let mut table := table
  let mut samples := #[]
  for i in [:55] do
    let x := (index + i) % 55 + 1
    let y := (x + 20) % 55 + 1
    let sample := table[x]! - table[y]!
    let sample := if sample == 2147483647 then sample - 1
      else if sample < 0 then sample + 2147483647 else sample
    table := table.set! x sample
    samples := samples.push sample
  return samples

private def samples (random : UnifiedRandom) : Array Int := Id.run do
  let mut random := random
  let mut values := #[]
  for _ in [:55] do
    let (value, next) := random.nextInt
    random := next
    values := values.push value
  return values

private def residentMatch (tag : String) (slot : Nat) (n : Resident) (r : Json) : IO Unit := do
  let f := field r
  check (tag ++ " slot") slot (nat (f "whoAmI"))
  check (tag ++ " type/netID") (n.kind.typeId, n.kind.typeId) (int (f "type"), int (f "netID"))
  check (tag ++ " active/town/friendly") (n.active, true, true)
    (flag (f "active"), flag (f "townNPC"), flag (f "friendly"))
  check (tag ++ " home") (n.homeTile, n.homeless, n.homelessDespawn)
    ((int (f "homeTileX"), int (f "homeTileY")), flag (f "homeless"), flag (f "homelessDespawn"))
  check (tag ++ " target and directions") (n.target, n.direction, n.directionY, n.spriteDirection)
    (int (f "target"), int (f "direction"), int (f "directionY"), int (f "spriteDirection"))
  check (tag ++ " position") (vecBits n.position) (vecBits (vec (f "position")))
  check (tag ++ " velocity") (vecBits n.velocity) (vecBits (vec (f "velocity")))
  check (tag ++ " oldPosition") (vecBits n.oldPosition) (vecBits (vec (f "oldPosition")))
  check (tag ++ " oldVelocity") (vecBits n.oldVelocity) (vecBits (vec (f "oldVelocity")))
  check (tag ++ " body") (n.width, n.height, n.life, n.lifeMax, n.defense, n.damage, n.timeLeft, n.npcSlots.toBits)
    (nat (f "width"), nat (f "height"), int (f "life"), int (f "lifeMax"), int (f "defense"),
      int (f "damage"), int (f "timeLeft"), bits (f "npcSlots"))
  check (tag ++ " collision") (n.collideX, n.collideY, n.wet, n.stairFall)
    (flag (f "collideX"), flag (f "collideY"), flag (f "wet"), flag (f "stairFall"))
  check (tag ++ " ledges") (n.gfxOffY.toBits, n.stepSpeed.toBits)
    (bits (f "gfxOffY"), bits (f "stepSpeed"))
  let frame := nat (f "frameY")
  check (tag ++ " XNB source rectangle") n.textureFrame (0, frame * 56, 40, 56)
  check (tag ++ " animation timer") n.frameCounter.toBits (nat (f "frameCounter")).toUInt64
  let ai := n.activity.aiValue
  check (tag ++ " AI style/state") (7, #[ai.toBits, n.timer.toBits, 0, 0])
    (int (f "aiStyle"), (arr (f "ai")).map bits)
  let stuck := OriginalCollision.single n.stuckTimer
  check (tag ++ " localAI") (#[0, 0, stuck.toBits, n.turnTimer.toBits] : Array UInt32)
    ((arr (f "localAI")).map bits)

private def snailMatch (tag : String) (n : OriginalForestSnail.Snail) (r : Json) : IO Unit := do
  let f := field r
  for (name, value) in
      [("position", n.position), ("velocity", n.velocity),
       ("oldPosition", n.oldPosition), ("oldVelocity", n.oldVelocity)] do
    check (tag ++ " snail " ++ name) (vecBits value) (vecBits (vec (f name)))
  for (name, value) in
      [("scale", n.scale), ("rotation", n.rotation), ("npcSlots", n.npcSlots),
       ("gfxOffY", n.gfxOffY), ("stepSpeed", n.stepSpeed),
       ("ai0", n.ai0), ("ai1", n.ai1), ("ai2", n.ai2), ("ai3", n.ai3),
       ("localAI0", n.localAI0), ("localAI1", n.localAI1), ("localAI2", n.localAI2), ("localAI3", n.localAI3)] do
    check (tag ++ " snail " ++ name) value.toBits (bits (f name))
  for (name, value) in
      [("width", n.width), ("height", n.height), ("life", n.life), ("lifeMax", n.lifeMax),
       ("direction", n.direction), ("directionY", n.directionY), ("spriteDirection", n.spriteDirection),
       ("timeLeft", n.timeLeft), ("target", if n.target == 255 then 255 else n.target + 1),
       ("catchableNPCTempImmunityCounter", n.catchableNPCTempImmunityCounter)] do
    check (tag ++ " snail " ++ name) value (int (f name))
  for (name, value) in
      [("active", n.active), ("friendly", n.friendly), ("wet", n.wet),
       ("collideX", n.collideX), ("collideY", n.collideY), ("noGravity", n.noGravity),
       ("noTileCollide", n.noTileCollide)] do
    check (tag ++ " snail " ++ name) value (flag (f name))
  check (tag ++ " snail frame counter") n.frameCounter.toBits (nat (f "frameCounter")).toUInt64
  check (tag ++ " snail atlas row") n.frameY (20 * int (f "frameY"))

def main (args : List String) : IO Unit := do
  let worldPath :: tracePath :: output :: tail := args
    | throw (IO.userError "Expected world, native opening trace, output, and optional native snail trace")
  let snailTrace ← match tail with
    | [file] => IO.ofExcept (Json.parse (← IO.FS.readFile file))
    | [] => pure Json.null
    | _ => throw (IO.userError "Expected one optional native snail trace")
  let archive ← IO.ofExcept <| OriginalWorld.decodeArchive (← IO.FS.readBinFile worldPath)
  let guide ← IO.ofExcept <| Json.parse (← IO.FS.readFile tracePath)
  let loader := nat (field guide "loadSeed")
  let mut state ← IO.ofExcept <| OriginalSession.startArchive archive (UnifiedRandom.seed loader)
  let some forest := state.forest | throw (IO.userError "Expected active forest")
  check "disk clock" forest.clock.time 13500.0
  check "dungeon entrance from disk" state.terrain.header.dungeon (3519, 200)
  check "saved slots" (state.combat.actors.map (·.typeId)) #[37, 22]
  check "initial town count" forest.townNPCs 1
  check "initial fairy logs" forest.fairyLog true
  check "initial stink bug denominator" forest.critters.stinkBugChance (nat (field guide "stinkBugChance"))
  check "initial butterfly denominator" forest.critters.butterflyChance (nat (field guide "butterflyChance"))
  -- The host's server WorldLoaded hook consumes this draw just after the loader returns.
  let (_, afterHook) := OriginalForestClock.rollAmbienceDelay state.craftRandom
  check "loader Main.rand after ambience hook" (afterHook.state.1.map Int32.toInt)
    ((arr (field guide "loadAfter")).map int)
  let frames := arr (field guide "frames")
  let mut passes := 0
  let mut matchedBunnies := 0
  let mut matchedSnails := 0
  for (row, index) in frames.zipIdx do
    let tag := s!"tick {index + 1}"
    let old := state
    state := state.step {} 0 false none
    if index + 1 == 3877 then
      let mut random : UnifiedRandom := ⟨old.combat.npcRandom.table, old.combat.npcRandom.inext⟩
      let grid := Grid.ofTerrain state.terrain OriginalTileRules.collision
      let nWorld : World := { grid, dungeon := state.terrain.header.dungeon, players := #[] }
      let threats : Array OriginalForestCritter.Other := old.combat.actors.zipIdx.filterMap fun (a, slot) => do
        let s ← a.slime?
        if !s.active then none else
          some { index := slot, type := 1, friendly := false, damage := s.damage,
                 position := s.position, width := s.width, height := s.height }
      for slot in [:2] do
        let n := (old.combat.actors[slot]!.resident?).getD default
        IO.println s!"DEBUG {slot} pos {repr n.position} vy {n.velocity.y} as {repr n.activity}"
        for h in threats do
          IO.println s!"DEBUG LOS to {h.index} {repr h.center}, {OriginalForestCritter.canHit grid n.center h.center}, alt {OriginalStarterMelee.LineOfSight.canHit grid ⟨n.center,0,0⟩ ⟨h.center,0,0⟩}"
        match OriginalForestGuide.step { nWorld with threats } random n with
        | .ok next =>
          IO.println s!"DEBUG {slot} draws {repr next.rolls}"
          random := next.random
        | .error e => IO.println s!"DEBUG {slot} error {repr e}"
    let some forest := state.forest | throw (IO.userError s!"{tag}: forest absent")
    let p := field row "player"
    let spawn := field row "spawn"
    let npc := field row "npc"
    check (tag ++ " position") (vecBits state.player.body.position) (vecBits (vec (field p "position")))
    check (tag ++ " velocity") (vecBits state.player.body.velocity) (vecBits (vec (field p "velocity")))
    check (tag ++ " AFK counter") forest.afkCounter (nat (field p "afkCounter"))
    check (tag ++ " prior nearby NPC count") old.combat.nearbyActiveNPCs (Float32.ofBits (bits (field p "nearbyActiveNPCs")))
    check (tag ++ " towns after scan") forest.townNPCs (nat (field row "townAfterScan"))
    check (tag ++ " clock before/after") ((old.forest.map (·.clock.time)).getD 0, forest.clock.time)
      (13500.0 + index.toFloat, 13501.0 + index.toFloat)
    check (tag ++ " UpdateTime RNG table") (forest.timeRandom.state.1.map Int32.toInt)
      ((arr (field row "timeRng")).map int)
    let spawnRand := forest.spawnRandom
    check (tag ++ " spawn RNG cursor/table") (spawnRand.inext, spawnRand.table.map Int32.toInt)
      (nat (field spawn "index"), (arr (field spawn "rng")).map int)
    if let some stop := forest.stopped then
      throw (IO.userError s!"{tag}: {stop}")
    if let some problem := state.combat.npcBoundary then
      throw (IO.userError s!"{tag} NPC phase: {repr problem}")
    let outcome := forest.lastSpawn
    let expected := (arr (field row "spawns")).toList.map fun birth =>
      let birth := arr birth
      let n := (arr (field row "S"))[nat birth[0]!]!
      let p := vec (field n "position")
      let x := p.x + (nat (field n "width")).toFloat32 / 2
      let y := p.y + (nat (field n "height")).toFloat32
      (int birth[1]!, x.toInt32.toInt, y.toInt32.toInt)
    let spawns := match outcome with
      | some (.spawned npcs) => npcs
      | _ => []
    check (tag ++ " spawn and bottom coordinates") spawns expected
    let presence := arr (field row "Npresence")
    if (field row "protection").getArr?.isOk then
      check (tag ++ " protected spawn slots") (state.combat.protectedSlots.extract 0 presence.size)
        ((arr (field row "protection")).map nat)
    for slot in [:presence.size] do
      let native := presence[slot]!
      let actor := state.combat.actors[slot]?.getD .empty
      check (tag ++ s!" slot {slot} active") actor.active (flag (field native "active"))
      if actor.active then
        check (tag ++ s!" slot {slot} type") actor.typeId (int (field native "type"))
        if let some slime := actor.slime? then
          check (tag ++ s!" slot {slot} slime position") (vecBits slime.position) (vecBits (vec (field native "position")))
        if let some bird := actor.bird? then
          check (tag ++ s!" slot {slot} bird position") (vecBits bird.position) (vecBits (vec (field native "position")))
        if let some snail := actor.snail? then
          check (tag ++ s!" slot {slot} snail position") (vecBits snail.position) (vecBits (vec (field native "position")))
          if let .ok more := (field snailTrace (toString (index + 1))).getObjVal? "after" then
            snailMatch tag snail more
            matchedSnails := matchedSnails + 1
    if int (field presence[2]! "type") == 46 then
      let some bunny := state.combat.actors[2]?.bind OriginalCombat.Actor.bunny?
        | throw (IO.userError s!"{tag}: rabbit slot missing")
      let n := field row "bunny"
      let f := field n
      check (tag ++ " bunny position") (vecBits bunny.position) (vecBits (vec (f "position")))
      check (tag ++ " bunny velocity") (vecBits bunny.velocity) (vecBits (vec (f "velocity")))
      check (tag ++ " bunny directions") (bunny.direction, bunny.directionY, bunny.spriteDirection)
        (int (f "direction"), int (f "directionY"), int (f "spriteDirection"))
      check (tag ++ " bunny lifetime and activity") (bunny.timeLeft, bunny.active)
        (int (f "timeLeft"), flag (f "active"))
      check (tag ++ " bunny source row") bunny.frameY (40 * int (f "frameY"))
      check (tag ++ " bunny wet and collision") (bunny.wet, bunny.wetCount, bunny.collideX, bunny.collideY)
        (flag (f "wet"), nat (f "wetCount"), flag (f "collideX"), flag (f "collideY"))
      let ai := [bunny.ai0.toBits, bunny.ai1.toBits, bunny.ai2.toBits, bunny.ai3.toBits]
      check (tag ++ " bunny AI") ai ((arr (f "ai")).toList.map bits)
      if old.combat.actors[2]?.any (·.active) || bunny.active then
        matchedBunnies := matchedBunnies + 1
    if !spawns.isEmpty then IO.println s!"{tag} native new NPCs matched {repr spawns}"
    check (tag ++ " nearby NPC count") state.combat.nearbyActiveNPCs (Float32.ofBits (bits (field row "nearbyAfterNPCs")))
    for i in [:2] do
      let some resident := state.combat.actors[i]?.bind OriginalCombat.Actor.resident?
        | throw (IO.userError s!"{tag} resident {i} missing")
      residentMatch (tag ++ s!" resident {i}") i resident (arr (field row "residents"))[i]!
    let npcRand := state.combat.npcRandom
    check (tag ++ " NPC RNG cursor/table") (npcRand.inext, npcRand.table.map Int32.toInt)
      (nat (field npc "index"), (arr (field npc "rng")).map int)
    passes := passes + 1
  check "continuous frames" passes frames.size
  check "bunny updates including the first birth" (decide (matchedBunnies > 0)) true
  IO.println s!"{passes} frames of the production archive opener matched saved residents, player, clock and all three phase RNG streams, including {matchedBunnies} Bunny updates."
  if snailTrace != Json.null then
    check "snail updates including birth" (decide (matchedSnails > 0)) true
    IO.println s!"{matchedSnails} production Snail updates matched size, movement, rotation, animation, AI and lifetime."
  -- Save an updated clock and the two positions alongside the unchanged world sections.
  let saved ← IO.ofExcept (archive.encode state.terrain (progress := state.saveProgress))
  IO.FS.writeBinFile output saved
  let after ← IO.ofExcept (OriginalWorld.decodeArchive saved)
  check "saved clock" after.terrain.header.time ((state.forest.map (·.clock.time)).getD 0)
  let residents ← IO.ofExcept after.readNpcs
  for (slot, n) in state.saveProgress.residents do
    check "saved resident" residents.town[slot]? (some n)
  IO.println "Lean reloaded the exported clock and both resident positions."
