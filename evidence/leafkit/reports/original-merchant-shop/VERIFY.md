# leafkit verify: .lake/original-merchant-shop — **ACCEPT-WITH-NOTES**

format legacy+adapter, 2026-11-20T11:03:35, 5 s

1. Hashes: 107 checked (evidence/ok 105, formal/ok 2); 1 unbound values; manifests RELEASE.json, source-sha256.json, .lake/original-merchant-shop/build-replay/build-receipt.json.
2. Replay: all PASS (sort: 2541 comparisons, all equal, 9 claimed lines)
3. Controls: 45 mutants {'DETECTED': 45}; re-ran 3: pylon-universal-below-surface DETECTED->DETECTED, buy-ammo-slots-count DETECTED->DETECTED, mood-princess-missing DETECTED->DETECTED
4. Scan: 0 hard hits; notes catch-all-constant 1, Float64 1, partial 2, comment-marker 1; allowlisted 3

## Notes
- scan catch-all-constant: 1 (e.g. Lean4Terria/OriginalMerchantShop.lean:36: | _ => none)
- scan Float64: 1 (e.g. Lean4Terria/OriginalMerchantShop.lean:211: private def roundEven (x : Float) : Float :=)
- scan partial: 2 (e.g. Lean4Terria/OriginalMerchantShop.lean:338: private partial def introSort (a : Array Pt) (lo size depth : Nat) : Array Pt)
- scan comment-marker: 1 (e.g. Lean4Terria/OriginalMerchantShop.lean:617: `belowSurface` is `Player.ShoppingZone_BelowSurface`. Report text is not mode)
- leaf safeio.py refuses aliased paths and `.lake` is now a symlink/missing: rerun its scripts via ~/Documents/ChatGPT/Lean4Terria/.lake.nosync/original-merchant-shop
