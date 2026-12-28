import Lean4Terria.OriginalSession
import Lean4Terria.OriginalRecipeCatalog

/-! Compile check of the call proposed in `../INTEGRATION.md` (not part of any tracked module). -/

namespace Lean4Terria.OriginalSession

/-- The vanilla crafting list (`Recipe.UpdateRecipeList`) for the current state: recipe indices, ascending.
`base` carries the flags the session does not track yet (zones, Mechdusa seed, Torch God's favor). -/
def State.vanillaRecipeIndices (state : State) (nearbyEnabled : Bool) (guideItem : Option Nat := none)
    (base : OriginalRecipeCatalog.Env := {}) : Array Nat :=
  let c := OriginalRecipeCatalog.catalog
  let body := state.player.body
  let env := c.envAt state.terrain body.position.x body.position.y body.width body.height base
  c.query env state.carriedItems (state.craftingStorage nearbyEnabled) guideItem

end Lean4Terria.OriginalSession
