"""Regenerate SessionBuckets.lean: the tracked Lean4Terria/OriginalSession.lean (read only) plus the bucket call
proposed in ../SESSION-CALLS.md, to compile-check it against the current Session.   usage: python3 make_copy.py"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
s = open(os.path.join(HERE, "..", "..", "..", "Lean4Terria", "OriginalSession.lean")).read()
IMPORT = "import Lean4Terria.OriginalTree\n"
assert IMPORT in s
s = s.replace(IMPORT, IMPORT + "import Lean4Terria.OriginalLiquidBuckets\n", 1)
HELPER = '/-- `Player.ItemCheck_UseBuckets` for a held bucket or sponge (`OriginalLiquidBuckets.advance`). The\nliquid edit runs during the player update on `itemRandom` (vanilla `SwapRandom("UpdatePlayers")`), then\n`commitLiquids` writes it back; `step` still runs `tickFrame` afterwards on the liquid stream. -/\nprivate def State.useBucket (state : State) (selected : Nat) (held : Bool) (target : Option Cell) : State :=\n  match state.liquids with\n  | none => { state with itemUse := state.itemUse.advance false 0 false }\n  | some runtime =>\n    let carry : OriginalLiquidBuckets.Carry :=\n      { inventory := state.carriedItems, mouse := state.mouseItem\n        selected := if state.mouseItem.isSome then 58 else selected }\n    let r := OriginalLiquidBuckets.advance runtime state.itemRandom state.itemUse carry\n      { held, target, body := state.player.body }\n    let state := { state.setCarriedItems (r.carry.inventory.map (·.filter (·.count > 0))) with\n      mouseItem := r.carry.mouse.filter (·.count > 0)\n      itemUse := r.timing\n      itemRandom := r.playerRandom }\n    -- GetOrDropItem: Item.RequestNewItem at the player\'s Center (item box centred there; drops here are 16 x 16)\n    let state := match r.overflow with\n      | some o =>\n        let body := state.player.body\n        let position : OriginalCollision.Vector :=\n          ⟨body.position.x + single (((body.width / 2 : Nat) : Int) - 8),\n           body.position.y + single (((body.height / 2 : Nat) : Int) - 8)⟩\n        let velocity : OriginalCollision.Vector := ⟨single o.drawX * 0.1, single o.drawY * 0.1⟩\n        { state with worldItems := OriginalItems.spawnStackWithVelocity state.worldItems position velocity o.stack }\n      | none => state\n    if r.used then state.commitLiquids r.liquids else { state with liquids := some r.liquids }\n\n'
ANCHOR = "private def State.useSelected (state : State) (selected : Nat)\n"
assert ANCHOR in s
s = s.replace(ANCHOR, HELPER + ANCHOR, 1)
DISPATCH_AT = """  let some stack := state.equipped selected
    | return { state with itemUse := state.itemUse.advance false 0 false }
"""
assert DISPATCH_AT in s
s = s.replace(DISPATCH_AT, DISPATCH_AT + """  if OriginalLiquidBuckets.isBucket stack.item then
    return state.useBucket selected held target
""", 1)
open(os.path.join(HERE, "SessionBuckets.lean"), "w").write(s)
