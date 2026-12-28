# leafkit verify: .lake/original-merchant-shop — **ACCEPT-WITH-NOTES**

format legacy+adapter, 2026-11-20T15:41:05, 1 s

1. Hashes: 107 checked (evidence/ok 105, formal/ok 2); 1 unbound values; manifests RELEASE.json, source-sha256.json, .lake/original-merchant-shop/build-replay/build-receipt.json.
   - gc: 312 file(s) packed in 8 chunk(s) (.lake/original-merchant-shop/gc/GC-20261120-123300.json); 0 bound hash(es) matched through that manifest
   - gc: 24 file(s) packed in 1 chunk(s) (.lake/original-merchant-shop/gc/GC-20261120-154105.json); 0 bound hash(es) matched through that manifest
2. Replay: all PASS (sort: 2541 comparisons, all equal, 9 claimed lines)
3. Controls: 45 mutants {'DETECTED': 45}; re-ran 3: pylon-universal-below-surface DETECTED->UNREBUILDABLE, buy-ammo-slots-count DETECTED->UNREBUILDABLE, mood-princess-missing DETECTED->UNREBUILDABLE
4. Scan: 0 hard hits; notes catch-all-constant 1, Float64 1, partial 2, comment-marker 1; allowlisted 3

## Notes
- mutant pylon-universal-below-surface not re-run: adapter needs negatives.driver and module to rebuild
- mutant buy-ammo-slots-count not re-run: adapter needs negatives.driver and module to rebuild
- mutant mood-princess-missing not re-run: adapter needs negatives.driver and module to rebuild
- scan catch-all-constant: 1 (e.g. Lean4Terria/OriginalMerchantShop.lean:36: | _ => none)
- scan Float64: 1 (e.g. Lean4Terria/OriginalMerchantShop.lean:211: private def roundEven (x : Float) : Float :=)
- scan partial: 2 (e.g. Lean4Terria/OriginalMerchantShop.lean:338: private partial def introSort (a : Array Pt) (lo size depth : Nat) : Array Pt)
- scan comment-marker: 1 (e.g. Lean4Terria/OriginalMerchantShop.lean:617: `belowSurface` is `Player.ShoppingZone_BelowSurface`. Report text is not mode)
