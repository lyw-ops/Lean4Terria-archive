import Lean4Terria.OriginalDesktop

def main (args : List String) : IO UInt32 := do
  match args with
  | [world] => Lean4Terria.OriginalDesktop.run (System.FilePath.mk world) none
  | [world, frames] => Lean4Terria.OriginalDesktop.run (System.FilePath.mk world) (some (System.FilePath.mk frames))
  | _ => throw (IO.userError "Usage: Lean4TerriaOriginal WORLD [FRAME-PATCH]")
