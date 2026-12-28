import Lean.Data.Json
import Lean4Terria.OriginalCandleInteraction
import Lean4Terria.UnifiedRandom
open Lean Lean4Terria OriginalCandleInteraction
private def a (j : Json) := j.getArr?.toOption.getD #[]
private def n (j : Json) := j.getNat?.toOption.getD 0
private def i (j : Json) := j.getInt?.toOption.getD 0
private def b (j : Json) := j.getBool?.toOption.getD false
private def s (j : Json) := j.getStr?.toOption.getD ""
private def f := Json.getObjValD
private def check [BEq α] [Repr α] (label : String) (x y : α) : IO Unit := do
  unless x == y do throw (IO.userError s!"{label}: reference {repr x}, original {repr y}")
private def nativeState (j : Json) : State := {
  releaseUseTile := b (f j "releaseUseTile"), tileInteractAttempted := b (f j "tileInteractAttempted")
  tileInteractionHappened := b (f j "tileInteractionHappened"), noThrow := i (f j "noThrow")
  cursorItemIconEnabled := b (f j "cursorItemIconEnabled"), cursorItemIconID := i (f j "cursorItemIconID"), cursorItemIconText := s (f j "cursorItemIconText")
  cursorItemIconPush := i (f j "cursorItemIconPush")
  quickGrappleCooldown := i (f j "quickGrappleCooldown"), lockTileInteractionsTimer := i (f j "lockTileInteractionsTimer") }
private def verify (tag : String) (state : State) (tile : Tile) (rng : UnifiedRandom) (j : Json) : IO Unit := do
  check (tag++" all interaction state") state (nativeState j)
  check (tag++" frameX") tile.frameX (i (f j "frameX"))
  check (tag++" no sound requests") (n (f j "sound")) 0
  let random := f j "random"
  check (tag++" RNG cursor") rng.state.2 (n (f random "index"))
  check (tag++" full RNG table") (rng.state.1.map Int32.toInt) ((a (f random "table")).map i)

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected native direct interaction trace")
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let mut scenarios := 0
  let mut frames := 0
  let mut edits := 0
  for trace in a (f data "traces") do
    let name := s (f trace "name")
    let tile : Tile := { active := b (f trace "active"), type := n (f trace "id"), frameX := i (f trace "frame") }
    let points : Array Point := #[⟨256,256⟩,⟨257,256⟩,⟨251,256⟩,⟨250,256⟩,⟨262,256⟩,⟨263,256⟩,
      ⟨256,253⟩,⟨256,252⟩,⟨256,261⟩,⟨256,262⟩]
    let mut tiles := points.map fun p => (p,tile)
    let lookup := fun (tiles : Array (Point × Tile)) (p : Point) =>
      ((tiles.find? (fun pair => pair.1 == p)).map (·.2)).getD {}
    let mut state : State := { cursorItemIconText := s (f trace "iconText"),cursorItemIconPush := i (f trace "iconPush"), releaseUseTile := b (f trace "release"), lockTileInteractionsTimer := i (f trace "lockTimer") }
    let rng := UnifiedRandom.seed 42
    verify (name++" initial") state tile rng (f trace "initial")
    let mut tick := 0
    for row in a (f trace "rows") do
      tick := tick + 1
      let tag := s!"{name} tick {tick}"
      let input := f row "input"
      let actual : Point := ⟨i (f input "X"),i (f input "Y")⟩
      let smart : Point := ⟨i (f input "SmartX"),i (f input "SmartY")⟩
      let target := if b (f input "Smart") && i (f input "SmartNPC") == -1 && i (f input "SmartProj") == -1
        then smart else actual
      verify (tag++" before") state (lookup tiles target) rng (f row "before")
      let inputs : Input := {
        body := { position := ⟨4096,4096⟩, velocity := ⟨0,0⟩, fallStart := 256 }
        tileTarget := actual, tileAt := fun p => some (lookup tiles p)
        controlUseTile := b (f input "Press"), localPlayer := b (f input "Local"), netMode := i (f input "Net")
        mapFullscreen := b (f input "Map"), bestiaryOpen := b (f input "Bestiary"), paused := b (f input "Paused")
        usingGamepad := b (f input "Gamepad"), hoveringOverNPC := b (f input "HoverNPC")
        smartInteractShowingGenuine := b (f input "Smart"), smartInteractNPC := i (f input "SmartNPC")
        smartInteractProj := i (f input "SmartProj"), smartInteractTile := smart
        currentNPCShowingChatBubble := i (f input "Bubble"), talkNPC := i (f input "Talk")
        npcChatRelease := b (f input "ChatRelease"), hasInteractableObjectThatIsNotATile := b (f input "Other")
        wiresUIOpen := b (f input "Wires"), ownedProjectile651 := i (f input "Owned") }
      let result := look state inputs
      state := result.state
      if let some edit := result.edit then
        tiles := tiles.map fun pair => if pair.1 == edit.point then (pair.1,edit.after) else pair
        edits := edits + 1
      verify (tag++" after LookFor") state (lookup tiles target) rng (f row "afterLook")
      state := endUpdate state (b (f input "UI"))
      verify (tag++" after UpdateRelease") state (lookup tiles target) rng (f row "after")
      frames := frames + 1
    scenarios := scenarios + 1
  IO.println s!"PASS {scenarios} continuous direct caller scenarios, {frames} LookFor/UpdateRelease pairs, {edits} actual candle edits; all interaction fields, signed-short frame, sound requests and complete RNG"
