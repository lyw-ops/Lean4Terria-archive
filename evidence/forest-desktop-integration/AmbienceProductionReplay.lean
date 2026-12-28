import Lean.Data.Json
import Lean4Terria.OriginalSession

open Lean Lean4Terria

private def get (j : Json) (key : String) := j.getObjValD key
private def array (j : Json) := j.getArr?.toOption.getD #[]
private def int (j : Json) := j.getInt?.toOption.getD 0
private def nat (j : Json) := (int j).toNat
private def guidHashOf (j : Json) := Int32.ofInt (int (get j "hash"))

private def check [BEq α] [Repr α] (tag : String) (actual expected : α) : IO Unit := do
  unless actual == expected do throw (IO.userError s!"{tag}: Lean {repr actual}, native {repr expected}")

private def checkRng (tag : String) (random : UnifiedRandom) (j : Json) : IO Unit := do
  let (table, index) := random.state
  check (tag ++ " cursor") index (nat (get j "index"))
  check (tag ++ " table") (table.map Int32.toInt) ((array (get j "table")).map int)

def main (args : List String) : IO Unit := do
  let [worldPath, tracePath] := args | throw (IO.userError "Expected world and native trace")
  let archive ← IO.ofExcept (OriginalWorld.decodeArchive (← IO.FS.readBinFile worldPath))
  let trace ← IO.ofExcept (Json.parse (← IO.FS.readFile tracePath))
  let loaderRandom := UnifiedRandom.seed (int (get trace "loadSeed"))
  let mut state ← IO.ofExcept (OriginalSession.startArchive archive loaderRandom (some (guidHashOf (get trace "loadHash"))))
  let some initial := state.forest.bind (·.weather) | throw (IO.userError "Missing production weather")
  check "loaded ambience counter" initial.ambience.updatesUntilNextAttempt (int (get trace "initialCountdown"))
  check "loaded NPCs" (state.combat.residents.map (·.kind.typeId)) #[37, 22]
  checkRng "loaded outer RNG" initial.random (get trace "initialOuter")
  let mut packets := 0
  let rows := array (get trace "frames")
  for (row, index) in rows.zipIdx do
    let tag := s!"tick {index + 1}"
    let reset := get row "windHash"
    let wind := if reset == Json.null then none else some (guidHashOf reset)
    check (tag ++ " reset requested") (state.forest.any (·.needsWindHash)) wind.isSome
    state := state.step {} 0 false none (windGuidHash := wind)
    -- The native host grants temporary immunity between the player and NPC phases.
    state := { state with health := { state.health with immune := true, immuneTime := 60 } }
    let some forest := state.forest | throw (IO.userError "Missing forest frame")
    let some runtime := forest.weather | throw (IO.userError "Missing weather frame")
    check (tag ++ " weather boundary") forest.weatherBoundary none
    check (tag ++ " ambience timer") runtime.ambience.updatesUntilNextAttempt (int (get row "countdown"))
    check (tag ++ " wind and weather counters") (runtime.dry.windCounter, runtime.dry.weatherCounter)
      (int (get row "windCounter"), int (get row "weatherCounter"))
    check (tag ++ " wind IEEE bits") (runtime.dry.windTarget.toBits, runtime.dry.windCurrent.toBits)
      ((nat (get row "windTarget")).toUInt32, (nat (get row "windCurrent")).toUInt32)
    let expected := array (get row "packets")
    let actual := runtime.skySpawn.toArray
    check (tag ++ " ambience request count") actual.size expected.size
    for (packet, n) in actual.zip expected do
      -- The probe reserves slot 0 and runs its sole local player in slot 1.
      check (tag ++ " local player, sky entity type and seed") (packet.playerSlot + 1, packet.kind.toNat, packet.seed)
        (nat (get n "player"), nat (get n "kind"), int (get n "seed"))
      IO.println s!"{tag} sky entity {packet.kind}, seed {packet.seed} matched the native packet."
      packets := packets + 1
    checkRng (tag ++ " shared outer RNG after ambience and weather") runtime.random (get row "outerRng")
  check "at least one native timer expiry" (decide (packets > 0)) true
  IO.println s!"{rows.size} production ambience/weather frames matched native counters, wind, packet payloads and full outer stream."
