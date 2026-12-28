import Lean4Terria.OriginalMerchantShop
open Lean4Terria.OriginalMerchantShop
def main : IO Unit := do
  let some c71 := ShopItem.ofId 71 | return
  let some it := ShopItem.ofId 8 | return
  IO.println s!"coin71 maxStack {c71.maxStack}"
  let inv : Array ShopItem := (Array.replicate 59 { maxStack := 0 }).set! 5 { c71 with type := 73, stack := 100 }
  let (ok, after) := sellItem inv #[] { it with stack := 20, value := 123456 } 3 false 1.0
  IO.println s!"{ok} {(after.toList.zipIdx.filter (fun (x, _) => x.type != 0)).map (fun (x, i) => (i, x.type, x.stack))}"
