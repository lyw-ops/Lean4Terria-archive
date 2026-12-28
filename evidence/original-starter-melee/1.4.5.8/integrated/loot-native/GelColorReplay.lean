import Lean4Terria.OriginalCombat.Loot
import Lean4Terria.OriginalChests

open Lean4Terria

def main : IO Unit := do
  let slime : OriginalGreenSlime.Slime := { position := ⟨32959.5, 4719⟩ }
  let drops := (OriginalCombat.Loot.roll {} slime (UnifiedRandom.seed 42)).drops
  let some gel := drops.find? (·.stack.item == 23) | throw (IO.userError "Missing gel")
  let expected := some (0x00dc2864 : UInt32)
  unless gel.stack.color == expected do throw (IO.userError "Incorrect death drop color")
  let body : OriginalPlayerCollision.Body := { position := gel.position, velocity := ⟨0, 0⟩ }
  let pickup := OriginalItems.grabInto body false false (Array.replicate 58 none) #[] #[some gel]
  let some carried := pickup.carried[49]! | throw (IO.userError "Missing carried gel")
  let chestRoundTrip := OriginalChests.stack? (OriginalChests.ofStack carried)
  unless carried.color == expected && chestRoundTrip == some carried do
    throw (IO.userError "Gel lost its runtime color")
  IO.println "Matched vanilla green gel across death, pickup and runtime chest conversion."
