import Lake
open Lake DSL

/-! Builds the tracked `Lean4Terria.OriginalLiquid` modules from the repository sources into this
package's own `.lake/build` (no write into the main project's build directory), plus the replay. -/
package liquidIntegration where
  leanOptions := #[⟨`autoImplicit, false⟩]

lean_lib Lean4Terria where
  srcDir := "../../../.."
  roots := #[`Lean4Terria.OriginalLiquid]
  globs := #[.andSubmodules `Lean4Terria.OriginalLiquid, .one `Lean4Terria.OriginalWorld, .one `Lean4Terria.OriginalCollision,
    .one `Lean4Terria.OriginalTileRules, .one `Lean4Terria.UnifiedRandom]

@[default_target]
lean_exe «liquid-int» where
  root := `Replay

lean_exe «kill-check» where
  root := `KillCheck
