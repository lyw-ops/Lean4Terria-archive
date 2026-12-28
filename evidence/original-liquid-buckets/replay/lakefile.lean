import Lake
open Lake DSL

/-! Builds the tracked `Lean4Terria.OriginalLiquidBuckets` (and what it imports) from the repository
sources into this package's own `.lake/build`, plus the bucket replay. -/
package liquidBuckets where
  leanOptions := #[⟨`autoImplicit, false⟩]

lean_lib Lean4Terria where
  srcDir := "../../.."
  roots := #[`Lean4Terria.OriginalLiquidBuckets]
  globs := #[.one `Lean4Terria.OriginalLiquidBuckets, .andSubmodules `Lean4Terria.OriginalLiquid,
    .one `Lean4Terria.OriginalCollision, .one `Lean4Terria.OriginalItemStats, .one `Lean4Terria.OriginalItemUse,
    .one `Lean4Terria.OriginalItems, .one `Lean4Terria.OriginalMining, .one `Lean4Terria.OriginalPlayerCollision,
    .one `Lean4Terria.OriginalTileRules, .one `Lean4Terria.OriginalWorld, .one `Lean4Terria.UnifiedRandom]

@[default_target]
lean_exe «bucket-replay» where
  root := `Replay
