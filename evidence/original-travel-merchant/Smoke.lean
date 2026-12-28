import Lean4Terria.OriginalTravelMerchant
open Lean4Terria Lean4Terria.OriginalTravelMerchant
def main : IO Unit := do
  let r := setupTravelShop { players := #[{ luck := 0 }] } (UnifiedRandom.seed 1)
  IO.println r.shop
