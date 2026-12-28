import Lean4Terria.OriginalSession
import Lean4Terria.OriginalPlayerFile

/-! Headless check of the GUI fixture: place a wood platform at a declared cell through the client
entry, then a Water Candle on the cell above it. Prints the tiles and stacks after each phase. -/
open Lean4Terria

def main (args : List String) : IO Unit := do
  let [worldPath, playerPath, cx, cy] := args | throw (IO.userError "world plain cellX cellY")
  let archive ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile worldPath)).mapError IO.userError)
  let player ← IO.ofExcept ((OriginalPlayerFile.decodePlain (← IO.FS.readBinFile playerPath)).mapError IO.userError)
  let state ← IO.ofExcept ((OriginalSession.startArchive archive (UnifiedRandom.seed 42) (some 7)).mapError IO.userError)
  let now ← OriginalPlayerFile.savedTimeNow
  let inventory := player.inventory.set! 5 (some (OriginalItems.Stack.ofItem 94 10))
  let mut state : OriginalSession.State := { state with
    health := player.enterWorld now, inventory, coinAndAmmo := player.coinAndAmmo }
  let camera (s : OriginalSession.State) : OriginalSession.SceneCamera :=
    let p := s.player.body.position
    { position := (p.x - 550, p.y - 331), size := (1120, 704) }
  state := state.enterClient (some (camera state))
  let x := cx.toNat!
  let y := cy.toNat!
  let report (label : String) (s : OriginalSession.State) : IO Unit := do
    let tile (tx ty : Nat) := (s.terrain.tile? tx ty).map fun t => (t.id, t.frame)
    IO.println s!"{label}: pos {s.player.body.position.x},{s.player.body.position.y} sel {repr s.selection} anim {s.itemUse.itemAnimation} tiles below/at/above {repr (tile x (y+1))} {repr (tile x y)} {repr (tile x (y-1))} slot2 {repr (s.inventory[2]?.join.map (·.count))} slot5 {repr (s.inventory[5]?.join.map (·.count))} boundary {repr s.combat.npcBoundary}"
  let step (s : OriginalSession.State) (selects : Array Nat) (press : Bool) (ty : Nat) : OriginalSession.State :=
    let s := s.drawLighting (camera s)
    let mouse : Float32 × Float32 := ((16 * x + 8 : Nat).toFloat32, (16 * ty + 8 : Nat).toFloat32)
    s.stepClient {} { selects, mouseLeft := press, camera := some (camera s) }
      (if press then some ⟨x, ty⟩ else none) {} (mouse := some mouse)
  report "start" state
  state := step state #[5] false y
  for _ in [:3] do state := step state #[] false y
  report "platform selected" state
  for _ in [:20] do state := step state #[] true y
  for _ in [:20] do state := step state #[] false y
  report "after platform press" state
  state := step state #[2] false (y - 1)
  for _ in [:3] do state := step state #[] false (y - 1)
  for _ in [:20] do state := step state #[] true (y - 1)
  for _ in [:20] do state := step state #[] false (y - 1)
  report "after candle press" state
