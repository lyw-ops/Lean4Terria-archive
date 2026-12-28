import Lake
open Lake DSL

package originalLiquid where
  leanOptions := #[⟨`autoImplicit, false⟩]

@[default_target]
lean_lib OriginalLiquid

@[default_target]
lean_exe «liquid-replay» where
  root := `Replay
