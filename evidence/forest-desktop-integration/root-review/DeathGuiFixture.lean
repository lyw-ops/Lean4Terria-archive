import Lean4Terria.OriginalPlayerFile
open Lean4Terria

def main (args : List String) : IO Unit := do
  let [source, destination] := args | throw (IO.userError "source.plain destination.plain")
  let archive ← IO.ofExcept ((OriginalPlayerFile.decodePlain (← IO.FS.readBinFile source)).mapError IO.userError)
  let health := { archive.health with
    statLife := 5
    statLifeMax := 100
    statLifeMax2 := 100
    statMana := 0
    statManaMax := 20
    dead := false
    deadTime := 0
    respawnTimer := 0
    deathsPVE := 0
    buffType := Array.replicate 44 0
    buffTime := Array.replicate 44 0 }
  let coins := archive.coinAndAmmo.set! 0 (some (OriginalItems.Stack.ofItem 71 80))
    |>.set! 1 (some (OriginalItems.Stack.ofItem 72 30))
    |>.set! 2 (some (OriginalItems.Stack.ofItem 73 2))
  let plain ← IO.ofExcept ((archive.encodePlain archive.inventory archive.mouseItem coins archive.banks
    (some health)).mapError IO.userError)
  let checked ← IO.ofExcept ((OriginalPlayerFile.decodePlain plain).mapError IO.userError)
  unless checked.health.statLife == 5 && checked.health.statLifeMax == 100 &&
      checked.health.deathsPVE == 0 && !checked.health.dead do
    throw (IO.userError "death fixture round-trip mismatch")
  IO.FS.writeBinFile destination plain
  IO.println s!"Prepared private GUI fixture life {checked.health.statLife}/{checked.health.statLifeMax}; deaths {checked.health.deathsPVE}; coins80c/30s/2g"
