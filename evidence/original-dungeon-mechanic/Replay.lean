import Lean4Terria.OriginalDesktopDialogue
import Lean4Terria.OriginalResidentText
import Lean4Terria.OriginalWorldExport
import Lean

open Lean Lean4Terria
open OriginalDesktopDialogue.Talk

private def get [FromJson α] (value : Json) (key : String) : Except String α := value.getObjValAs? α key
private def field (value : Json) (key : String) : Except String Json := value.getObjVal? key
private def need (ok : Bool) (message : String) : Except String Unit := if ok then pure () else throw message

private def vec (value : Json) (key : String) : Except String OriginalCollision.Vector := do
  let bits : Array Nat ← get value key
  return ⟨Float32.ofBits bits[0]!.toUInt32, Float32.ofBits bits[1]!.toUInt32⟩

private def rng (value : Json) : Except String OriginalGreenSlime.Rng := do
  let after ← field value "after"
  let table : Array Nat ← get after "table"
  return ⟨table.map Nat.toInt32, ← get after "index"⟩

private def grid : OriginalCollision.Grid :=
  ⟨360, 290, fun _ y => if y ≥ 151 then { id := some 0 } else {}, fun _ => { solid := true }⟩

private def terrain : OriginalWorld.Terrain :=
  { header := { name := "Dungeon", seed := "42", generatorVersion := 0, id := 0,
                width := 360, height := 290, gameMode := 0, spawnX := 137, spawnY := 151,
                surface := 151, rockLayer := 230, sectionOffsets := #[], downedSkeletron := true }, columns := #[] }

private def world : OriginalGreenSlime.World :=
  { grid, worldSurface := 151, rockLayer := 230 }

private def compareSelections (rows : Array Json) : Except String Nat := do
  let mut mechanics := 0
  for row in rows do
    let seed : Int ← get row "seed"
    let mode : String ← get row "label"
    let label := s!"{mode} selection seed {seed}"
    let y : Int ← get row "y"
    let duplicate : Bool ← get row "duplicate"
    let w : OriginalForestSpawn.World := {
      tile := fun x y => if x < 0 || y < 0 || x ≥ 360 || y ≥ 290 then none
        else some { active := y ≥ 151 }
      maxTilesX := 360, maxTilesY := 290, worldSurface := 151, rockLayer := 230, underworldLayer := 90
      spawnTileX := 137, sWidth := 1920, sHeight := 1200, dayTime := true, time := 1000, windSpeedTarget := 0
      oceanDistance := 250, beachDistance := 380, stinkBugChance := 0, butterflyChance := 0,
      goldCritterChance := 400, fairyLog := false, savedAngler := false, readyToFindBartender := false,
      isThereAWorldSurface := true, expertMode := false, tileSolid := #[], tileSolidTop := #[], wallHouse := #[],
      inheritTypeOfTileBelow := #[], desertWalls := #[], downedSkeletron := ← get row "defeated", savedMechanic := ← get row "saved",
      activeNPCTypes := if duplicate then [123] else [] }
    let p : OriginalForestSpawn.Player := {
      whoAmI := 0, active := true, dead := false, position := (2230.25, 2358.5)
      offFlags := [("ZoneDungeon", true)] }
    let f : OriginalForestSpawn.TileFlags := ⟨false, false, false, false, false, false, false⟩
    let (outcome, trace) := (OriginalForestSpawn.spawnAnNPC w p f 137 y 41 0 false false false false).run.run { rng := .seed seed }
    let expected ← field row "selected"
    let births : Array Json ← get expected "births"
    let expectedRng ← rng expected
    let locations ← births.toList.mapM fun b => do return (← get b "type", ← get b "x", ← get b "y")
    need ((← outcome.mapError reprStr) == .spawned locations && trace.rng.table == expectedRng.table &&
      trace.rng.inext == expectedRng.inext) s!"{label}, expected {repr locations}, got {repr outcome}, draws {trace.draws.size}"
    if locations.any (fun (id, _, _) => id == 123) then mechanics := mechanics + 1
  return mechanics

private def samePose (label : String) (p v : OriginalCollision.Vector) (state : Json) : Except String Unit := do
  let (ep, ev) ← pure (← vec state "position", ← vec state "velocity")
  need (p.x.toBits == ep.x.toBits && p.y.toBits == ep.y.toBits && v.x.toBits == ev.x.toBits && v.y.toBits == ev.y.toBits)
    s!"{label}, pose {repr p} {repr v} vs {repr ep} {repr ev}"

private def compareBound (label : String) (bound : OriginalDungeonMechanic.Bound) (native : Json) : Except String Unit := do
  let b := bound.body
  samePose label b.position b.velocity native
  need (b.width == (← get native "width") && b.height == (← get native "height") &&
        b.life == (← get native "life") && b.active == (← get native "active") &&
        b.direction == (← get native "direction") && b.directionY == (← get native "directionY") &&
        b.spriteDirection == (← get native "spriteDirection") && b.target == (← get native "target") &&
        b.timeLeft == (← get native "timeLeft")) s!"{label}, bound state mismatch {repr b.position}"

private def compareFrame (label : String) (combat : OriginalCombat.State) (row : Json) : Except String Unit := do
  let n := combat.actors[9]!
  let native ← field row "state"
  let expectedRng ← rng (← field row "trace")
  need (combat.npcRandom.table == expectedRng.table && combat.npcRandom.inext == expectedRng.inext) s!"{label}, NPC RNG"
  need (combat.mechanicRescued == (← get row "saved") && n.typeId == (← get native "type") &&
        combat.nearbyActiveNPCs.toBits.toNat == (← get row "nearby")) s!"{label}, type, saved flag or nearby count"
  if let some bound := n.boundMechanic? then
    compareBound label bound native
  else if let some n := n.resident? then
    samePose label n.position n.velocity native
    let home : Array Int ← get row "home"
    let frameY : Nat ← get native "frameY"
    need (n.homeless == (← get row "homeless") && n.name == (← get row "name") &&
        n.homeTile == (home[0]!, home[1]!) && n.direction == (← get native "direction") &&
        n.directionY == (← get native "directionY") && n.spriteDirection == (← get native "spriteDirection") &&
        n.target == (← get native "target") && n.frameRow * 58 == frameY && n.life == (← get native "life") &&
        n.width == (← get native "width") && n.height == (← get native "height") && n.active == (← get native "active"))
        s!"{label}, rescued state diverged, actual {repr n}, frame Y expected {frameY}"
  else throw s!"{label}, no NPC in the original slot"

private def run (doc : Json) : Except String (Nat × Nat × Nat) := do
  let labels : Array Json ← get doc "cases"
  let names : Array String ← get doc "names"
  let mut frames := 0
  let mut rescued := 0
  for fixture in labels do
    let label : String ← get fixture "label"
    let seed : Int ← get fixture "seed"
    let spawn ← field fixture "spawn"
    let births : Array Json ← get spawn "births"
    let born := OriginalDungeonMechanic.spawn world (← get births[0]! "x") (← get births[0]! "y")
    compareBound s!"{label} birth" born (← field births[0]! "state")
    let initial ← field fixture "initial"
    let body := { born.body with position := ← vec initial "position", velocity := ← vec initial "velocity",
                                  life := ← get initial "life", timeLeft := ← get initial "timeLeft" }
    let mut combat := ({ npcRandom := .seed seed, mechanicNames := names } : OriginalCombat.State).setActor 9 (.boundMechanic ⟨body⟩)
    let body : OriginalPlayerCollision.Body := { position := ← vec fixture "playerPosition", velocity := ⟨0, 0⟩ }
    let steps : Array Json ← get fixture "frames"
    for i in [:steps.size] do
      combat := combat.advanceNpcs world body false 0 {}
      compareFrame s!"{label} step {i + 1}" combat steps[i]!
      frames := frames + 1
    let mouse : Array Int ← get fixture "mouse"
    let held : Bool ← get fixture "held"
    let session : OriginalSession.State := { terrain, player := { body }, combat, craftRandom := UnifiedRandom.seed (seed + 201) }
    let chat := hover session { mouse := ⟨mouse[0]!, mouse[1]!, 1, 1⟩, mouseRight := true }
      (player session) { npcChatRelease := !held }
    let native ← field fixture "chat"
    let talkSlot : Int ← get native "talk"
    let expectedRng ← rng (← field fixture "hover")
    need (chat.state.talkNPC == talkSlot && chat.state.npcChatRelease == (← get native "releasing") &&
          chat.effects.hovering.isSome == (← get native "hover") &&
          chat.state.text == (if talkSlot == 9 then .legacy 156 else .none) &&
          chat.rng.table == expectedRng.table && chat.rng.inext == expectedRng.inext) s!"{label}, click diverged"
    combat := combat.advanceNpcs world body false 0 {} (talkNPC := chat.state.talkNPC)
    compareFrame s!"{label} after click" combat (← field fixture "after")
    frames := frames + 1
    if combat.mechanicRescued then rescued := rescued + 1
  return (labels.size, frames, rescued)

def main (args : List String) : IO Unit := do
  let [path, assembly] := args | throw (IO.userError "Expected the mechanic capture and local desktop assembly")
  let doc ← IO.ofExcept ((Json.parse (← IO.FS.readFile path)).mapError IO.userError)
  let (cases, frames, rescued) ← IO.ofExcept ((run doc).mapError IO.userError)
  let data ← IO.ofExcept ((OriginalResidentText.load (← IO.FS.readBinFile ⟨assembly⟩)).mapError (IO.userError ∘ reprStr))
  let result : Except String (Nat × Nat × Nat) := do
    let names : Array String ← get doc "names"
    let loaded := data.order.filterMap fun key => if key.startsWith "MechanicNames." then data.raw? key else none
    need (names == loaded) "Name-pool order differs from the original"
    let selections : Array Json ← get doc "selections"
    return (selections.size, ← compareSelections selections, names.size)
  let (selections, bound, names) ← IO.ofExcept (result.mapError IO.userError)
  IO.println s!"PASS {cases} NPC allocation and mouse cases, {frames} native NPC frames, {rescued} rescues, {selections} selected dungeon spawn attempts ({bound} bound mechanic), and {names} names in native order."
