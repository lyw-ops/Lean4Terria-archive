import Lean4Terria.OriginalWorldItemLiquid
import Lean4Terria.OriginalTileRules

/-! Differential replay of `Lean4Terria.OriginalWorldItemLiquid.update` against vanilla 1.4.5.8 traces (../traces).
Input: the vanilla state right after Item.NewItem (frame 0) and the fixture tiles and liquids on seed42. -/

open Lean4Terria Lean4Terria.OriginalWorldItemLiquid OriginalCollision OriginalItems

/-- active, type, stack, px, py, vx, vy, wet, wetCount, lavaWet, honeyWet, shimmerWet, age -/
abbrev Obs := Bool × Nat × Nat × UInt32 × UInt32 × UInt32 × UInt32 × Bool × Nat × Bool × Bool × Bool × Nat

structure Scenario where
  name : String
  tiles : Array (Nat × Nat × Nat × Bool)
  liquids : Array (Nat × Nat × Nat × Nat)
  frames : Array (Array Obs)          -- frame 0 = spawn state

def kindOf : Nat → OriginalWorld.LiquidKind
  | 1 => .lava | 2 => .honey | 3 => .shimmer | _ => .water

def observe (items : WorldItems) (liquids : Liquids) (n : Nat) : Array Obs := Id.run do
  let mut out := #[]
  for i in [0:n] do
    let l := liquids[i]?.getD {}
    match items[i]?.join with
    | some d => out := out.push (true, d.stack.item.toNat, d.stack.count, d.position.x.toBits, d.position.y.toBits,
        d.velocity.x.toBits, d.velocity.y.toBits, l.wet, l.wetCount, l.lavaWet, l.honeyWet, l.shimmerWet, d.age)
    | none => out := out.push (false, 0, 0, 0, 0, 0, 0, false, 0, false, false, false, 0)
  return out

/-- vanilla keeps the last fields of a removed item; compare only `active` for dead slots -/
def sameObs (got exp : Obs) : Bool := if !exp.1 then !got.1 else got == exp

def runScenario (terrain : OriginalWorld.Terrain) (sc : Scenario) : IO (Nat × Nat × Nat) := do
  let mut dryChecks := 0
  let mut t := terrain
  for (x, y, id, active) in sc.tiles do
    let tile : OriginalWorld.Tile := if active then { id := some id.toUInt16, frame := some (0, 0) } else {}
    t := (t.replaceTile x y tile).getD t
  for (x, y, amount, kind) in sc.liquids do
    let old := (t.tile? x y).getD default
    t := (t.replaceTile x y { old with liquid := some { kind := kindOf kind, amount := amount.toUInt8 } }).getD t
  let grid := Grid.ofTerrain t OriginalTileRules.collision
  let f0 := sc.frames[0]!
  let mut items : WorldItems := #[]
  let mut liquids : Liquids := #[]
  for (active, item, count, px, py, vx, vy, wet, wc, lava, honey, shimmer, age) in f0 do
    let drop : Drop := { stack := { item := item.toUInt16, count := count }, position := ⟨Float32.ofBits px, Float32.ofBits py⟩,
                         velocity := ⟨Float32.ofBits vx, Float32.ofBits vy⟩, age := age }
    items := items.push (if active then some drop else none)
    liquids := liquids.push { wet, wetCount := wc, lavaWet := lava, honeyWet := honey, shimmerWet := shimmer }
  let n := f0.size
  let mut bad := 0
  -- interface check: while every vanilla item is dry, `update` equals the existing `OriginalItems.updateDry`
  let mut dry := items
  let mut dryAgree := true
  for k in [1:sc.frames.size] do
    let dryAt (j : Nat) := sc.frames[j]!.all (fun (_, _, _, _, _, _, _, wet, _, lava, _, _, _) => !wet && !lava)
    let allDry := dryAt (k - 1) && dryAt k
    if allDry && dryAgree then
      dry := updateDry grid items
    (items, liquids) := update grid items liquids
    if allDry && dryAgree then
      if dry != items then
        IO.println s!"  {sc.name} t{k}: update and updateDry disagree on dry frame"
        bad := bad + 1
      dryChecks := dryChecks + 1
    else dryAgree := false
    let got := observe items liquids n
    let exp := sc.frames[k]!
    let ok := (List.range n).all fun i => sameObs got[i]! exp[i]!
    if !ok then
      bad := bad + 1
      if bad ≤ 3 then IO.println s!"  {sc.name} t{k}:\n    lean    {repr got}\n    vanilla {repr exp}"
  return (sc.frames.size - 1, bad, dryChecks)

/-SCENARIOS-/

#eval show IO Unit from do
  let bytes ← IO.FS.readBinFile ".lake/original-world-item-liquid/1.4.5.8/probe/source/seed42_small.wld"
  let terrain ← IO.ofExcept ((OriginalWorld.decode bytes).mapError IO.userError)
  let mut total := 0
  let mut failed := 0
  for sc in scenarios do
    let (n, bad, dc) ← runScenario terrain sc
    IO.println s!"{sc.name}: {n - bad}/{n} frames match ({dc} dry frames also checked against updateDry)"
    total := total + n
    failed := failed + bad
  IO.println s!"TOTAL {total - failed}/{total} frames"
