import Lean4Terria.OriginalForestGuideCrafting
import Std.Data.HashMap

/-!
Replay of the vanilla 1.4.5.8 Guide crafting capture `../cases/crafting.txt` (written by `probe/gc_tolean.py`).

The Lean `State` is built once from the first snapshot (after the first talk) and then chained through every step of
the three parts (the capture's test inputs — `setinv`, `setmouse`, `setguide`, `setfocus`, `place`, `fav` — are applied
to it the same way); it is never reloaded from the capture. Before parts b and c the right-click talk (the guide
dialogue module's job) is taken from the capture and the rest of the state is compared with the capture
(continuity). After every captured step the snapshot is compared field by field: guide item, cursor item, the 58
inventory slots (favorite flags of slots 10 … 14), `focusRecipe`, `numAvailableRecipes`, `availableRecipe` (and that the
rest of the table is zero), `stackSplit`, the click lock, `InGuideCraftMenu`, `playerInventory`, `talkNPC`, the chat
text and the world items (inventory overflow).

The ordinary list without a guide item is computed by `OriginalRecipeCatalog.Catalog.available` with no stations near
(the fixture stands in the open) and the player's inventory.

usage: lean --run GuideCrafting.lean [--mutant NAME] crafting.txt
  mutants (negative controls): refocus-off (no TryRefocusingRecipe), scroll-sign (wheel the other way),
  nonmaterial-ok (context 7 accepts anything), exit-early (dropItemCheck returns the material while the menu flag is
  still set); replay.sh --mutant adds mutated copies of the module
-/

open Lean4Terria
open Lean4Terria.OriginalForestGuideCrafting
open OriginalItems (Stack Inventory)

def int (s : String) : Int := s.toInt?.getD 0
def nat (s : String) : Nat := s.toNat?.getD 0
def f32 (s : String) : Float32 := Float32.ofBits (nat s).toUInt32

def parseItem (s : String) : Option Stack :=
  match s.splitOn ":" with
  | [t, n, p, f] => if nat t == 0 || nat n == 0 then none
      else some { item := (nat t).toUInt16, count := nat n, prefixId := (nat p).toUInt8, favorite := f == "1" }
  | _ => none

def showItem : Option Stack → String
  | none => "0:0:0:0"
  | some s => s!"{s.item}:{s.count}:{s.prefixId}:{if s.favorite then 1 else 0}"

def lineOf (key : String) : OriginalForestGuideDialogue.Line :=
  if key == "-" then .none
  else if key.startsWith "LegacyDialog." then .legacy (nat (key.drop 13).toString)
  else .key key

def tokens (ws : List String) : Std.HashMap String String :=
  ws.foldl (fun m w => match w.splitOn "=" with
    | k :: v :: rest => m.insert k ("=".intercalate (v :: rest))
    | _ => m) {}

/-- The state a snapshot records, as Lean prints it (same key=value form). -/
def stateOf (st : State) (world : Array Stack) (withAvail : Bool) (withItems : Bool) : Std.HashMap String String := Id.run do
  let mut m : Std.HashMap String String := {}
  m := m.insert "guide" (showItem st.guideItem)
  m := m.insert "mouse" (showItem st.mouseItem)
  let inv := (List.range 58).map fun k =>
    let s := st.inventory[k]?.getD none
    -- favorite flags are recorded for slots 10 … 14 only
    let s := if 10 ≤ k && k ≤ 14 then s else s.map fun x => { x with favorite := false }
    showItem s
  m := m.insert "inv" (",".intercalate inv)
  m := m.insert "focus" (toString st.focusRecipe)
  m := m.insert "num" (toString st.numAvailable)
  if withAvail then
    m := m.insert "avail" (if st.numAvailable == 0 then "-" else ",".intercalate (st.available.toList.map toString))
    m := m.insert "tail" (if (st.availableTable.extract st.numAvailable st.availableTable.size).all (· == 0) then "1" else "0")
  m := m.insert "split" (toString st.stackSplit)
  m := m.insert "prevent" (if st.preventCraft then "1" else "0")
  m := m.insert "menu" (if st.inGuideCraftMenu then "1" else "0")
  m := m.insert "open" (if st.playerInventory then "1" else "0")
  m := m.insert "talk" (toString st.dialogue.talkNPC)
  m := m.insert "text" st.dialogue.text.toKey
  if withItems then
    m := m.insert "items" (if world.isEmpty then "-" else ";".intercalate (world.toList.map fun s => s!"{s.item}:{s.count}"))
  return m

def stateFrom (t : Std.HashMap String String) (base : State) : State := Id.run do
  let inv := ((t.getD "inv" "").splitOn ",").toArray.map parseItem
  let num := nat (t.getD "num" "0")
  let avail := ((t.getD "avail" "-").splitOn ",").filterMap (·.toNat?)
  let mut table := Array.replicate base.availableTable.size 0
  for i in [0:avail.length] do table := table.set! i avail[i]!
  let d := { base.dialogue with talkNPC := int (t.getD "talk" "-1"), text := lineOf (t.getD "text" "-") }
  return { base with guideItem := parseItem (t.getD "guide" ""), mouseItem := parseItem (t.getD "mouse" ""),
                     inventory := inv, focusRecipe := int (t.getD "focus" "0"), numAvailable := num,
                     availableTable := table, stackSplit := nat (t.getD "split" "0"),
                     preventCraft := t.getD "prevent" "0" == "1", inGuideCraftMenu := t.getD "menu" "0" == "1",
                     playerInventory := t.getD "open" "0" == "1", dialogue := d }

def mouseOf (ws : List String) : Mouse :=
  match ws with
  | l :: lr :: r :: rr :: rest => { left := l == "1", leftRelease := lr == "1", right := r == "1", rightRelease := rr == "1",
                                    shift := rest.head? == some "1" }
  | _ => {}

def main (args : List String) : IO UInt32 := do
  let (mutant, path) := match args with
    | ["--mutant", m, p] => (some m, p)
    | [p] => (none, p)
    | _ => (none, "")
  if path == "" then IO.eprintln "usage: GuideCrafting.lean [--mutant NAME] crafting.txt"; return 2
  let lines := (← IO.FS.lines path).toList.map (fun l => (l.splitOn " ").filter (· != ""))
  let c := OriginalRecipeCatalog.catalog
  -- fixture
  let mut tile : Int × Int := (5, 3)
  let mut pw : Int := 20
  let mut ph : Int := 42
  let mut npcs : Array OriginalForestGuideDialogue.Npc := #[]
  let mut captured : Array Bool := Array.replicate 6196 false
  let mut retain : List Nat := []
  for l in lines do
    match l with
    | ["fixture", rx, ry, w, h] => tile := (int rx, int ry); pw := int w; ph := int h
    | ["npc", i, a, t, town, x, y, w, h, fw, fh] =>
      npcs := npcs.push { index := nat i, active := a == "1", type := nat t, townNPC := town == "1",
                          body := ⟨f32 x, f32 y, int w, int h⟩, frameWidth := int fw, frameHeight := int fh }
    | "material" :: ts => for t in ts do captured := captured.set! (nat t) true
    | "retain" :: cs => retain := cs.map nat
    | _ => pure ()
  -- Item.material: the catalog-derived table vs every type's real SetDefaults
  let table := materialTable c
  let mut matBad : Array Nat := #[]
  for t in [1:6196] do
    if table[t]! != captured[t]! then matBad := matBad.push t
  IO.println s!"Item.material, 6195 types: {6195 - matBad.size} / 6195 identical{if matBad.isEmpty then "" else s!"; differing types {matBad.toList.take 40}"}"
  let retainOk := (List.range 44).all fun k => retainFavoriteOnMoveAt k == retain.contains k
  IO.println s!"ItemSlot.retainFavoriteOnMoveAt: {if retainOk then "identical" else "DIFFERENT"}"
  -- the slot rules run on the module's own table (compared with the capture just above)
  let material : Nat → Bool := fun t =>
    if mutant == some "nonmaterial-ok" then true else table[t]?.getD false
  let withoutGuide (st : State) : Unit → Array Nat := fun _ =>
    c.available {} (c.owned st.inventory {})
  -- steps
  let mut st : State := {}
  let mut world : Array Stack := #[]
  let mut pos : Float32 × Float32 := (0, 0)
  let mut total := 0
  let mut bad := 0
  let mut firstBad : Array String := #[]
  let mut perKind : Std.HashMap String (Nat × Nat) := {}
  let mut started := false
  let mut lastKind := ""
  let mut lastStep := ""
  for l in lines do
    match l with
    | ["talk", _, talk, key, x, y] =>
      pos := (f32 x, f32 y)
      st := { st with dialogue := { st.dialogue with talkNPC := int talk, text := lineOf key } }
    | "start" :: part :: ws =>
      let t := tokens ws
      if !started then
        st := stateFrom t st
        started := true
      else
        let got := stateOf st world (t.contains "avail") (t.contains "items")
        let diffs := t.toList.filter fun (k, v) => k != "pos" && got.get? k != some v
        total := total + 1
        if !diffs.isEmpty then
          bad := bad + 1
          firstBad := firstBad.push s!"start {part}: {diffs.map (·.1)}"
    | "step" :: k :: _ :: kind :: a =>
      lastKind := kind
      lastStep := k
      let player : OriginalForestGuideDialogue.Player := { body := ⟨pos.1, pos.2, pw, ph⟩ }
      match kind, a with
      | "setinv", [i, t, n] => st := { st with inventory := st.inventory.set! (nat i) (parseItem s!"{t}:{n}:0:0") }
      | "fav", [i] => st := { st with inventory := st.inventory.modify (nat i) fun s => s.map ({ · with favorite := true }) }
      | "setmouse", [t, n] => st := { st with mouseItem := parseItem s!"{t}:{n}:0:0" }
      | "setguide", [t, n] => st := { st with guideItem := parseItem s!"{t}:{n}:0:0", guideToken := st.guideToken + 1 }
      | "setfocus", [f] => st := { st with focusRecipe := int f }
      | "place", [x, y] => pos := ((Float.ofInt (int x)).toFloat32, (Float.ofInt (int y)).toFloat32)
      | "button", _ => st := (craftingButton .classic st).1
      | "guide", ws => st := (guideSlot material (mouseOf ws) st).1
      | "inv", i :: ws => st := (inventorySlot material (nat i) (mouseOf ws) st).1
      | "recipes", _ =>
        st := if mutant == some "refocus-off" then
            let prevFocus := st.focusRecipe
            let st' := updateRecipeList c (withoutGuide st) st
            { st' with focusRecipe := if prevFocus ≥ st'.numAvailable then max 0 ((st'.numAvailable : Int) - 1) else prevFocus }
          else updateRecipeList c (withoutGuide st) st
      | "hover", i :: ws => st := (hoverRecipeButton (nat i) (mouseOf ws) st).1
      | "scroll", [d] => st := scroll (if mutant == some "scroll-sign" then -(int d) else int d) false st
      | "update", [keys] =>
        let st0 := if mutant == some "exit-early" then { st with inGuideCraftMenu := false } else st
        let (st', e) := update (keys.splitOn "+" |>.contains "Inventory")
          (fun d => OriginalForestGuideDialogue.updateClose tile.1 tile.2 player npcs d) st0
        st := if mutant == some "exit-early" then { st' with inGuideCraftMenu := st.inGuideCraftMenu } else st'
        if let some o := e.overflow then world := world.push o
      | "draw", _ => st := interfaceLogic3 false (drawTick st)
      | "drawinv", _ =>
        let (st', e) := drawInventoryGuideExit st
        st := st'
        if let some o := e.overflow then world := world.push o
      | "items", _ => pure ()
      | "clearitems", _ => world := #[]
      | _, _ => IO.eprintln s!"unknown step {l}"; return 2
    | "out" :: k :: ws =>
      let t := tokens ws
      let got := stateOf st world (t.contains "avail") (t.contains "items")
      let diffs := t.toList.filter fun (key, v) => key != "pos" && got.get? key != some v
      total := total + 1
      let (n, b) := perKind.getD lastKind (0, 0)
      if diffs.isEmpty then perKind := perKind.insert lastKind (n + 1, b)
      else
        bad := bad + 1
        perKind := perKind.insert lastKind (n + 1, b + 1)
        if firstBad.size < 6 then
          let detail := ", ".intercalate (diffs.take 3 |>.map fun (key, v) =>
            s!"{key}: lean {(got.getD key "?").take 120} original {v.take 120}")
          firstBad := firstBad.push (s!"step {k} ({lastKind}): " ++ detail)
    | _ => pure ()
  for (k, (n, b)) in perKind.toList.mergeSort (fun a b => a.1 ≤ b.1) do
    IO.println s!"{k}: {n - b} / {n} snapshots identical"
  for m in firstBad do IO.println s!"  first difference: {m}"
  let allOk := bad == 0 && matBad.isEmpty && retainOk
  IO.println s!"TOTAL {total - bad} / {total} snapshots identical{if matBad.isEmpty then "" else " (material table differs)"}"
  return if allOk then 0 else 1
