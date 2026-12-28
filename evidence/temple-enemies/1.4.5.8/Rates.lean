import Lean4Terria.TempleEnemies
open Lean4Terria
def main (args : List String) : IO Unit := do
  let lines := (← IO.FS.readFile args[0]!).splitOn "\n"
  let mut agreements := 0
  let mut differences := 0
  for l in lines do
    if l.isEmpty then continue
    let row := (l.splitOn ",").toArray.map (·.toNat?.getD 0)
    let (rate, pop) := templeSpawnRate (row[0]! == 1) (row[1]! == 1) (row[2]! == 1) (row[3]! == 1) row[4]!
    if rate == row[5]! && pop == row[6]! then agreements := agreements + 1
    else
      differences := differences + 1
      if differences ≤ 15 then IO.println s!"{l} -> {rate},{pop}"
  IO.println s!"{agreements} aligned rates; {differences} differences"
  if differences > 0 then throw (IO.userError "Rate mismatch")
