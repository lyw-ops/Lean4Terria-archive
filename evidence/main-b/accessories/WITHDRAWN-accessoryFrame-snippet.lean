-- Withdrawn from Lean4Terria/OriginalPlayerActions.lean on 2026-11-20 after Root's review asked not to wire
-- OriginalAccessoryMovement yet (3 coverage holes + straddlesBinade refusing 23% of cases). Restore when Root re-accepts.
-- (needs `import Lean4Terria.OriginalAccessoryMovement`)
/-! ## Accessory movement (`OriginalAccessoryMovement`, source e761969b…) -/

/-- The accessory ids in armor slots 3..7 that the movement slice covers (air counts as covered). When this is false
the frame belongs to the existing movement owner and the accessory is a boundary, not an approximation. -/
def accessoryMovementCovers (items : Array Nat) : Bool :=
  items.all fun t => t == 0 || OriginalAccessoryMovement.accessories.contains t

/-- One local `Player.Update` movement slice with movement accessories (the leaf's `frame`, native order inside):
jump height / double jumps / dashes / wall slide / fall bookkeeping. `fallDamage = some d` asks the caller for
`Hurt(ByOther(0), d)`. Rocket boots, wings, mounts, liquids, grapples and NPC contact are outside. -/
def accessoryFrame (w : OriginalAccessoryMovement.World) (p : OriginalAccessoryMovement.Player) (items : Array Nat)
    (input : OriginalAccessoryMovement.Controls) :
    Except OriginalAccessoryMovement.OutOfScope OriginalAccessoryMovement.Player :=
  if accessoryMovementCovers items then OriginalAccessoryMovement.frame w p items input
  else .error (.item ((items.find? fun t => t != 0 && !OriginalAccessoryMovement.accessories.contains t).getD 0))

