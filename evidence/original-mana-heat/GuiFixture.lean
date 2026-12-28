import Lean4Terria.OriginalPlayerFile
open Lean4Terria
def main (args : List String) : IO Unit := do
  let [source, destination] := args | throw (IO.userError "source.plain destination.plain")
  let archive ← IO.ofExcept ((OriginalPlayerFile.decodePlain (← IO.FS.readBinFile source)).mapError IO.userError)
  let health := { archive.health with
    buffType := (Array.replicate 44 0).set! 0 396
    buffTime := (Array.replicate 44 0).set! 0 18000 }
  let bytes ← IO.ofExcept ((archive.encodePlain archive.inventory archive.mouseItem archive.coinAndAmmo
    archive.banks (some health)).mapError IO.userError)
  let checked ← IO.ofExcept ((OriginalPlayerFile.decodePlain bytes).mapError IO.userError)
  unless checked.health.buffType[0]! == 396 && checked.health.buffTime[0]! == 18000 do
    throw (IO.userError "Mana Surge archive fixture did not round-trip")
  IO.FS.writeBinFile destination bytes
  IO.println "Saved declared 18000-tick Mana Surge import fixture; heat history intentionally absent."
