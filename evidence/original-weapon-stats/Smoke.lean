import Lean4Terria.OriginalWeaponStats
open Lean4Terria OriginalWeaponStats
def main : IO Unit := do
  let some it := Item.base 3507 | throw (IO.userError "no item")
  IO.println s!"{it.damage} {it.useAnimation} {it.pool}"
  let rng := UnifiedRandom.seed 42
  match it.prefix? 5 rng with
  | some r => IO.println s!"{r.ok} {r.item.damage} {r.item.prefixId} {r.item.value}"
  | none => IO.println "none"
