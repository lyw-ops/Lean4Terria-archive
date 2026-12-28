import Lean4Terria.OriginalCrafting
import Lean4Terria.OriginalSession
import Lean4Terria.OriginalWorldExport

open Lean4Terria
open OriginalItems (Inventory Stack)
open OriginalWorld (Archive Chest)

private def check (ok : Bool) (message : String) : IO Unit :=
  unless ok do throw (IO.userError message)

private def chest (chests : Array Chest) (index : Nat) : IO Chest := do
  let some value := chests[index]? | throw (IO.userError s!"missing chest {index}")
  return value

private def checkRanges (archive : Archive) (table : Array Chest) (path : String) : IO Unit := do
  let rows := (← IO.FS.readFile ⟨path⟩).splitOn "\n" |>.filter (!·.isEmpty)
  for row in rows do
    let [mode, xb, yb, i, expect] := (row.splitOn ",").map (·.toNat?.getD 0)
      | throw (IO.userError s!"Malformed reference {row}")
    let c ← chest table i
    let position := ⟨Float32.ofBits xb.toUInt32, Float32.ofBits yb.toUInt32⟩
    let actual := if mode == 0 then OriginalChests.inCraftingRange position c
      else OriginalChests.inOpenRange archive.terrain { position, velocity := ⟨0, 0⟩ } c
    check (actual == (expect == 1)) s!"Mismatched {row}: {position.x},{position.y} produced {actual}"
  IO.println s!"{rows.length}/{rows.length} native chest boundary and auto-close positions match"

private def replaceChest (chests : Array Chest) (index : Nat) (f : Chest → Chest) : IO (Array Chest) := do
  let current ← chest chests index
  return chests.set! index (f current)

def main (args : List String) : IO Unit := do
  let [world, fixture, destination] := args | throw (IO.userError "Verify WORLD NATIVE_CSV OUTPUT")
  let destination : System.FilePath := ⟨destination⟩
  let data ← IO.FS.readBinFile ⟨world⟩
  let archive ← IO.ofExcept (OriginalWorld.decodeArchive data |>.mapError IO.userError)
  let chests ← IO.ofExcept (archive.readChests.mapError IO.userError)
  let state ← IO.ofExcept ((OriginalSession.start archive.terrain).mapError IO.userError)
  checkRanges archive chests fixture
  let inventory := (Array.replicate 50 none).set! 2 (some (.ofItem 9 9))
  let state := { state with inventory, chests }
  let position := ⟨32880, 4694⟩
  let state := { state with player.body.position := position }
  let choices (s : OriginalSession.State) (useNearby : Bool) :=
    OriginalCrafting.available s.terrain s.player.body s.carriedItems s.chests (s.craftingChests useNearby)
  let materials := state.craftingChests true
  check (materials == #[126] && (state.craftingChests false).isEmpty) "Seed42's forest chest eligibility"
  check (!(choices state false).any (·.index == 1014)) "Craft toggle off"
  let some choice := (choices state true).find? (·.index == 1014)
    | throw (IO.userError "The nearby chest did not enable a work bench.")
  let result := OriginalCrafting.craft state.carriedItems state.mouseItem choice 1 chests materials
  let updated ← chest result.chests 126
  check (result.crafted && result.mouseItem == some (.ofItem 36) && result.inventory[2]?.join.isNone &&
    (updated.items[7]?.join).any (·.count == 78)) "Native nearby chest consumption"
  IO.println "The native seed42 bench case consumed 9 carried wood and 1 chest wood."
  let state := { state with coinAndAmmo := state.coinAndAmmo.set! 4 (some (.ofItem 9 2)) }
  let extra := OriginalCrafting.craft state.carriedItems state.mouseItem choice 1 chests materials
  check (extra.crafted && extra.inventory[54]?.join == some (.ofItem 9) &&
    extra.chests == chests) "Carry slots 50–57 precede any world chest"
  let items := (updated.items.set! 8 (some ⟨3509, 1, 15⟩)).set! 9 (some ⟨58, 1, 0⟩)
  let candidate := { updated with name := "Lean测试", items }
  let extraChests ← replaceChest result.chests 126 (fun _ => candidate)
  archive.exportCopy state.terrain (destination / "crafted.wld") (some result.chests)
  archive.exportCopy state.terrain (destination / "named.wld") (some extraChests)
  archive.exportCopy state.terrain (destination / "untouched.wld") (some chests)
  let actual := (← IO.FS.readBinFile (destination / "named.wld"))
  let read ← IO.ofExcept ((OriginalWorld.decodeArchive actual >>= Archive.readChests).mapError IO.userError)
  let expected ← replaceChest extraChests 126 fun chest => { chest with items := chest.items.set! 9 none }
  check (read == expected) "The native chest round-trip didn't match exact stack, prefix, and names."
  let chestExample ← chest chests 21
  let near := OriginalChests.craftingSources archive.terrain ⟨51408, 9622⟩ chests none true
  check (near == #[21,24]) s!"Dresser sources with locked chests nearby disagreed: {near}"
  let withOpen := OriginalChests.craftingSources archive.terrain ⟨51408, 9622⟩ chests (some 24) true
  check (withOpen == #[24,21]) "The open chest must be first and included once."
  let target := ⟨chestExample.x.toNat + 2, chestExample.y.toNat⟩
  let body : OriginalPlayerCollision.Body := {position := ⟨51488, 9622⟩, velocity := ⟨0, 0⟩}
  check (OriginalChests.atTarget archive.terrain chests body target == some 21) "Dresser top row wasn't interactive."
  check ((OriginalChests.atTarget archive.terrain chests body {target with y := target.y + 1}).isNone)
    "Dresser bottom row must not open storage."
  IO.println "Coin/ammo precede chest. Lock exclusion, open-chest order, and dresser row checks passed."
