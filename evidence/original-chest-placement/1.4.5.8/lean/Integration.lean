import Lean4Terria.OriginalSession
import Lean4Terria.OriginalChestMining

/-! Proposed wiring of `OriginalChestMining` into `OriginalSession`, compile-checked against the
repo's current build (this file is not part of the repo). To merge: add
`import Lean4Terria.OriginalChestMining` to `OriginalSession.lean`, replace the body of
`State.useCopperPick` with `useCopperPick` below, and call `placeContainer` from
`State.useSelected` before its `placementTile` lookup (shown in `useSelectedPrefix`).

Minimal call order per frame (unchanged elsewhere):
1. `State.step` filters `openStorage` by range, updates the Void Vault latch, moves, grabs items.
2. `useSelected`:
   * a container item (`OriginalChestMining.placeFor item`): `placeContainer` → terrain, the runtime
     chest table (`State.chests`), item timing and the used stack;
   * the Copper Pickaxe: `useCopperPick` → `OriginalChestMining.advance` (containers here, everything
     else through `OriginalBankMining.advance`), then close `openStorage` if its slot was freed.
3. World items update as before. F5 passes `state.chests` to `Archive.encode` unchanged
   (vacant slots are dropped there, as `WorldFile.SaveChests` does). -/

namespace Lean4Terria.ChestMiningIntegration

open OriginalSession (State OpenStorage)
open OriginalMining (Cell)

/-- `DestroyChest` sets `player.chest = -1` when the local player had that chest open. -/
def closeFreed (state : State) (freed : Array Nat) : State :=
  match state.openStorage with
  | some (.chest index) => if freed.contains index then { state with openStorage := none } else state
  | _ => state

/-- `track` / `adopt` stand for the private `State.trackTerrain` / `State.adoptTerrain` (liquid edit
tracking); inside `OriginalSession.lean` call those directly. -/
def useCopperPick (track : State → OriginalWorld.Terrain) (adopt : State → OriginalWorld.Terrain → State)
    (state : State) (held : Bool) (target : Option Cell) : State × Option UInt16 := Id.run do
  let world : OriginalChestMining.World := {
    terrain := track state, items := state.worldItems, random := state.itemRandom, chests := state.chests }
  let (copperPick, mined) :=
    OriginalChestMining.advance state.copperPick state.player.body
      { surface := state.terrain.header.surface } world held target
  let updated := closeFreed { state with
    itemUse := copperPick.toTiming
    miningHits := copperPick.hits
    worldItems := mined.items
    itemRandom := mined.random
    chests := mined.chests } mined.freed
  let some cell := target | return (adopt updated mined.terrain, none)
  let some id := (state.terrain.tile? cell.x cell.y).bind (·.id)
    | return (adopt updated mined.terrain, none)
  if (mined.terrain.tile? cell.x cell.y).any (·.id.isSome) then
    return (adopt updated mined.terrain, none)
  let terrain := OriginalPlacement.reframeAfterRemoval mined.terrain cell
  let drop := if OriginalChestMining.isContainerTile id then mined.drops[0]?.map (·.1)
    else if OriginalBankMining.owns id then
      (OriginalBankMining.dropFor id 0).filter fun item => mined.drops.any (·.1 == item)
    else OriginalMining.itemForGround id
  return (adopt updated terrain, drop)

/-- Place a chest, Chests-2 chest or dresser from the selected slot (or the mouse item). -/
def placeContainer (track : State → OriginalWorld.Terrain) (adopt : State → OriginalWorld.Terrain → State)
    (state : State) (selected : Nat) (stack : OriginalItems.Stack) (held : Bool) (target : Option Cell) : State :=
  let placed := OriginalChestMining.place (track state) state.chests state.player.body
    state.itemUse stack held target
  let state := { state with chests := placed.chests, itemUse := placed.timing }
  let state := if state.mouseItem.isSome then { state with mouseItem := placed.stack.filter (·.count > 0) }
    else { state with inventory := state.inventory.set! selected placed.stack }
  adopt state placed.terrain

/-- The branch to insert at the top of `State.useSelected`, after the pickaxe and axe branches. -/
def useSelectedPrefix (track : State → OriginalWorld.Terrain) (adopt : State → OriginalWorld.Terrain → State)
    (state : State) (selected : Nat) (held : Bool) (target : Option Cell) : Option State := do
  let stack ← state.equipped selected
  guard (OriginalChestMining.placeFor stack.item).isSome
  return placeContainer track adopt state selected stack held target

end Lean4Terria.ChestMiningIntegration
