import Lean4Terria.OriginalDesktopGuideGrid

/-!
Replay of the vanilla 1.4.5.8 crafting-grid capture `../cases/grid.txt` (written by `probe/gg_tolean.py`) against
`Lean4Terria.OriginalForestGuideCraftGridLayout`, the fonts parsed from `../cases/fonts/*.txt` (the XNB rows the desktop
loads at run time).

For every captured frame (in order: each `open` starts the window afresh, each `reopen` reopens the closed window
from the carried state, then the frames run on the carried state) the Lean `frame` gets the same input (backbuffer, UI
scale, mouse, left button, wheel, guide item and its object identity, Main.availableRecipe, the text events and held
keys) and is compared with what vanilla queued and left: every sprite's 16 fields bit for bit in order, the selected
recipe, Main.focusRecipe, mouseInterface, the hovered item, the list's scissor rectangle (while open), the scroll
position, the entry counts, items per line, the title, the search box writing / its search text, scrollbar dragging,
whether the window is open, Main.craftingHide, and Main._preventCraftingBecauseClickWasUsedToChangeFocusedRecipe on
the frames that write it. Also checked once per item: the generic Item.GetAlpha /
GetColor against vanilla's for White and DisabledSlotColor.

usage: lean --run GridLayout.lean grid.txt fontsdir   (negative controls: replay.sh --mutant builds mutated module copies)
-/

open Lean4Terria.OriginalForestGuideCraftGridLayout
open Lean4Terria.OriginalForestChatLayout (Sprite Font Color white)

def unhex (s : String) : String :=
  if s == "-" then "" else Id.run do
    let cs := s.toList.toArray
    let hexv (c : Char) : Nat := if c.isDigit then c.toNat - 48 else c.toNat - 87
    let mut bytes : ByteArray := .empty
    for i in [0:cs.size / 2] do
      bytes := bytes.push (hexv cs[2 * i]! * 16 + hexv cs[2 * i + 1]!).toUInt8
    return (String.fromUTF8? bytes).getD ""

def nat (s : String) : Nat := s.toNat?.getD 0
def int (s : String) : Int := s.toInt?.getD 0
def f32 (s : String) : Float32 := Float32.ofBits (nat s).toUInt32

def spriteFields (s : Sprite) : List String :=
  [s.tex] ++ ([s.sourceX, s.sourceY, s.sourceW, s.sourceH, s.destX, s.destY, s.destW, s.destH, s.originX, s.originY,
    s.rotSin, s.rotCos, s.depth].map fun f => toString f.toBits.toNat) ++ [toString s.color.toNat, toString s.effects]

def parseStack (s : String) : Option Lean4Terria.OriginalItems.Stack := do
  let [t, n, p, f] := s.splitOn ":" | none
  return { item := (nat t).toUInt16, count := nat n, prefixId := (nat p).toUInt8, favorite := f == "1" }

def parseInventory (s : String) : Lean4Terria.OriginalItems.Inventory :=
  ((s.splitOn ",").map parseStack).toArray

