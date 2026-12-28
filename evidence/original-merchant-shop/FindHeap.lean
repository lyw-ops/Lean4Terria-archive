import Lean4Terria.UnifiedRandom
import Lean4Terria.OriginalMerchantShop
open Lean4Terria Lean4Terria.OriginalMerchantShop
/-- Search seeded random lists (heavy ties, structured shapes) whose sort reaches the heap-sort fallback; prints them as JSON. -/
def main : IO Unit := do
  let mut rng := UnifiedRandom.seed 20261120
  let mut found : Array (Array (Nat × Nat)) := #[]
  let mut tried := 0
  for _ in [:60000] do
    let (n, r) := rng.next 17 400
    let (kind, r) := r.next 0 5
    let mut r := r
    let mut list : Array (Nat × Nat) := #[]
    for i in [:n.toNat] do
      let (v, r2) := r.next 0 (if kind == 0 then 4 else if kind == 1 then n.toNat else 12)
      r := r2
      let y := match kind with
        | 2 => if i % 2 == 0 then i / 2 else n.toNat - i / 2   -- organ pipe
        | 3 => (i * 7919) % (n.toNat / 3 + 1)
        | 4 => min i (n.toNat - i)
        | _ => v.toNat
      list := list.push (v.toNat % 5, y)
    rng := r
    tried := tried + 1
    if found.size < 40 && (sortYInstrumented list).2 then found := found.push list
  IO.eprintln s!"tried {tried}, heap sort reached in {found.size} (cap 40)"
  IO.println ("[" ++ ",".intercalate (found.toList.map fun l => "[" ++ ",".intercalate (l.toList.map fun (x, y) => s!"[{x},{y}]") ++ "]") ++ "]")
