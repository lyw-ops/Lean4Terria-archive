import Lean4Terria.OriginalDesktop
def main (args : List String) : IO UInt32 :=
  match args with
  | [world, frames] => Lean4Terria.OriginalDesktop.run world (some frames)
  | _ => pure 2
