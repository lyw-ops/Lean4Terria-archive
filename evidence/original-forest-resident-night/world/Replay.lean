import Lean.Data.Json
import Lean4Terria.OriginalSession

open Lean Lean4Terria

private def intField (j : Json) (key : String) : Int :=
  (j.getObjValD key).getInt?.toOption.getD 0

private def arrayField (j : Json) (key : String) : Array Json :=
  (j.getObjValD key).getArr?.toOption.getD #[]

private def integers (array : Array Json) : Array Int :=
  array.map (·.getInt?.toOption.getD 0)

private def clock (j : Json) : OriginalForestClock.Clock :=
  ⟨((j.getObjValD "time").getNum?.toOption.getD 0).toFloat,
   (j.getObjValD "dayTime").getBool?.toOption.getD false,
   (intField j "moonPhase").toNat⟩

private def positionBits (v : OriginalCollision.Vector) : Array Int :=
  #[v.x.toBits.toNat, v.y.toBits.toNat]

private def check [BEq α] [Repr α] (tag : String) (actual expected : α) : IO Unit := do
  unless actual == expected do
    throw <| IO.userError s!"{tag}: Lean {repr actual}, native {repr expected}"

private def compareResident (tag : String) (state : OriginalSession.State) (n : Json) : IO Unit := do
  let slot := (intField n "whoAmI").toNat
  let some actor := state.combat.actors[slot]?.bind OriginalCombat.Actor.resident?
    | throw <| IO.userError s!"{tag} missing slot {slot}"
  check s!"{tag} slot {slot} type" actor.kind.typeId (intField n "type")
  check s!"{tag} slot {slot} position" (positionBits actor.position) (integers (arrayField n "position"))
  check s!"{tag} slot {slot} velocity" (positionBits actor.velocity) (integers (arrayField n "velocity"))
  check s!"{tag} slot {slot} home" actor.homeTile (intField n "homeTileX", intField n "homeTileY")

private def production (initial : OriginalSession.State) (rows : Array Json) : IO Unit := do
  let mut state := initial
  for row in rows do
    let tag := s!"tick {intField row "tick"}"
    let some before := state.forest | throw <| IO.userError "Expected forest"
    check (tag ++ " clock before") before.clock (clock (row.getObjValD "clockBefore"))
    state := state.step {} 0 false none
    let some forest := state.forest | throw <| IO.userError "Expected forest"
    check (tag ++ " clock after") forest.clock (clock (row.getObjValD "clockAfter"))
    let expected := row.getObjValD "npc"
    let rng := state.combat.npcRandom
    check (tag ++ " UpdateNPCs cursor") rng.inext (intField expected "index").toNat
    check (tag ++ " UpdateNPCs table") (rng.table.map Int32.toInt) (integers (arrayField expected "rng"))
    for resident in arrayField row "residents" do
      compareResident tag state resident
    if let some status := forest.stopped then
      throw <| IO.userError s!"{tag}: {status}"
  IO.println s!"{rows.size} production frames matched clock, resident positions/velocity and UpdateNPCs RNG."

def main (args : List String) : IO Unit := do
  let worldPath :: tracePath :: options := args
    | throw <| IO.userError "Usage: lean --run Replay.lean WORLD TRACE [--step]"
  unless options.isEmpty || options == ["--step"] do
    throw <| IO.userError "Expected optional --step"
  let world ← IO.FS.readBinFile worldPath
  let archive ← IO.ofExcept (OriginalWorld.decodeArchive world)
  let native ← IO.ofExcept (Json.parse (← IO.FS.readFile tracePath))
  let expected := clock (native.getObjValD "originalClock")
  let saved ← IO.ofExcept (OriginalForestClock.readSaved world archive.terrain.header)
  check "WLD clock" saved.clock expected
  let loader := UnifiedRandom.seed (intField native "loadSeed").toNat
  let initial ← IO.ofExcept (OriginalSession.startArchive archive loader)
  let initial := { initial with chests := ← IO.ofExcept archive.readChests, signs := ← IO.ofExcept archive.readSigns }
  let some forest := initial.forest | throw <| IO.userError "Expected forest"
  check "startArchive clock" forest.clock expected
  check "startArchive dungeon" initial.terrain.header.dungeon (3519, 200)
  check "startArchive player position" (positionBits initial.player.body.position)
    (integers (arrayField (native.getObjValD "player") "position"))
  check "startArchive town count" forest.townNPCs (intField native "initialTown").toNat
  check "startArchive UpdateNPCs RNG" (initial.combat.npcRandom.table.map Int32.toInt)
    (integers (arrayField native "npcInitial"))
  for resident in arrayField native "load" do
    compareResident "startArchive" initial resident
  let rows := arrayField native "frames"
  unless !rows.isEmpty do throw <| IO.userError "Expected native frames"
  let mut current := forest.clock
  for row in rows do
    let tag := s!"tick {intField row "tick"}"
    check (tag ++ " native clock before NPCs") current (clock (row.getObjValD "clockBefore"))
    current := (OriginalForestClock.advance current).1
    check (tag ++ " native clock after UpdateTime") current (clock (row.getObjValD "clockAfter"))
  IO.println s!"startArchive matched saved clock, player, both residents and initial UpdateNPCs RNG. Matched {rows.size} clock steps."
  if !options.isEmpty then
    production initial rows
