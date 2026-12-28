import Lean
import Lean4Terria.OriginalTree

open Lean Lean4Terria
open OriginalCollision (Vector)
open OriginalMining (Cell HitCache)
open OriginalItemUse (Timing)
open OriginalWorld (Terrain)

structure DropRecord where
  item : Nat
  count : Nat
  position : Array Nat
  velocity : Array Nat
  deriving FromJson, BEq, Repr

structure RngRecord where
  index : Nat
  table : Array Int
  skip : Nat
  deriving FromJson

structure Tick where
  frame : Nat
  held : Bool
  target : Array Nat
  position : Array Nat
  timing : Array Nat
  damage : Nat
  removed : Array (Array Nat)
  rng : Option RngRecord := none
  drops : Array DropRecord := #[]
  deriving FromJson

structure Scenario where
  name : String
  ticks : Array Tick
  deriving FromJson

def pos (bits : Array Nat) : Vector :=
  ⟨Float32.ofBits bits[0]!.toUInt32, Float32.ofBits bits[1]!.toUInt32⟩

def bits (point : Vector) : Array Nat :=
  #[point.x.toBits.toNat, point.y.toBits.toNat]

def compare (base : Terrain) (scenario : Scenario) : IO Nat := do
  let mut terrain := base
  let mut timing : Timing := {}
  let mut hits : HitCache := {}
  let mut timingErrors := 0
  let mut hitErrors := 0
  let mut terrainErrors := 0
  let mut dropErrors := 0
  let mut matchedDrops := 0
  for tick in scenario.ticks do
    let target : Cell := ⟨tick.target[0]!, tick.target[1]!⟩
    let body : OriginalPlayerCollision.Body := { position := pos tick.position, velocity := ⟨0, 0⟩ }
    let mut random := UnifiedRandom.seed 42
    if let some rng := tick.rng then
      random := ⟨rng.table.map Int32.ofInt, rng.index⟩
      for _ in [:rng.skip] do random := random.nextInt.2
    let result := OriginalTree.advance terrain body timing hits #[] random tick.held (some target)
    timing := result.timing
    hits := result.hits
    terrain := result.felled.terrain
    let actual := #[timing.itemAnimation, timing.itemTime, timing.itemAnimationMax, timing.itemTimeMax]
    if actual != tick.timing then
      if timingErrors < 3 then IO.println s!"{scenario.name} t{tick.frame}: timing {actual} expected {tick.timing}"
      timingErrors := timingErrors + 1
    let damage := hits.entries.foldl (fun total h => total + h.damage) 0
    if damage != tick.damage then
      if hitErrors < 3 then IO.println s!"{scenario.name} t{tick.frame}: damage {damage} expected {tick.damage}"
      hitErrors := hitErrors + 1
    let removed := result.felled.removed
    if removed.size != tick.removed.size || !tick.removed.all (fun xs => removed.contains ⟨xs[0]!, xs[1]!⟩) then
      IO.println s!"{scenario.name} t{tick.frame}: terrain differs. actual {repr removed}, expected {tick.removed}"
      terrainErrors := terrainErrors + 1
    let drops : Array DropRecord := result.felled.items.filterMap fun entry => do
      let drop ← entry
      return ⟨drop.stack.item.toNat, drop.stack.count, bits drop.position, bits drop.velocity⟩
    if drops != tick.drops then
      if dropErrors < 1 then
        IO.println s!"{scenario.name} t{tick.frame}: drops differ ({drops.size}/{tick.drops.size})"
        for i in [:max drops.size tick.drops.size] do
          if drops[i]? != tick.drops[i]? then
            IO.println s!"  {i}: {repr drops[i]?} expected {repr tick.drops[i]?}"
      dropErrors := dropErrors + 1
    else matchedDrops := matchedDrops + drops.size
  IO.println s!"{scenario.name}: {scenario.ticks.size} frames, {matchedDrops} drops, timing errors {timingErrors}, hit errors {hitErrors}, terrain errors {terrainErrors}, drop errors {dropErrors}"
  return timingErrors + hitErrors + terrainErrors + dropErrors

def main : List String → IO UInt32
  | [world, fixture] => do
    let bytes ← IO.FS.readBinFile world
    let base ← IO.ofExcept ((OriginalWorld.decodeArchive bytes).mapError IO.userError)
    let contents ← IO.FS.readFile fixture
    let suites ← IO.ofExcept ((Json.parse contents >>= fromJson? (α := Array Scenario)).mapError IO.userError)
    let mut errors := 0
    for scenario in suites do
      errors := errors + (← compare base.terrain scenario)
    return if errors == 0 then 0 else 1
  | _ => throw (IO.userError "Compare WORLD FIXTURES")
