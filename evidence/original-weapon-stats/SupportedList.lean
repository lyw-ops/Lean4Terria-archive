import Lean4Terria.OriginalPlayerEquipment
open Lean4Terria OriginalPlayerEquipment
def main : IO Unit :=
  IO.println ("[" ++ ",".intercalate (((List.range 6196).filter fun i => supported i.toUInt16).map toString) ++ "]")
