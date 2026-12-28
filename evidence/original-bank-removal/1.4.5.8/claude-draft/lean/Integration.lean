import Lean4Terria.OriginalSession
import Lean4Terria.OriginalBankMining

/-! Proposed replacement for `OriginalSession.State.useCopperPick`, compile-checked against the
repo's current `OriginalSession` (this file is not part of the repo). To merge, paste the body over
the existing definition in `Lean4Terria/OriginalSession.lean` and add
`import Lean4Terria.OriginalBankMining` there.

Differences from the current definition:
* Hits on Piggy Bank, Safe, Defender's Forge, Void Vault and Wooden Work Bench cells go through
  `OriginalBankMining.hit`: 3 Copper Pickaxe hits on one cell, then the whole object is removed and
  drops its item at the vanilla 32 × 32 rectangle of the triggering cell. The bank contents stay in
  `state.banks`.
* A removed ground block re-checks the objects around it (`afterKill`): an object standing on it
  falls in the same frame, after the block's own drop.
* The Work Bench no longer needs `OriginalPlacement.afterMining`'s pair clearing (`Check2x1` does
  it, and a Piggy Bank on it falls first); the platform re-framing of `afterMining` is kept.
* The returned `Option UInt16` is the first item dropped this frame, as before. -/

namespace Lean4Terria.BankMiningIntegration

open OriginalSession (State)
open OriginalMining (Cell)
open OriginalCollision (Grid)

def useCopperPick (state : State) (held : Bool) (target : Option Cell) : State × Option UInt16 :=
  let before := state.terrain
  let w : OriginalBankMining.World :=
    { terrain := state.terrain, items := state.worldItems, random := state.itemRandom }
  -- addDamageDraw := false keeps the session's item stream as it is today for ground hits;
  -- owned furniture still draws its AddDamage sample, in vanilla order
  let (pick, w) := OriginalBankMining.advance state.copperPick state.player.body
    { surface := state.terrain.header.surface } w held target (addDamageDraw := false)
  let terrain := match target with
    | some cell => if w.drops.isEmpty && w.terrain.tile? cell.x cell.y == before.tile? cell.x cell.y then w.terrain
        else OriginalPlacement.afterMining before w.terrain cell
    | none => w.terrain
  let firstDrop := (w.items.toList.zip (List.range w.items.size)).findSome? fun (d, i) =>
    if (state.worldItems[i]?.join).isNone then d.map (·.stack.item) else none
  ({ state with itemUse := pick.toTiming, miningHits := pick.hits, terrain,
                worldItems := w.items, itemRandom := w.random }, firstDrop)

end Lean4Terria.BankMiningIntegration
