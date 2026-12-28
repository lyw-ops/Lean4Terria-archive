import Lean4Terria.OriginalPlayerFile
open Lean4Terria

def main (args : List String) : IO Unit := do
  let [basePlain, output] := args | throw (IO.userError "expected base plaintext and output")
  let player ← IO.ofExcept ((OriginalPlayerFile.decodePlain (← IO.FS.readBinFile basePlain)).mapError IO.userError)
  let ids : Array Nat := #[9, 520, 1508, 530, 501, 502, 3456, 3460, 1225]
  let inventory := ids.foldl (fun (inv, i) id =>
    (inv.set! i (some (OriginalItems.Stack.ofItem id.toUInt16 (if id == 9 then 28 else 5))), i + 1))
    (Array.replicate 50 none, 0) |>.1
  let health := { player.health with statLife := 500, statLifeMax := 500, statLifeMax2 := 500, dead := false, respawnTimer := 0 }
  let plain ← IO.ofExcept ((player.encodePlain inventory (mouseItem := none) (health := some health)).mapError IO.userError)
  IO.FS.writeBinFile output plain
  IO.println "Wrote controlled icon material inventory and 500-life character."
