import Lean
import Lean4Terria.OriginalSession
import Lean4Terria.OriginalWorldExport

open Lean Lean4Terria

private def checked {α : Type} (value : Except String α) : IO α :=
  IO.ofExcept (value.mapError IO.userError)

private def camera (state : OriginalSession.State) : OriginalSession.SceneCamera :=
  { position := (state.player.body.position.x - 440, state.player.body.position.y - 330)
    size := (900, 700) }

private def signsJson (signs : Array OriginalWorld.Sign) : Json :=
  .arr (signs.map fun sign => Json.mkObj [
    ("x", toJson sign.x), ("y", toJson sign.y), ("text", toJson sign.text)])

private def save (archive : OriginalWorld.Archive) (character : OriginalPlayerFile.Archive)
    (state : OriginalSession.State) (stem : System.FilePath) : IO Unit := do
  archive.exportCopy state.terrain (stem.addExtension "wld") (some state.chests)
    (if state.signsChanged then some state.signs else none) state.saveProgress
  character.exportCopy state.inventory (stem.addExtension "plr") state.mouseItem state.coinAndAmmo
    state.banks (some state.health) state.equipment state.voice

def main (args : List String) : IO Unit := do
  let [worldPath, plainPath, templatePath, fontDir, outputDir] := args
    | throw (IO.userError "world.wld character.plain templates.json FONT_DIR NEW_OUTPUT_DIR")
  let archive ← checked (OriginalWorld.decodeArchive (← IO.FS.readBinFile worldPath))
  let character ← checked (OriginalPlayerFile.decodePlain (← IO.FS.readBinFile plainPath))
  let chests ← checked archive.readChests
  let signs ← checked archive.readSigns
  unless signs.isEmpty do throw (IO.userError "flat fixture must initially have no sign")
  let templates ← IO.ofExcept (Json.parse (← IO.FS.readFile templatePath))
  let templates ← IO.ofExcept (templates.getArr? >>= fun rows => rows.mapM Json.getStr?)
  let fonts : OriginalCombatText.Fonts := {
    normal := OriginalForestChatLayout.Font.parse "Fonts/Combat_Text"
      (← IO.FS.readFile (System.FilePath.mk fontDir / "Combat_Text.font"))
    critical := OriginalForestChatLayout.Font.parse "Fonts/Combat_Crit"
      (← IO.FS.readFile (System.FilePath.mk fontDir / "Combat_Crit.font")) }
  let entryTime ← OriginalPlayerFile.savedTimeNow
  let initial ← checked (OriginalSession.startWithLiquids archive.terrain (UnifiedRandom.seed 424242))
  let mut state : OriginalSession.State := { initial with
    health := character.enterWorld entryTime, inventory := character.inventory, coinAndAmmo := character.coinAndAmmo
    banks := character.banks, mouseItem := character.mouseItem, chests, signs
    unlockedBiomeTorches := character.unlockedBiomeTorches, usedGalaxyPearl := character.usedGalaxyPearl
    ateArtisanBread := character.ateArtisanBread
    contactDeathText := { playerName := character.name, date := "2026-11-19", templates }
    hurtSound := { initial.hurtSound with pitchRandom := some (UnifiedRandom.seed 424243) } }
  state := (state.withCharacter character.equipment character.voice).addGreenSlime (2104*16+8) (307*16)
  state := state.enterClient (some (camera state))
  let mut deathTick : Nat := 0
  let mut graveTick : Nat := 0
  let mut respawnTick : Nat := 0
  for tick in [1:2001] do
    let view := camera state
    let context : OriginalTileHitEffects.Context := {
      audioSupported := false, cameraCenter := ⟨view.position.1 + 450, view.position.2 + 350⟩ }
    let client : OriginalSession.ClientInput := {
      camera := some view, clockTicks := some (639307116000000000 + tick)
      combatTextFonts := some fonts, tileHitContext := some context }
    let viewport : OriginalForestGuideArrow.Viewport := ⟨⟨view.position.1,view.position.2⟩,900,700⟩
    state := state.stepClient {} client none {} false none none (some viewport)
    state := state.drawLighting (camera state)
    if deathTick == 0 && state.health.deathsPVE > character.health.deathsPVE then deathTick := tick
    if graveTick == 0 && !state.signs.isEmpty then graveTick := tick
    if deathTick > 0 && !state.health.dead then
      respawnTick := tick
      if graveTick > 0 then break
  unless deathTick > 0 && graveTick > 0 && respawnTick > deathTick && state.signsChanged do
    throw (IO.userError s!"death={deathTick} grave={graveTick} respawn={respawnTick} life={state.health.statLife}")
  let destination := System.FilePath.mk outputDir
  save archive character state (destination / "Flat-After")
  let reopenedArchive ← checked (OriginalWorld.decodeArchive (← IO.FS.readBinFile (destination / "Flat-After.wld")))
  let reopenedPlayer ← OriginalPlayerFile.read (destination / "Flat-After.plr")
  let reopenedSigns ← checked reopenedArchive.readSigns
  unless reopenedSigns == state.signs && reopenedPlayer.health.deathsPVE == state.health.deathsPVE do
    throw (IO.userError "headless save/reload mismatch")
  let loaded ← checked (OriginalSession.startWithLiquids reopenedArchive.terrain (UnifiedRandom.seed 424244))
  let reloadTime ← OriginalPlayerFile.savedTimeNow
  let reloaded : OriginalSession.State := { loaded with
    health := reopenedPlayer.enterWorld reloadTime, inventory := reopenedPlayer.inventory
    coinAndAmmo := reopenedPlayer.coinAndAmmo, banks := reopenedPlayer.banks
    mouseItem := reopenedPlayer.mouseItem, signs := reopenedSigns
    chests := (← checked reopenedArchive.readChests)
    unlockedBiomeTorches := reopenedPlayer.unlockedBiomeTorches, usedGalaxyPearl := reopenedPlayer.usedGalaxyPearl
    ateArtisanBread := reopenedPlayer.ateArtisanBread }
  let reloaded := reloaded.withCharacter reopenedPlayer.equipment reopenedPlayer.voice
  save reopenedArchive reopenedPlayer reloaded (destination / "Flat-Reopened")
  let report := Json.mkObj [
    ("deathTick", toJson deathTick), ("graveTick", toJson graveTick), ("respawnTick", toJson respawnTick),
    ("deathsPVE", toJson state.health.deathsPVE), ("life", toJson state.health.statLife),
    ("signs", signsJson state.signs),
    ("scope", toJson "Frozen production state update/save/load; declared controlled audioOff flat fixture. No window, pixels, audio or GUI reopen evidence.")]
  IO.FS.writeFile (destination / "observation.json") report.pretty
  IO.println report.compress
