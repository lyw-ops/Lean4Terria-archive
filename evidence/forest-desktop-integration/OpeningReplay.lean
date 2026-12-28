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

private def nativeClock (j : Json) : OriginalForestClock.Clock :=
  ⟨(field j "time").getNum?.toOption.map (·.toFloat) |>.getD 0,
    flag (field j "dayTime"), nat (field j "moonPhase")⟩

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

private def residentMatch (tag : String) (slot : Nat) (n : Resident) (r : Json)
    (bow : OriginalForestGuideBow.State := {}) : IO Unit := do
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
  let ai := bow.activityValue n
  let ai2 := if bow.active then n.turnTimer else
    if n.activity == .talking then OriginalCollision.single (n.talkTarget + 1) else 0
  check (tag ++ " AI style/state") (7, #[ai.toBits, n.timer.toBits, ai2.toBits, 0])
    (int (f "aiStyle"), (arr (f "ai")).map bits)
  let stuck := OriginalCollision.single n.stuckTimer
  let localTimer := if bow.active then OriginalCollision.single bow.localTimer else n.turnTimer
  check (tag ++ " localAI") (#[0, (OriginalCollision.single bow.cooldown).toBits,
     stuck.toBits, localTimer.toBits] : Array UInt32)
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

private def arrowMatch (tag : String) (arrow : OriginalForestGuideArrow.Arrow) (n : Json) : IO Unit := do
  let f := field n
  check (tag ++ " wood arrow active") arrow.active (flag (f "active"))
  check (tag ++ " wood arrow position") (vecBits arrow.position) (vecBits (vec (f "position")))
  check (tag ++ " wood arrow previous position") (vecBits arrow.oldPosition) (vecBits (vec (f "oldPosition")))
  check (tag ++ " wood arrow velocity") (vecBits arrow.velocity) (vecBits (vec (f "velocity")))
  check (tag ++ " wood arrow rotation/age") (arrow.rotation.toBits, (OriginalCollision.single arrow.age).toBits)
    (bits (f "rotation"), bits (f "age"))
  check (tag ++ " wood arrow direction") (arrow.direction, arrow.oldDirection)
    (int (f "direction"), int (f "oldDirection"))
  check (tag ++ " wood arrow life/penetrate") (arrow.timeLeft, arrow.penetrate)
    (nat (f "timeLeft"), nat (f "penetrate"))
  check (tag ++ " wood arrow owner/damage/knockback/flags")
    (arrow.owner + 1, arrow.damage, arrow.knockback.toBits, true, true)
    (nat (f "owner"), int (f "damage"), bits (f "knockBack"), flag (f "npcProj"), flag (f "noDropItem"))

private def gravestoneMatch (tag : String) (grave : OriginalPlayerDeath.Gravestone) (n : Json) : IO Unit := do
  let f := field n
  check (tag ++ " gravestone active/type") (decide (grave.timeLeft > 0), grave.projectileType.toNat)
    (flag (f "active"), nat (f "type"))
  check (tag ++ " gravestone position") (vecBits grave.position) (vecBits (vec (f "position")))
  check (tag ++ " gravestone velocity") (vecBits grave.velocity) (vecBits (vec (f "velocity")))
  check (tag ++ " gravestone rotation and life") (grave.rotation.toBits, grave.timeLeft, grave.direction)
    (bits (f "rotation"), nat (f "timeLeft"), int (f "direction"))

