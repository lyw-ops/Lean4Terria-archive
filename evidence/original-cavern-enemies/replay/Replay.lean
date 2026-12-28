import CavernReplay.Bat
import CavernReplay.Granite

/-! One executable for both replay drivers of this leaf: `replay bat native.json` (Cave Bat, `ReplayCavern`) and
`replay granite native.json [world.wld A-native.json]` (Granite Elemental, `ReplayGranite`). Each driver is the
leaf's original replay with only `main` renamed. -/

def main (args : List String) : IO UInt32 :=
  match args with
  | "bat" :: rest => CavernReplay.Bat.batMain rest
  | "granite" :: rest => CavernReplay.Granite.graniteMain rest
  | _ => throw (IO.userError "usage: replay bat native.json | replay granite native.json [world.wld A-native.json]")
