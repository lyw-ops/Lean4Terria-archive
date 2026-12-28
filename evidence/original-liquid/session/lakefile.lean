import Lake
open Lake DSL

package liquidSessionReplay

lean_lib Lean4Terria where
  srcDir := "../../.."
  roots := #[`Lean4Terria]

@[default_target]
lean_exe «session-liquid-check» where
  root := `Check
