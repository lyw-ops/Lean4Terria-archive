import Lean.Data.Json
import Lean4Terria.OriginalCombat.Loot

open Lean Lean4Terria
open OriginalCollision (single Vector)
open OriginalCombat.Loot
open OriginalItems (Drop)

private def field (j : Json) (key : String) : Json := j.getObjValD key
private def int (j : Json) : Int := j.getInt?.toOption.getD 0
private def asString (j : Json) : String := j.getStr?.toOption.getD ""
private def array (j : Json) : Array Json := j.getArr?.toOption.getD #[]
private def boolean (j : Json) : Bool := j.getBool?.toOption.getD false

private def bits (j : Json) : UInt32 :=
  ((asString j).toList.drop 2).foldl (fun n c =>
    16 * n + (if c.isDigit then c.toNat - 48 else c.toNat - 87).toUInt32) 0

private def vectorBits (v : Vector) : UInt32 × UInt32 := (v.x.toBits, v.y.toBits)
private def expectedVector (j : Json) : UInt32 × UInt32 := (bits (array j)[0]!, bits (array j)[1]!)

private def check [BEq α] [Repr α] (where_ : String) (what : String)
    (actual expected : α) : IO Unit := do
  unless actual == expected do
    throw (IO.userError s!"{where_}: {what} Lean {repr actual}, original {repr expected}")

private def expectedRng (table : Array Int) (last : Nat) (count : Nat := 55) : Array Int := Id.run do
  let mut table := table
  let mut state := #[]
  for i in [:count] do
    let x := (last + i) % 55 + 1
    let y := (x + 20) % 55 + 1
    let value := table[x]! - table[y]!
    let value := if value == 2147483647 then value - 1 else if value < 0 then value + 2147483647 else value
    table := table.set! x value
    state := state.push value
  return state

private def actualRng (rng : UnifiedRandom) (count : Nat := 55) : Array Int := Id.run do
  let mut rng := rng
  let mut state := #[]
  for _ in [:count] do
    let (value, next) := rng.nextInt
    state := state.push value
    rng := next
  return state

private def compareItems (where_ : String) (actual : Array Drop) (expected : Array Json) : IO Unit := do
  check where_ "item count" actual.size expected.size
  for ((result, native), i) in (actual.zip expected).zipIdx do
    let name := s!"{where_} slot {i}"
    check name "item slot" (i : Int) (int (field native "slot"))
    check name "item type" (result.stack.item.toNat : Int) (int (field native "type"))
    check name "stack" (result.stack.count : Int) (int (field native "stack"))
    check name "prefix" (result.stack.prefixId.toNat : Int) (int (field native "prefix"))
    check name "position" (vectorBits result.position) (expectedVector (field native "position"))
    check name "velocity" (vectorBits result.velocity) (expectedVector (field native "velocity"))
    check name "age" (result.age : Int) (int (field native "timeSinceItemSpawned"))
    check name "grab delay" (result.delays.grabDelay : Int) (int (field native "grabDelayTime"))

private def replayCase (j : Json) : IO Nat := do
  let name := asString (field j "name")
  let env : Context :=
    { needsLife := int (field j "life") < 100, needsMana := int (field j "mana") < 20
      bloodMoon := boolean (field j "bloodMoon") }
  let position := dropPosition ⟨32958, 4692⟩ 24 44
  let eligible := int (field j "damage") > 0
  let mut result : Result := { random := UnifiedRandom.seed (int (field j "seed")) }
  let mut draws := 0
  let stages := array (field j "stages")
  for record in stages do
    let stage := asString (field record "stage")
    let where_ := name ++ " " ++ stage
    result := match stage with
      | "NPCLoot_DropItems" => result
      | "NPCLoot_DropMoney" => dropMoneyAt env position 90 result
      | "NPCLoot_DropHeals" => dropHealsAt env position eligible result
      | _ => dropHealsAt env position eligible (dropMoneyAt env position 90 result)
    IO.println s!"{where_}: {repr (result.drops.map fun drop => (drop.stack.item, drop.stack.count))}"
    compareItems where_ result.drops (array (field record "items"))
    draws := draws + (int (field record "draws")).toNat
    check where_ "random stream" (actualRng result.random)
      (expectedRng ((array (field record "end_rng")).map int) draws)
  return stages.size

def main (args : List String) : IO Unit := do
  let mut stages := 0
  let mut count := 0
  for path in args do
    let samples := array (← IO.ofExcept <| Json.parse (← IO.FS.readFile path))
    let mut stagesFile := 0
    for j in samples do
      stagesFile := stagesFile + (← replayCase j)
    IO.println s!"{path}: {samples.size} cases, {stagesFile} stages"
    stages := stages + stagesFile
    count := count + samples.size
  IO.println s!"{count} cases, {stages} stages matched"