def main (args : List String) : IO UInt32 := do
  let (path, fonts) := match args with
    | [p, f] => (p, f)
    | _ => ("", "")
  if path == "" then IO.eprintln "usage: GridLayout.lean grid.txt fontsdir"; return 2
  let mouseText := Font.parse "Fonts/Mouse_Text" (← IO.FS.readFile s!"{fonts}/mouse_text.txt")
  let itemStack := Font.parse "Fonts/Item_Stack" (← IO.FS.readFile s!"{fonts}/item_stack.txt")
  let lines ← IO.FS.lines path
  let mut textures : Std.HashMap String (Nat × Nat) := {}
  let mut items : Std.HashMap Nat ItemVisual := {}
  let mut recipes : Std.HashMap Nat Recipe := {}
  let mut lang : Std.HashMap String String := {}
  let mut bridgeCases : Std.HashMap String (Array String) := {}
  let mut alphaChecks := 0
  let mut alphaBad : Array String := #[]
  for l in lines do
    match l.splitOn " " with
    | "bridge" :: tag :: fields => bridgeCases := bridgeCases.insert tag fields.toArray
    | ["tex", n, w, h] => textures := textures.insert n (nat w, nat h)
    | ["lang", k, v] => lang := lang.insert k (unhex v)
    | ["item", t, w, h, c, a, nm, sp, an, vaw, vad, vcw, vcd] =>
      let it : ItemVisual := { type := nat t, texW := nat w, texH := nat h, color := Color.ofPacked (nat c).toUInt32,
                               alpha := nat a, name := unhex nm, special := if sp == "-" then none else some (unhex sp),
                               animation := match an.splitOn ":" with
                                 | [n, f, pp] => some (nat n, nat f, pp == "1")
                                 | _ => none }
      items := items.insert it.type it
      -- the generic formula is checked on the items the module draws (it refuses the special ones: ItemVisual.check)
      if (ItemVisual.check it).toBool then
        for (lean, v) in [(getAlpha it white, vaw), (getAlpha it disabledSlotColor, vad), (getColor it white, vcw),
                          (getColor it disabledSlotColor, vcd)] do
          alphaChecks := alphaChecks + 1
          if lean.packed.toNat != nat v then alphaBad := alphaBad.push s!"item {t}: {repr lean} vs {v}"
    | ["recipe", i, c, n, req, fits, mats, lines] =>
      let ms := if mats == "-" then #[] else ((mats.splitOn ",").map fun m => match m.splitOn ":" with
        | [a, b] => (nat a, nat b)
        | _ => (0, 0)).toArray
      let rc : Recipe := { index := nat i, create := nat c, createStack := nat n, requirements := unhex req,
                           fits := (fits.toList.map (· == '1')).toArray, materials := ms,
                           searchLines := if lines == "-" then #[] else ((lines.splitOn ",").map unhex).toArray }
      recipes := recipes.insert (nat i) rc
    | _ => pure ()
  let cat : Catalog := { recipes, items, textures, mouseText, itemStack, title := lang.getD "title" "",
                         guideEmpty := lang.getD "guideEmpty" "", guideShowing := lang.getD "guideShowing" "", searchHint := lang.getD "searchHint" "" }
  let mut st : State := {}
  let mut opened := false
  let mut i := 0
  let mut frames := 0
  let mut badFrames := 0
  let mut sprites := 0
  let mut badSprites := 0
  let mut perKind : Std.HashMap String (Nat × Nat) := {}
  let mut firstBad : Array String := #[]
  let mut boundaries := 0
  let mut boundarySprites := 0
  let mut prevHover : Int := 0
  while i < lines.size do
    let w := lines[i]!.splitOn " "
    match w with
    | [ev@"open", _, sw, sh, u, foc, af, gobj, left] | [ev@"reopen", _, sw, sh, u, foc, af, gobj, left] =>
      let inp : Input := { screenWidth := int sw, screenHeight := int sh, uiScale := f32 u, mouseX := 0, mouseY := 0,
                           mouseLeft := left == "1", guideObject := int gobj }
      -- one NewCraftingUI instance for the whole run: every open after the first reuses it (the capture closes the
      -- window between viewports with NewCraftingUI.Close; the grid toggle's reopen follows its own close)
      let prev := if opened then some (if ev == "reopen" then st else st.close inp) else none
      match State.openWindow cat inp (int foc) (nat af) prev with
      | .ok s => st := s; opened := true
      | .error e => IO.eprintln s!"{ev}: {e}"; return 1
      i := i + 1
    | ["frame", tag, kind, sw, sh, u, mx, my, left, rel, wheel, gt, gs, gobj, gat, gas, hold, avail, typed, held] =>
      let inp : Input := { screenWidth := int sw, screenHeight := int sh, uiScale := f32 u, mouseX := int mx,
                           mouseY := int my, mouseLeft := left == "1", mouseLeftRelease := rel == "1", wheel := int wheel,
                           guide := if nat gt == 0 then none else some (nat gt, nat gs),
                           guideAfter := if nat gat == 0 then none else some (nat gat, nat gas),
                           guideObject := int gobj, holdingItem := hold == "1",
                           available := if avail == "-" then #[] else ((avail.splitOn ",").map nat).toArray,
                           typed := if typed == "-" then #[] else ((typed.splitOn ",").map fun t => match t.splitOn ":" with
                             | [c, x] => (nat c, unhex x)
                             | _ => (0, "")).toArray,
                           held := if held == "-" then #[] else ((held.splitOn ",").map nat).toArray }
      let o := (lines[i + 1]!.splitOn " ")
      let mut j := i + 2
      let mut want : Array (List String) := #[]
      while lines[j]! != "end" do
        want := want.push ((lines[j]!.splitOn " ").drop 1)
        j := j + 1
      i := j + 1
      frames := frames + 1
      sprites := sprites + want.size
      let mut diffs : Array String := #[]
      let wasOpen := st.visible
      let m := bridgeCases.getD tag #[]
      let crafting : Lean4Terria.OriginalForestGuideCrafting.State := {
        guideItem := parseStack (m.getD 0 "-"), mouseItem := parseStack (m.getD 1 "-")
        inventory := parseInventory (m.getD 2 "-"), guideToken := inp.guideObject.natAbs
        stackSplit := nat (m.getD 3 "0"), stackDelay := nat (m.getD 4 "0"), preventCraft := m.getD 5 "0" == "1"
        focusRecipe := if inp.guide.isNone && inp.available.isEmpty then 0 else st.focusRecipe }
      let material := Lean4Terria.OriginalForestGuideCrafting.materialTable Lean4Terria.OriginalRecipeCatalog.catalog
      let result : Except String (State × Output) := do
        let fr ← Lean4Terria.OriginalDesktopGuideGrid.advance cat st (Lean4Terria.OriginalForestGuideCrafting.drawTick crafting) inp
          { left := inp.mouseLeft, leftRelease := inp.mouseLeftRelease, right := m.getD 10 "0" == "1", rightRelease := m.getD 13 "1" == "1", shift := m.getD 11 "0" == "1" }
          (fun t => material[t]?.getD false) (clockAdvanced := true)
        let expectedGuide := parseStack (m.getD 6 "-")
        let expectedMouse := parseStack (m.getD 7 "-")
        let expectedInv := parseInventory (m.getD 8 "-")
        if fr.crafting.guideItem != expectedGuide then throw s!"guide {repr fr.crafting.guideItem} vs {repr expectedGuide}"
        if fr.crafting.mouseItem != expectedMouse then throw s!"cursor {repr fr.crafting.mouseItem} vs {repr expectedMouse}"
        if fr.crafting.inventory != expectedInv then throw "inventory differs"
        if fr.crafting.stackSplit != nat (m.getD 9 "0") then throw s!"stackSplit {fr.crafting.stackSplit} vs {m.getD 9 "0"}"
        let changed := int (m.getD 12 "0") != inp.guideObject
        if (fr.crafting.guideToken != crafting.guideToken) != changed then throw s!"guide object identity changed {fr.crafting.guideToken != crafting.guideToken} vs {changed}"
        pure (fr.grid, fr.output)
      match result with
      | .error e =>
        boundaries := boundaries + 1
        boundarySprites := boundarySprites + want.size
        diffs := diffs.push s!"boundary: {e}"
      | .ok (st', out) =>
        st := st'
        let got := out.sprites.map spriteFields
        if got.size != want.size then diffs := diffs.push s!"sprite count {got.size} vs {want.size}"
        let mut sb := 0
        for k in [0:min got.size want.size] do
          if got[k]! != want[k]! then
            sb := sb + 1
            if diffs.size < 2 then
              let names := ["tex", "srcX", "srcY", "srcW", "srcH", "x", "y", "w", "h", "ox", "oy", "sin", "cos", "depth", "color", "fx"]
              let fl := (List.range 16).filter (fun q => got[k]![q]! != want[k]![q]!)
              let shown := fl.map fun q => s!"{names[q]!} {got[k]![q]!}/{want[k]![q]!}"
              diffs := diffs.push s!"sprite {k} {want[k]![0]!}: {shown}"
        badSprites := badSprites + sb + (max got.size want.size - min got.size want.size)
        match o with
        | ["out", sel, foc, mi, hov, cx, cy, cw, ch, view, nrec, nfilt, per, title, wr, srch, drag, vis, prev, chide] =>
          let ls := match st.selected with | some s => toString s | none => "-"
          if ls != sel then diffs := diffs.push s!"selected {ls} vs {sel}"
          if toString st.focusRecipe != foc then diffs := diffs.push s!"focusRecipe {st.focusRecipe} vs {foc}"
          if (if out.mouseInterface then "1" else "0") != mi then diffs := diffs.push s!"mouseInterface {out.mouseInterface} vs {mi}"
          match out.hoverItem with
          | some t => if toString t != hov then diffs := diffs.push s!"hoverItem {t} vs {hov}"
          | none => if int hov != prevHover then diffs := diffs.push s!"hoverItem untouched vs {hov}"
          prevHover := int hov
          let c := out.clip
          -- (a closed window draws nothing: no scissor)
          if wasOpen && [toString c.x, toString c.y, toString c.w, toString c.h] != [cx, cy, cw, ch] then
            diffs := diffs.push s!"clip {repr c} vs {cx} {cy} {cw} {ch}"
          let bit (x : Bool) := if x then "1" else "0"
          if bit st.writing != wr then diffs := diffs.push s!"writing {st.writing} vs {wr}"
          if st.searchString.getD "" != unhex srch then diffs := diffs.push s!"search {repr st.searchString} vs {repr (unhex srch)}"
          if bit st.dragging != drag then diffs := diffs.push s!"dragging {st.dragging} vs {drag}"
          if bit st.visible != vis then diffs := diffs.push s!"visible {st.visible} vs {vis}"
          if bit out.craftingHide != chide then diffs := diffs.push s!"craftingHide {out.craftingHide} vs {chide}"
          if let some p := out.preventCrafting then
            if bit p != prev then diffs := diffs.push s!"preventCrafting {p} vs {prev}"
          if toString st.viewPosition.toBits.toNat != view then diffs := diffs.push s!"view {st.viewPosition} vs {f32 view}"
          if toString st.recipes.size != nrec || toString st.filtered.size != nfilt then
            diffs := diffs.push s!"entries {st.recipes.size}/{st.filtered.size} vs {nrec}/{nfilt}"
          if toString st.perLine != per then diffs := diffs.push s!"perLine {st.perLine} vs {per}"
          if st.titleText != unhex title then diffs := diffs.push s!"title {st.titleText} vs {unhex title}"
        | _ => diffs := diffs.push "bad out line"
      let (n, b) := perKind.getD kind (0, 0)
      if diffs.isEmpty then perKind := perKind.insert kind (n + 1, b)
      else
        badFrames := badFrames + 1
        perKind := perKind.insert kind (n + 1, b + 1)
        if firstBad.size < 10 then firstBad := firstBad.push s!"{tag} ({kind}): {diffs.toList.take 3}"
    | _ => i := i + 1
  IO.println s!"Item.GetAlpha / GetColor (generic path, White and DisabledSlotColor): {alphaChecks - alphaBad.size} / {alphaChecks} identical"
  for m in alphaBad.toList.take 3 do IO.println s!"  {m}"
  for (k, (n, b)) in perKind.toList.mergeSort (fun a b => a.1 ≤ b.1) do
    IO.println s!"{k}: {n - b} / {n} frames identical"
  IO.println s!"sprites: {sprites - badSprites - boundarySprites} / {sprites - boundarySprites} identical (all 16 SpriteInfo fields, in order); boundary frames {boundaries} ({boundarySprites} sprites not compared)"
  for m in firstBad do IO.println s!"  first difference: {m}"
  IO.println s!"TOTAL {frames - badFrames} / {frames} frames identical"
  return if badFrames == 0 && alphaBad.isEmpty then 0 else 1