def main (args : List String) : IO Unit := do
  let worldPath :: tracePath :: output :: tail := args
    | throw (IO.userError "Expected world, native opening trace, output, and optional native snail trace")
  let snailTrace ← match tail with
    | [file] => IO.ofExcept (Json.parse (← IO.FS.readFile file))
    | [] => pure Json.null
    | _ => throw (IO.userError "Expected one optional native snail trace")
  let archive ← IO.ofExcept <| OriginalWorld.decodeArchive (← IO.FS.readBinFile worldPath)
  let guide ← IO.ofExcept <| Json.parse (← IO.FS.readFile tracePath)
  let comparePlayer := (← IO.getEnv "LEAN4TERRIA_COMPARE_PLAYER_RNG") == some "1"
  let loader := nat (field guide "loadSeed")
  let mut state ← IO.ofExcept <| OriginalSession.startArchive archive (UnifiedRandom.seed loader)
  state := { state with chests := ← IO.ofExcept archive.readChests, signs := ← IO.ofExcept archive.readSigns }
  let some forest := state.forest | throw (IO.userError "Expected active forest")
  let phased := (guide.getObjVal? "originalClock").isOk
  if phased then check "disk clock" forest.clock (nativeClock (field guide "originalClock"))
  else check "disk clock" forest.clock.time 13500.0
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
  let mut matchedArrows := 0
  let mut matchedGraves := 0
  for (row, index) in frames.zipIdx do
    let tag := s!"tick {index + 1}"
    let old := state
    state := state.step {} 0 false none
    let some forest := state.forest | throw (IO.userError s!"{tag}: forest absent")
    let p := field row "player"
    let spawn := field row "spawn"
    let npc := field row "npc"
    if comparePlayer then
      if let .ok native := (field row "playerRng").getArr? then
        check (tag ++ " player RNG table") (state.itemRandom.state.1.map Int32.toInt) (native.map int)
    check (tag ++ " position") (vecBits state.player.body.position) (vecBits (vec (field p "position")))
    check (tag ++ " velocity") (vecBits state.player.body.velocity) (vecBits (vec (field p "velocity")))
    if (p.getObjVal? "statLife").isOk then
      check (tag ++ " player health and immunity")
        (state.health.statLife, state.health.immune, state.health.immuneTime, state.health.dead)
        (int (field p "statLife"), flag (field p "immune"), nat (field p "immuneTime"), flag (field p "dead"))
    if (p.getObjVal? "statMana").isOk then
      check (tag ++ " player mana and regeneration")
        (state.health.statMana, state.health.statManaMax, state.health.manaRegen, state.health.manaRegenCount)
        (int (field p "statMana"), int (field p "statManaMax2"), int (field p "manaRegen"), int (field p "manaRegenCount"))
    check (tag ++ " AFK counter") forest.afkCounter (nat (field p "afkCounter"))
    check (tag ++ " prior nearby NPC count") old.combat.nearbyActiveNPCs (Float32.ofBits (bits (field p "nearbyActiveNPCs")))
    check (tag ++ " towns after scan") forest.townNPCs (nat (field row "townAfterScan"))
    if phased then
      let some before := old.forest | throw (IO.userError s!"{tag}: missing starting clock")
      check (tag ++ " clock before and after") (before.clock, forest.clock)
        (nativeClock (field row "clockBefore"), nativeClock (field row "clockAfter"))
    else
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
    let afterProjectiles := arr (field row "projectileNpc")
    if (field row "protection").getArr?.isOk then
      check (tag ++ " protected spawn slots") (state.combat.protectedSlots.extract 0 presence.size)
        ((arr (field row "protection")).map nat)
    for slot in [:presence.size] do
      let native := presence[slot]!
      let afterProjectile := afterProjectiles[slot]?.getD native
      let actor := state.combat.actors[slot]?.getD .empty
      check (tag ++ s!" slot {slot} active") actor.active (flag (field afterProjectile "active"))
      if actor.active then
        check (tag ++ s!" slot {slot} type") actor.typeId (int (field native "type"))
        if let some slime := actor.slime? then
          check (tag ++ s!" slot {slot} slime position") (vecBits slime.position)
            (vecBits (vec (field afterProjectile "position")))
          if slot < afterProjectiles.size then
            check (tag ++ s!" slot {slot} slime hit and velocity") (slime.life, slime.justHit, vecBits slime.velocity)
              (int (field afterProjectile "life"), flag (field afterProjectile "justHit"),
                 vecBits (vec (field afterProjectile "velocity")))
        if let some bird := actor.bird? then
          check (tag ++ s!" slot {slot} bird position") (vecBits bird.position) (vecBits (vec (field native "position")))
        if let some bunny := actor.bunny? then
          check (tag ++ s!" slot {slot} bunny position") (vecBits bunny.position) (vecBits (vec (field native "position")))
        if let some snail := actor.snail? then
          check (tag ++ s!" slot {slot} snail position") (vecBits snail.position) (vecBits (vec (field native "position")))
          if let .ok more := (field snailTrace (toString (index + 1))).getObjVal? "after" then
            snailMatch tag snail more
            matchedSnails := matchedSnails + 1
      else if let some bird := actor.bird? then
        if (field row "playerRng").getArr?.isOk then
          check (tag ++ s!" slot {slot} inactive bird type") actor.typeId (int (field native "type"))
          check (tag ++ s!" slot {slot} inactive bird position")
            (vecBits bird.position) (vecBits (vec (field native "position")))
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
    if let .ok projectileTable := (field row "projectileRng").getArr? then
      check (tag ++ " projectile RNG table") (state.combat.projectileRandom.state.1.map Int32.toInt)
        (projectileTable.map int)
      let projectiles := (field row "projectiles").getArr?.toOption.getD #[field row "arrow"]
      for (projectile, slot) in projectiles.zipIdx do
        let kind := nat (field projectile "type")
        let actual := state.combat.projectiles[slot]?.getD .empty
        let label := tag ++ s!" projectile {slot}"
        check (label ++ " active") actual.active (flag (field projectile "active"))
        if kind == 1 then
          let .guideArrow arrow := actual | throw (IO.userError s!"{label}: wood arrow missing")
          arrowMatch label arrow projectile
          if arrow.active then matchedArrows := matchedArrows + 1
        else if kind == 43 || (201 ≤ kind && kind ≤ 205) || (527 ≤ kind && kind ≤ 531) then
          let .gravestone grave := actual | throw (IO.userError s!"{label}: gravestone missing")
          gravestoneMatch label grave projectile
          if grave.timeLeft > 0 then matchedGraves := matchedGraves + 1
        else if actual.active then throw (IO.userError s!"{label}: unsupported native type {kind}")
    for record in arr (field row "projectileTiles") do
      let args := arr record
      let (x, y) := (nat args[0]!, nat args[1]!)
      let native := int args[2]!
      let tile := state.terrain.tile? x y
      check (tag ++ s!" ground at ({x}, {y})") ((tile.bind (·.id)).map (·.toNat))
        (if native < 0 then none else some native.toNat)
      if native == 85 then
        check (tag ++ s!" gravestone atlas ({x}, {y})") (tile.bind (·.frame)) (some (int args[3]!, int args[4]!))
    for i in [:2] do
      let .townResident resident bow := state.combat.actors[i]?.getD .empty
        | throw (IO.userError s!"{tag} resident {i} missing")
      residentMatch (tag ++ s!" resident {i}") i resident (arr (field row "residents"))[i]! bow
      if i == 1 && index + 1 == 4786 then
        if let .ok bubble := guide.getObjVal? "firstBubble" then
          let some emote := resident.emote | throw (IO.userError s!"{tag}: native Guide emote missing")
          check (tag ++ " Guide emote") (emote.id, emote.timeLeft, emote.duration)
            (nat (field bubble "emote"), nat (field bubble "lifeTime"), nat (field bubble "lifeTimeStart"))
    let npcRand := state.combat.npcRandom
    check (tag ++ " NPC RNG cursor/table") (npcRand.inext, npcRand.table.map Int32.toInt)
      (nat (field npc "index"), (arr (field npc "rng")).map int)
    passes := passes + 1
  check "continuous frames" passes frames.size
  if !phased then check "bunny updates including the first birth" (decide (matchedBunnies > 0)) true
  IO.println s!"{passes} production frames matched saved residents, player, clock and {matchedBunnies} Bunny updates."
  IO.println ("Full RNG tables matched for SpawnNPC, UpdateNPCs and UpdateTime" ++
    (if comparePlayer then ", and for UpdatePlayers where captured." else "."))
  if matchedArrows > 0 then
    IO.println s!"{matchedArrows} active Guide arrow frames matched and all captured UpdateProjectiles tables matched."
  if matchedGraves > 0 then IO.println s!"{matchedGraves} active gravestone frames matched including placement."
  if snailTrace != Json.null then
    check "snail updates including birth" (decide (matchedSnails > 0)) true
    IO.println s!"{matchedSnails} production Snail updates matched size, movement, rotation, animation, AI and lifetime."
  -- Save an updated clock and the two positions alongside the unchanged world sections.
  let signs := if state.signsChanged then some state.signs else none
  let saved ← IO.ofExcept (archive.encode state.terrain (signs := signs) (progress := state.saveProgress))
  IO.FS.writeBinFile output saved
  let after ← IO.ofExcept (OriginalWorld.decodeArchive saved)
  let header := after.terrain.header
  let savedClock : OriginalForestClock.Clock := ⟨header.time, header.dayTime, header.moonPhase⟩
  check "saved clock" (some savedClock) (state.forest.map (·.clock))
  if let some quest := state.saveProgress.anglerQuest then check "saved angler quest" header.anglerQuest quest
  let residents ← IO.ofExcept after.readNpcs
  for (slot, n) in state.saveProgress.residents do
    check "saved resident" residents.town[slot]? (some n)
  if state.signsChanged then
    check "saved signs" (← IO.ofExcept after.readSigns) state.signs
  IO.println "Lean reloaded the exported clock and both resident positions."
