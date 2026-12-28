import Lean.Data.Json
import Lean4Terria.OriginalWorld
open Lean Lean4Terria

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected original flag results")
  let j ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  for row in j.getArr?.toOption.getD #[] do
    let path := (row.getObjValD "world").getStr?.toOption.getD ""
    let expected := (row.getObjValD "expected").getBool?.toOption.getD false
    let archive ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile path)).mapError IO.userError)
    unless archive.terrain.header.unlockedSlimeOldSpawn == expected do
      throw (IO.userError s!"wrong decoded unlockedSlimeOldSpawn in {path}")
    IO.println s!"PASS Lean world-header flag {expected}: {path}"
