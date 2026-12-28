import Lean.Data.Json
import Lean4Terria.OriginalTownCombat

/-! Desktop original `Item.Prefix(-1)` for the Combat Wrench (4818, the type 124 drop) and the
Enchanted Boomerang (55), 4,000 seeds each (`combat_capture.py prefix`). The Combat Wrench is not
a recipe output, so the recipe catalogue has no prefix pool for it;
`OriginalTownCombat.rollDroppedPrefix` rolls it from `combatWrenchPrefixes`, and the Enchanted
Boomerang through the catalogue. Each seed must give the original prefix and the original next
`Next()` value (the same number of draws). When the capture records them, the native
`GetRollablePrefixes` order must equal `combatWrenchPrefixes` and the full random table before and
after each recorded roll must match. -/

open Lean Lean4Terria

private def arr (j : Json) : Array Json := j.getArr?.toOption.getD #[]
private def int (j : Json) : Int := j.getInt?.toOption.getD 0
private def field (j : Json) (k : String) : Json := j.getObjValD k
private def num (j : Json) : Int := match j.getInt? with
  | .ok n => n
  | .error _ => ((j.getStr?.toOption.getD "").toInt?).getD 0

private def table (j : Json) : Array Int32 × Nat :=
  ((arr (field j "table")).map (Int32.ofInt ∘ int), (int (field j "index")).toNat)

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected the prefix capture")
  let data := field (← IO.ofExcept (Json.parse (← IO.FS.readFile path))) "result"
  let mut rolls := 0
  let mut states := 0
  for item in arr (field data "items") do
    let id := num (field item "id")
    let mut n := 0
    for roll in arr (field item "rolls") do
      let r := arr roll
      let (prefixId, rng) := OriginalTownCombat.rollDroppedPrefix id.toNat.toUInt16 (UnifiedRandom.seed (70000 + int r[0]!))
      let (next, _) := rng.nextInt
      unless (prefixId.toNat : Int) == int r[1]! && next == int r[2]! do
        throw (IO.userError s!"item {id} seed {int r[0]!}: Lean ({prefixId}, {next}), original ({int r[1]!}, {int r[2]!})")
      n := n + 1
    if id == 4818 then
      if let .ok pool := (field item "pool").getArr? then
        let native := pool.map fun p => (int p).toNat
        unless native == OriginalTownCombat.combatWrenchPrefixes.map (·.toNat) do
          throw (IO.userError s!"4818 rollable prefixes: original {native}, Lean {OriginalTownCombat.combatWrenchPrefixes}")
    let mut full := 0
    for s in arr (field item "states") do
      let seed := int (field s "seed")
      let o := field s "observation"
      let start := UnifiedRandom.seed (70000 + seed)
      unless start.state == table (field o "before") do throw (IO.userError s!"item {id} seed {seed}: table before")
      let (_, rng) := OriginalTownCombat.rollDroppedPrefix id.toNat.toUInt16 start
      unless rng.state == table (field o "after") do throw (IO.userError s!"item {id} seed {seed}: table after")
      full := full + 1
    IO.println s!"PASS item {id}: {n} Item.Prefix(-1) rolls (prefix and draw count) and {full} complete random tables \
      through rollDroppedPrefix"
    rolls := rolls + n
    states := states + full
  -- Negative control: no pool (the old path for 4818) leaves 4818 unprefixed and draws nothing.
  let some wrench := (arr (field data "items")).find? (fun i => num (field i "id") == 4818) | throw (IO.userError "no 4818")
  let misses := (arr (field wrench "rolls")).filter fun roll =>
    let r := arr roll
    let (p, rng) := OriginalRecipeCatalog.rollNaturalPrefix 4818 (UnifiedRandom.seed (70000 + int r[0]!))
    (p.toNat : Int) != int r[1]! || rng.nextInt.1 != int r[2]!
  IO.println s!"PASS {rolls} native prefix rolls, {states} complete random-state comparisons; \
    negative control (no pool for 4818) misses {misses.size}/{(arr (field wrench "rolls")).size}"
