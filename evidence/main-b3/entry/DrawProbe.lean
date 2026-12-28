import Lean4Terria.OriginalSession
/-! main-b3 diagnostic: UpdatePlayers-stream draws per `State.step` frame for a fixed body (no native comparison). -/
open Lean4Terria
def cursor (r : UnifiedRandom) : Int := r.state.2
def main (args : List String) : IO Unit := do
  let archive ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile args[0]!)).mapError IO.userError)
  let base ← IO.ofExcept ((OriginalSession.start archive.terrain .declared).mapError IO.userError)
  let x := (args.getD 1 "2202").toNat!
  let y := (args.getD 2 "2379").toNat!
  let variants : List (String × OriginalSession.State) := [
    ("air", { base with inventory := base.inventory.set! 0 none }),
    ("air full mana/life", { base with inventory := base.inventory.set! 0 none, health := { base.health with statMana := base.health.statManaMax, statLife := base.health.statLifeMax } }),
    ("potion 288", { base with inventory := base.inventory.set! 0 (some { item := 288, count := 3 }) }) ]
  IO.println s!"spawn body {repr base.player.body.position.x} {repr base.player.body.position.y} mana {base.health.statMana}/{base.health.statManaMax} life {base.health.statLife}/{base.health.statLifeMax}"
  for (name, st0) in variants do
    let mut st := { st0 with itemRandom := UnifiedRandom.seed 7 }
    let mut out : Array Int := #[]
    for _ in [0:6] do
      st := { st with player := { st.player with body := { st.player.body with position := ⟨Float32.ofNat x, Float32.ofNat y⟩, velocity := ⟨0, 0⟩ } } }
      let c0 := cursor st.itemRandom
      let cell : OriginalMining.Cell := { x := x / 16, y := y / 16 }
      st := st.step {} 0 false (some cell)
      out := out.push (cursor st.itemRandom - c0)
    IO.println s!"{name} @({x},{y}): draws/frame {out} mana {st.health.statMana} boundary {repr st.combat.npcBoundary}"
