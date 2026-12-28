import Lean4Terria.OriginalSession
import Lean4Terria.OriginalWorldExport

open Lean4Terria

def require (test : Bool) (error : String) : IO Unit := do
  if !test then throw (IO.userError error)

def main (args : List String) : IO Unit := do
  let [input, victoryPath, returnedPath] := args | throw (IO.userError "world, victory and returned worlds")
  let original ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile ⟨input⟩)).mapError IO.userError)
  let seed := UnifiedRandom.seed 42
  let loaded ← IO.ofExcept ((OriginalSession.startArchive original seed).mapError IO.userError)
  let some forest := loaded.forest | throw (IO.userError "Missing original forest")
  let header := loaded.terrain.header
  let placed := { loaded with forest := some { forest with
      clock := { forest.clock with dayTime := true, time := 23 }, townSpawnCheckTicks := 7199 } }
  let returned := placed.step {} 0 false none
  let some old := returned.combat.residents.find? (fun n => n.active && n.kind == .oldMan) |
    throw (IO.userError "Daytime census did not restore the Old Man")
  require (old.homeTile == header.dungeon &&
    old.position == ⟨OriginalCollision.single (header.dungeon.1 * 16 - 1),
      OriginalCollision.single (header.dungeon.2 * 16 - 40)⟩) "Old Man respawned away from the dungeon"
  original.exportCopy returned.terrain ⟨returnedPath⟩ (progress := returned.saveProgress)
  let born ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile ⟨returnedPath⟩)).mapError IO.userError)
  let town := (← IO.ofExcept (born.readNpcs.mapError IO.userError)).town
  require (town.map (·.typeId) == #[22,37]) "F5 did not serialize the restored Old Man with the Guide"

  let body : OriginalPlayerCollision.Body := { position := ⟨150,150⟩, velocity := ⟨0,0⟩ }
  let grid : OriginalCollision.Grid := ⟨50,50,fun _ _ => {},fun _ => {}⟩
  let head : OriginalForestOldManCurse.Part := {
    slot := 2, typeId := 35, position := ⟨170,135⟩
    width := 80, height := 102, life := 1, lifeMax := 4400,
    damage := 32, defense := 10, aiStyle := 11, timeLeft := 749, ai0 := 1 }
  let combat := loaded.combat.setActor 2 (.skeletronPart head)
  let loot : OriginalCombat.Loot.Context := { grid := some grid }
  let (used, _, _) := combat.useWeapon OriginalStarterMelee.copperShortsword body 1 true ⟨210,171⟩ grid seed loot
  let hit := (used.advanceProjectile 0 grid body false loot).1
  require (hit.skeletronDefeated && (hit.actors[2]?.any (!·.active))) "Copper shortsword did not mark head defeat"
  let victory := { loaded with combat := hit }
  original.exportCopy victory.terrain ⟨victoryPath⟩ (progress := victory.saveProgress)
  let reloaded ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile ⟨victoryPath⟩)).mapError IO.userError)
  require reloaded.terrain.header.downedSkeletron "F5 lost the defeated boss header flag"
  require ((← IO.ofExcept (reloaded.readNpcs.mapError IO.userError)).town.map (·.typeId) == #[22])
    "A defeated encounter put an Old Man into the export"
  IO.println "Passed ordinary census return, saved NPC insertion, one-HP Copper Shortsword kill and downedBoss3 save."
