import Lean.Data.Json
import Lean4Terria.OriginalItemSorting

/-! Replays original 1.4.5.8 Sort Items results slot by slot.
usage: lake env lean --run CheckSort.lean [--control-ignore-multipliers | --control-reverse-layers]
         [--flags item_flags.json] results.json ...
Each case holds the slots the original game held before and after the button
(`[slot, type, stack, prefix, favorite]`), the player's damage multipliers and,
for the inventory button, the coins it spawned. -/

open Lean Lean4Terria
open OriginalItems (Inventory Stack)
open OriginalItemSorting

private def slotsOf (value : Json) (count : Nat) : IO Inventory := do
  let mut slots : Inventory := Array.replicate count none
  for row in ← IO.ofExcept value.getArr? do
    let values ← IO.ofExcept ((← IO.ofExcept row.getArr?).mapM Json.getNat?)
    let #[index, item, count, prefixId, favorite] := values
      | throw (IO.userError s!"Invalid slot {row}")
    if index ≥ slots.size then throw (IO.userError s!"Slot {index} is outside {count}")
    slots := slots.set! index (some ⟨item.toUInt16, count, prefixId.toUInt8, favorite == 1⟩)
  return slots

private def float32Of (value : Json) : IO Float32 := do
  match value with
  | .str "NaN" => return (0 : Float32) / 0
  | .str "Infinity" => return (1 : Float32) / 0
  | .str "-Infinity" => return (-1 : Float32) / 0
  | _ =>
    let n ← IO.ofExcept value.getNum?
    return Float.toFloat32 n.toFloat

private def showSlot (slot : Option Stack) : String :=
  match slot with
  | none => "·"
  | some s => s!"{s.item}x{s.count}" ++ (if s.prefixId != 0 then s!"p{s.prefixId}" else "") ++
      (if s.favorite then "*" else "")

private def checkFlags (path : String) : IO Bool := do
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let column (name : String) : IO (Array Nat) := do
    (← IO.ofExcept (data.getObjValD name).getArr?).mapM fun v => IO.ofExcept v.getNat?
  let ammo ← column "ammo"
  let fits ← column "fitsAmmoSlot"
  let stacks ← column "maxStack"
  let canFill ← column "canFillEmptyAmmoSlot"
  let mut bad := 0
  for t in [:ammo.size] do
    let item := t.toUInt16
    let ok := (OriginalItemStats.hasAmmoType item == (ammo[t]! == 1)) &&
      (OriginalItemStats.fitsAmmoSlot item == (fits[t]! == 1) || t == 0) &&
      OriginalItemStats.maxStack item == stacks[t]! &&
      canFillEmptyAmmoSlot item == (canFill[t]! == 1)
    if !ok then
      bad := bad + 1
      if bad ≤ 10 then IO.println s!"flag mismatch for type {t}"
  IO.println s!"item flags: {ammo.size - bad}/{ammo.size} types agree (Item.ammo != 0, FitsAmmoSlot, maxStack, CanFillEmptyAmmoSlot)"
  return bad == 0

def main (args : List String) : IO UInt32 := do
  let mut failed := 0
  let mut cases := 0
  let mut slots := 0
  let mut slotsOk := 0
  let mut args := args
  -- negative controls: a wrong port must fail these cases
  let control := if args.head? == some "--control-ignore-multipliers" then 1
    else if args.head? == some "--control-reverse-layers" then 2 else 0
  if control != 0 then args := args.drop 1
  if args.head? == some "--flags" then
    if !(← checkFlags args[1]!) then failed := failed + 1
    args := args.drop 2
  if infos.size != Data.itemCount then
    IO.println s!"data has {infos.size} records, expected {Data.itemCount}"
    return 1
  for path in args do
    let data ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
    let mut fileCases := 0
    let mut fileFailed := 0
    for c in ← IO.ofExcept data.getArr? do
      let name ← IO.ofExcept (c.getObjValAs? String "name")
      let kind ← IO.ofExcept (c.getObjValAs? String "kind")
      let size ← IO.ofExcept (c.getObjValAs? Nat "size")
      let m ← (← IO.ofExcept (c.getObjValD "multipliers").getArr?).mapM float32Of
      let multipliers : DamageMultipliers := ⟨m[0]!, m[1]!, m[2]!, m[3]!⟩
      let before ← slotsOf (c.getObjValD "before") size
      let expected ← slotsOf (c.getObjValD "after") size
      let (actual, drops) :=
        if control == 1 then
          if kind == "inventory" then sortInventory {} before else (sortChest {} before, #[])
        else if control == 2 && kind != "inventory" then
          (sortWith (layerOrder multipliers).reverse (fun _ => false) before, #[])
        else if kind == "inventory" then sortInventory multipliers before
        else (sortChest multipliers before, #[])
      let mut ok := true
      for k in [:size] do
        slots := slots + 1
        if actual[k]! == expected[k]! then slotsOk := slotsOk + 1
        else
          if ok && control == 0 then IO.println s!"FAIL {name}"
          ok := false
          if control == 0 then
            IO.println s!"  slot {k}: lean {showSlot actual[k]!} original {showSlot expected[k]!}"
      if kind == "inventory" then
        let want ← (← IO.ofExcept (c.getObjValD "drops").getArr?).mapM fun d => do
          let d ← IO.ofExcept d.getArr?
          return (← IO.ofExcept d[0]!.getNat?, ← IO.ofExcept d[1]!.getNat?)
        let got := drops.map fun s => (s.item.toNat, s.count)
        if got != want then
          ok := false
          IO.println s!"FAIL {name}: spawned coins lean {got} original {want}"
      cases := cases + 1
      fileCases := fileCases + 1
      if !ok then
        failed := failed + 1
        fileFailed := fileFailed + 1
    IO.println s!"{path}: {fileCases - fileFailed}/{fileCases} cases match"
  IO.println s!"total: {cases - failed}/{cases} cases, {slotsOk}/{slots} slots match"
  return if failed == 0 then 0 else 1
