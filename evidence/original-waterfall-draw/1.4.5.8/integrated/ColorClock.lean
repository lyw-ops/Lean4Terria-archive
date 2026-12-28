import Lean4Terria.OriginalDesktopWaterfall

open Lean4Terria.OriginalDesktopWaterfall

def main : IO Unit := do
  let mut renderer : Renderer := {}
  for _ in [:520] do
    renderer := renderer.update
    IO.println s!"{renderer.mouseTextColor} {renderer.mouseTextStep} {renderer.disco[0]!} {renderer.disco[1]!} {renderer.disco[2]!}"
