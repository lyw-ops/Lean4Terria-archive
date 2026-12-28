import Lean4Terria.OriginalSession
import Lean4Terria.OriginalPlayerLiquidHealth

/-! Compile check of the call proposed in `../INTEGRATION.md` (not part of any tracked module). The session has no
health fields yet, so the caller keeps an `OriginalPlayerLiquidHealth.Health` next to its `State`. -/

namespace Lean4Terria.OriginalSession

open OriginalPlayerLiquidHealth in
/-- One frame of breath, drowning and lava for the session's player, on the player-stage stream `itemRandom`.
`start` is the player's body when the frame began (before `State.step` moved it). -/
def State.liquidHealth (state : State) (health : Health) (start : OriginalPlayerCollision.Body) :
    Health × Array Event × State :=
  let (health, events, itemRandom) := health.stepOn state.terrain start state.itemRandom
  (health, events, { state with itemRandom })

end Lean4Terria.OriginalSession
