import Lean
import Lean4Terria.OriginalMining
import Lean4Terria.OriginalTileRules

open Lean Lean4Terria.OriginalMining
open Lean4Terria.OriginalCollision (Grid)
open Lean4Terria.OriginalWorld (Tile)

structure Sample where
  tile : Option Nat
  liquid : Nat
  kind : Nat
  damage : Nat
  drops : Array (Array Nat)
  deriving FromJson, Repr, BEq, Inhabited

structure Support where
  type : Nat
  frameX : Int
  frameY : Int
  deriving FromJson

structure Trace where
  name : String
  x : Nat
  y : Nat
  tile : Nat
  ceiling : Option Support
  ops : Array Nat
  results : Array Sample
  deriving FromJson

structure Fixture where
  raw : Array (Array Nat)
  cases : Array Trace
  deriving FromJson

private def world : Grid :=
  { width := 4200, height := 1200, tileAt := fun _ _ => default
    rules := Lean4Terria.OriginalTileRules.collision }

private def rules : WorldRules := { surface := 323 }

private def worldOfTrace (trace : Trace) (current : Tile) : Grid :=
  { world with tileAt := fun x y =>
      if x != trace.x then default
      else if y == trace.y then current
      else if y + 1 == trace.y then
        match trace.ceiling with
        | none => default
        | some top => { id := some top.type.toUInt16, frame := some (top.frameX, top.frameY) }
      else default }

private def checkRaw (rows : Array (Array Nat)) : IO Nat := do
  let mut failed := 0
  for r in rows do
    let cell : Cell := ⟨r[0]!, r[1]!⟩
    let tile : Tile := { id := some r[2]!.toUInt16, frame := some (0, r[3]!) }
    let actual := pickDamage world rules cell tile r[4]!
    if actual != r[5]! then
      failed := failed + 1
      if failed < 12 then IO.eprintln s!"raw {r}: got {actual}"
  IO.println s!"Pick damage: {rows.size - failed}/{rows.size}"
  return failed

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "Usage: compare mining_reference.json")
  let raw ← IO.FS.readFile path
  let fixture : Fixture ← IO.ofExcept ((Json.parse raw >>= fromJson?) |>.mapError IO.userError)
  let rawFailures ← checkRaw fixture.raw
  let mut failed := 0
  let mut count := 0
  let mut ownDropChecks := 0
  for trace in fixture.cases do
    let cell : Cell := ⟨trace.x, trace.y⟩
    let mut tile : Tile := { id := some trace.tile.toUInt16, frame := some (0, 0) }
    let mut cache : HitCache := {}
    for h : i in [:trace.ops.size] do
      let op := trace.ops[i]
      let grid := worldOfTrace trace tile
      let mut drops := #[]
      if op == 0 then
        cache := cache.prune grid
      else
        let result := hitGround grid rules cache cell op
        cache := result.cache
        tile := result.changed.getD tile
        if let some item := result.drop then drops := #[#[item.toNat, 1]]
      let liquid := tile.liquid.map (fun x => x.amount.toNat) |>.getD 0
      let sample : Sample := {
        tile := tile.id.map (·.toNat), liquid, kind := if liquid != 0 then 1 else 0
        damage := cache.damage cell, drops }
      let expected := trace.results[i]!
      count := count + 1
      if trace.ceiling.isNone then ownDropChecks := ownDropChecks + 1
      let expected := if trace.ceiling.isSome then { expected with drops := #[] } else expected
      let actual := if trace.ceiling.isSome then { sample with drops := #[] } else sample
      if actual != expected then
        failed := failed + 1
        if failed ≤ 30 then IO.eprintln s!"{trace.name}/{i}: expected {repr expected}, got {repr sample}"
  IO.println s!"PickTile and Prune: {count - failed}/{count} in {fixture.cases.size} consecutive traces"
  IO.println s!"{ownDropChecks} states checked emitted items; support cases checked target and cache"
  unless rawFailures + failed == 0 do throw (IO.userError "Mining comparison failed")
