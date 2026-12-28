import Lean.Data.Json
import Lean4Terria.OriginalBestiaryProgress
open Lean Lean4Terria OriginalBestiaryProgress

/-! Replay: the embedded database is checked against the real `Main.BestiaryDB` dump; every fixture's bestiary section is
parsed and scored by Lean from its own bytes, and CompletionPercent (Single bits), the Single sum, the entry total and the
derived `NPC.cavernMonsterType` are compared with the original methods' results. -/

private def a (j : Json) := j.getArr?.toOption.getD #[]
private def n (j : Json) := j.getNat?.toOption.getD 0
private def i (j : Json) := j.getInt?.toOption.getD 0
private def b (j : Json) := j.getBool?.toOption.getD false
private def s (j : Json) := j.getStr?.toOption.getD ""
private def f := Json.getObjValD
private def check [BEq α] [Repr α] (label : String) (x y : α) : IO Unit := do
  unless x == y do throw (IO.userError s!"{label}: Lean {repr x}, original {repr y}")

private def b64 (str : String) : ByteArray := Id.run do
  let val (c : Char) : Option Nat :=
    if 'A' ≤ c && c ≤ 'Z' then some (c.toNat - 'A'.toNat)
    else if 'a' ≤ c && c ≤ 'z' then some (c.toNat - 'a'.toNat + 26)
    else if '0' ≤ c && c ≤ '9' then some (c.toNat - '0'.toNat + 52)
    else if c == '+' then some 62 else if c == '/' then some 63 else none
  let mut out := ByteArray.empty
  let mut acc := 0
  let mut bits := 0
  for c in str.toList do
    if let some v := val c then
      acc := acc * 64 + v
      bits := bits + 6
      if bits ≥ 8 then
        bits := bits - 8
        out := out.push (acc / 2 ^ bits).toUInt8
        acc := acc % 2 ^ bits
  return out

private partial def providerOf (j : Json) : Provider :=
  match s (f j "kind") with
  | "CommonEnemyUICollectionInfoProvider" => .common (s (f j "_persistentIdentifierToCheck")) (b (f j "_quickUnlock")) (i (f j "_killCountNeededToFullyUnlock"))
  | "CritterUICollectionInfoProvider" => .critter (s (f j "_persistentIdentifierToCheck"))
  | "TownNPCUICollectionInfoProvider" => .town (s (f j "_persistentIdentifierToCheck"))
  | "GoldCritterUICollectionInfoProvider" => .gold (s (f j "_goldCritterPersistentId")) ((a (f j "_normalCritterPersistentId")).map s)
  | "HighestOfMultipleUICollectionInfoProvider" => .highest (n (f j "_mainProviderIndex")) ((a (f j "_providers")).map providerOf)
  | _ => .salamander (s (f j "_persistentIdentifierToCheck")) (i (f j "_killCountNeededToFullyUnlock"))

def main (args : List String) : IO Unit := do
  let [path, fixturePath] := args | throw (IO.userError "expected native JSON and fixtures JSON")
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let inputs ← IO.ofExcept (Json.parse (← IO.FS.readFile fixturePath))
  let db := f data "database"
  let native := (a (f db "entries")).map providerOf
  check "database size" Database.entries.size native.size
  for k in [:native.size] do
    check s!"database entry {k}" (reprStr Database.entries[k]!) (reprStr native[k]!)
  check "gold credit ids" Database.goldCreditIds ((a (f db "goldCredits")).map s)
  for c in a (f db "credit") do
    let id := n (f c "netId")
    if 494 ≤ id && id ≤ 506 then
      check s!"cavern credit {id}" (Database.cavernCreditIds.find? (·.1 == id) |>.map (·.2)) (some (s (f c "id")))
  IO.println s!"PASS embedded database equals the real Main.BestiaryDB ({native.size} entries) and credit tables"
  let declared := a (f inputs "fixtures")
  let natives := a (f data "fixtures")
  check "fixture count" declared.size natives.size
  let mut count := 0
  let mut errors := 0
  let mut distinct : Array Nat := #[]
  let mut states : Array Nat := #[]
  for k in [:natives.size] do
    let fx := declared[k]!
    let nat := natives[k]!
    let name := s (f fx "name")
    check s!"{name} fixture identity" name (s (f nat "name"))
    let worldId := i (f fx "worldId")
    check s!"{name} NPC.cavernMonsterType" (cavernMonsterType worldId) ((a (f nat "cavern")).map fun row => (a row).map n)
    let parsed := parseSection (b64 (s (f fx "section")))
    check s!"{name} Load failure" (match parsed with | .error _ => true | .ok _ => false) (f nat "error" != Json.null)
    if let .ok t := parsed then
      let r := progressReport t worldId
      let rep := f nat "report"
      check s!"{name} entries total" r.total (n (f rep "total"))
      check s!"{name} CompletionAmountTotal bits" (Float32.ofNat r.amount).toBits (n (f rep "amount")).toUInt32
      check s!"{name} CompletionPercent bits" r.percent.toBits (n (f rep "percent")).toUInt32
      let cavern := cavernMonsterType worldId
      let nativeStates := (a (f nat "states")).map n
      check s!"{name} per-entry state count" Database.entries.size nativeStates.size
      for k in [:Database.entries.size] do
        check s!"{name} entry {k} UnlockState (exact 0..4)" (unlockState t cavern Database.entries[k]!) nativeStates[k]!
      for sv in nativeStates do
        if !states.contains sv then states := states.push sv
      if !distinct.contains r.amount then distinct := distinct.push r.amount
    else errors := errors + 1
    count := count + 1
  IO.println s!"PASS {count} fixtures ({errors} native load failures reproduced); {distinct.size} distinct unlock counts; exact per-entry UnlockState values seen {states.qsort (· < ·)} compared for all {Database.entries.size} entries of each loaded fixture; CompletionPercent compared bit for bit"
