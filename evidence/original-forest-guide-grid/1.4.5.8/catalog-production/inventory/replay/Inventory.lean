import Lean4Terria.OriginalInventoryItemDrawing

/-!
Replay of vanilla `ItemSlot.Draw` calls (`../cases/inv.txt`, `probe/inv_capture.py`) against
`OriginalInventoryItemDrawing.slotItemSprites`, in capture order with one `CoinSlots` state carried across all calls (as
vanilla's static `CoinSlot` entries are) and `CoinSlots.updateAnims` where the capture ran `CoinSlot.UpdateSlotAnims`
(before each coin frame). Compared: every sprite after the slot background (vanilla's leading `Images/Inventory_Back*`
draws), all 16 `SpriteInfo` fields, in order.

usage: lean --run Inventory.lean Terraria.exe casesdir(catalog-production/cases) invcasesdir fontsdir
-/

open Lean4Terria
open Lean4Terria.OriginalInventoryItemDrawing
open Lean4Terria.OriginalForestGuideCraftGridCatalog
open Lean4Terria.OriginalForestGuideCraftGridLayout
open Lean4Terria.OriginalForestChatLayout (Sprite Font Color white)

def nat (s : String) : Nat := s.toNat?.getD 0
def int (s : String) : Int := s.toInt?.getD 0
def f32 (s : String) : Float32 := Float32.ofBits (nat s).toUInt32

def spriteFields (s : Sprite) : List String :=
  [s.tex] ++ ([s.sourceX, s.sourceY, s.sourceW, s.sourceH, s.destX, s.destY, s.destW, s.destH, s.originX, s.originY,
    s.rotSin, s.rotCos, s.depth].map fun f => toString f.toBits.toNat) ++ [toString s.color.toNat, toString s.effects]

def main (args : List String) : IO UInt32 := do
  let [exe, cases, invCases, fonts] := args | IO.eprintln "usage: Inventory.lean Terraria.exe cases invcases fonts"; return 2
  let dict ← IO.ofExcept ((OriginalResidentText.load (← IO.FS.readBinFile exe)).mapError fun e => IO.userError (toString e))
  let te := OriginalResidentText.env dict { playerName := "", worldName := "" }
  let mouseText := Font.parse "Fonts/Mouse_Text" (← IO.FS.readFile s!"{fonts}/mouse_text.txt")
  let itemStack := Font.parse "Fonts/Item_Stack" (← IO.FS.readFile s!"{fonts}/item_stack.txt")
  let mut textures : Std.HashMap String (Nat × Nat) := {}
  for l in ← IO.FS.lines s!"{cases}/textures.txt" do
    let ["tex", n, w, h] := l.splitOn " " | continue
    textures := textures.insert n (nat w, nat h)
  let built ← match build OriginalRecipeCatalog.catalog dict te mouseText itemStack textures with
    | .ok b => pure b
    | .error e => IO.eprintln s!"build: {e}"; return 1
  -- texture sizes for any item type (the inventory holds items no recipe reaches) and the inventory UI art
  -- the helpers the desktop uses: sizes for the inventory art and any item, visuals from the live clock
  let mut sizes : Std.HashMap String (Nat × Nat) := {}
  let mut wanted := inventoryTextures
  for t in [1:6196] do
    if let .ok names := itemTextures built.defs t then wanted := wanted ++ names
  for n in wanted do
    if let some v := textures[n]? then sizes := sizes.insert n v
  let cat := withSizes built sizes
  let visual := visualFor built sizes
  let lines ← IO.FS.lines s!"{invCases}/inv.txt"
  let mut states : Std.HashMap Nat OriginalItemIcon.IconRuntime := {}
  let mut pos : Float32 × Float32 := (0, 0)
  let mut coins : CoinSlots := {}
  let mut draws := 0
  let mut bad := 0
  let mut sprites := 0
  let mut badSprites := 0
  let mut perKind : Std.HashMap String (Nat × Nat) := {}
  let mut first : Array String := #[]
  let mut i := 0
  while i < lines.size do
    match lines[i]!.splitOn " " with
    | ["state", k, r, g, b, fade, ess, misc, gt] =>
      states := states.insert (nat k) { discoR := int r, discoG := int g, discoB := int b, gFade := nat fade,
                                        essScale := f32 ess, miscCounter := int misc, globalTimeWrappedHourly := f32 gt }
      i := i + 1
    | ["pos", x, y] => pos := (f32 x, f32 y); i := i + 1
    | ["draw", kind, ctx, slot, sc, light, st, frame, delays, inv, _fav, mouse, n] =>
      let want := ((lines.extract (i + 1) (i + 1 + nat n)).map fun l => (l.splitOn " ").drop 1).filter
        fun w => !(w.head?.getD "").startsWith "Images/Inventory_Back"
      i := i + 1 + nat n
      draws := draws + 1
      sprites := sprites + want.size
      let invSlots : Array (Option SlotItem) := Id.run do
        let mut a := Array.replicate 59 none
        if inv != "-" then
          for e in inv.splitOn "," do
            match e.splitOn ":" with
            | [k, t, c] => a := a.set! (nat k) (some ⟨nat t, nat c⟩)
            | _ => pure ()
        return a
      let (pd, pdt, mpd) := match delays.splitOn ":" with
        | [a, b, c] => (int a, int b, int c) | _ => (0, 0, 0)
      let item : Option SlotItem := if nat ctx == 21 then
          (match mouse.splitOn ":" with | [t, c] => some ⟨nat t, nat c⟩ | _ => none)
        else invSlots[nat slot]!
      let lightColor : Color := match light.splitOn ":" with
        | [r, g, b, a] => Color.mk' (int r) (int g) (int b) (int a)
        | _ => transparent
      if kind == "coins" && nat slot == 50 then coins := coins.updateAnims
      let d : SlotDraw := { context := nat ctx, slot := nat slot, x := pos.1, y := pos.2, scale := f32 sc,
                            light := lightColor, item,
                            player := { inventory := invSlots, selectedItem := 0, potionDelay := pd,
                                        potionDelayTime := pdt, manaPotionDelay := mpd } }
      let c := { cat with icons := states.getD (nat st) {} }
      let ok ← match slotItemSprites c built.defs visual coins d with
        | .error e =>
          if first.size < 8 then first := first.push s!"{kind} ctx {ctx} slot {slot} frame {frame}: boundary {e}"
          badSprites := badSprites + want.size
          pure false
        | .ok (got, coins') =>
          coins := coins'
          let got := got.map spriteFields
          let mut diffs := 0
          for k in [0:max got.size want.size] do
            if got[k]? != want[k]? then diffs := diffs + 1
          badSprites := badSprites + diffs
          if diffs > 0 && first.size < 8 then
            let k := ((List.range (max got.size want.size)).find? (fun k => got[k]? != want[k]?)).getD 0
            first := first.push s!"{kind} ctx {ctx} slot {slot} frame {frame} st {st}: sprite {k}/{got.size}/{want.size} {got[k]?} vs {want[k]?}"
          pure (diffs == 0)
      let (n0, b0) := perKind.getD kind (0, 0)
      perKind := perKind.insert kind (n0 + 1, b0 + (if ok then 0 else 1))
      if !ok then bad := bad + 1
    | _ => i := i + 1
  for (k, (n0, b0)) in perKind.toList.mergeSort (fun a b => a.1 ≤ b.1) do
    IO.println s!"{k}: {n0 - b0} / {n0} ItemSlot.Draw calls identical"
  IO.println s!"slot item sprites: {sprites - badSprites} / {sprites} identical (all 16 SpriteInfo fields, in order)"
  for m in first do IO.println s!"  first difference: {m}"
  IO.println s!"TOTAL {if bad == 0 then "identical" else "DIFFERENCES"} ({draws - bad} / {draws} calls)"
  return if bad == 0 then 0 else 1
