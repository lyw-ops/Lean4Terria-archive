import Lean4Terria.OriginalChests
open Lean4Terria.OriginalChests

def main (args : List String) : IO Unit := do
  let lines := (← IO.FS.readFile ⟨args[0]!⟩).splitOn "\n" |>.filter (!·.isEmpty)
  let mut counters := #[]
  for row in lines do
    let [id, counter, frame] := (row.splitOn ",").filterMap (·.toInt?)
      | throw (IO.userError s!"Malformed native row {row}")
    counters := updateLids (if id < 0 then none else some id.toNat) counters
    let animation := (counters.find? (·.1 == 126)).map (·.2) |>.getD 0
    unless Int.ofNat animation == counter && Int.ofNat (lidOffset animation / 38) == frame do
      throw (IO.userError s!"Lid state disagreed on native row {row}. Found {animation}.")
  IO.println s!"{lines.length}/{lines.length} native open, close and reopen animation frames."
