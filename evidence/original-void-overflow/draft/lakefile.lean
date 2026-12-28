import Lake
open Lake DSL

-- Standalone scratch package: builds only the draft and its replay harness into draft/.lake,
-- never the Lean4Terria workspace.
package voidOverflowDraft

lean_lib VoidOverflow

@[default_target]
lean_exe replay where
  root := `Replay
