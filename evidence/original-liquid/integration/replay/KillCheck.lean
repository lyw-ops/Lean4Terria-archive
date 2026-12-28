import Lean.Data.Json
import Lean4Terria.OriginalLiquid

/-! `kill-check WORLD.wld CASES.json OUT.json`: run `Kill.killSingleCell` for each vanilla case
(`probe/trace_killtile_all.py`) from `UnifiedRandom.seed seed` on the decoded map and report the draws
taken and the items created. -/

open Lean Lean4Terria Lean4Terria.OriginalLiquid

def main (args : List String) : IO UInt32 := do
  let [wld, casesP, outP] := args | IO.eprintln "usage: kill-check WORLD.wld CASES.json OUT.json"; return 2
  let terrain ← match OriginalWorld.decode (← IO.FS.readBinFile wld) with
    | .ok t => pure t
    | .error e => IO.eprintln e; return 1
  let cases ← match Json.parse (← IO.FS.readFile casesP) >>= (·.getArr?) with
    | .ok a => pure a
    | .error e => IO.eprintln e; return 1
  let hk := objectHooks
  let mut out : Array Json := #[]
  for c in cases do
    let x := (c.getObjValAs? Int "x").toOption.getD 0
    let y := (c.getObjValAs? Int "y").toOption.getD 0
    let seed := (c.getObjValAs? Int "seed").toOption.getD 0
    let s0 : State := { terrain, rng := UnifiedRandom.seed seed, curMaxLiquid := 25000, cycles := 7 }
    let ((), s) := (Kill.killSingleCell hk {} x y).run s0
    out := out.push (Json.mkObj [("x", toJson x), ("y", toJson y), ("draws", toJson s.draws),
      ("items", toJson (s.drops.map fun d => #[d.item, d.stack])), ("unsupported", toJson s.unsupported)])
  IO.FS.writeFile outP (Json.compress (Json.arr out))
  return 0
