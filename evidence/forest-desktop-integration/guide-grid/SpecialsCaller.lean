import Lean4Terria.OriginalForestGuideCraftGridCatalog
import Lean4Terria.OriginalForestGuideCrafting

/-!
Replay of the vanilla crafting-grid frames with special-icon materials in the guide slot
(`../cases/specials/grid.txt`, `probe/cp_specials.py`) through `OriginalForestGuideCraftGridLayout.frame` with the
production catalogue; `catalog.icons` takes the globals the capture set before each block
(`../cases/specials/states.txt`). Every sprite (16 fields), the selection, focus, search text, visibility and entry
counts are compared.

usage: lean --run Specials.lean Terraria.exe casesdir fontsdir
-/

open Lean4Terria
open Lean4Terria.OriginalForestGuideCraftGridCatalog
open Lean4Terria.OriginalForestGuideCraftGridLayout
open Lean4Terria.OriginalForestChatLayout (Sprite Font Color white)

def unhex (s : String) : String :=
  if s == "-" || s == "~" then "" else Id.run do
    let cs := s.toList.toArray
    let hexv (c : Char) : Nat := if c.isDigit then c.toNat - 48 else c.toNat - 87
    let mut bytes : ByteArray := .empty
    for i in [0:cs.size / 2] do
      bytes := bytes.push (hexv cs[2 * i]! * 16 + hexv cs[2 * i + 1]!).toUInt8
    return (String.fromUTF8? bytes).getD ""

def nat (s : String) : Nat := s.toNat?.getD 0
def int (s : String) : Int := s.toInt?.getD 0
def f32 (s : String) : Float32 := Float32.ofBits (nat s).toUInt32
def hexLines (s : String) : Array String := if s == "-" then #[] else ((s.splitOn ",").map unhex).toArray
def bits (s : String) : Array Bool := (s.toList.map (· == '1')).toArray

/-- The dump counts the non-null entries of a fresh `BySearch._toolTipLines`; `GetLinesInfo` sees `numLines` only.
For Ocram's Razor (5334) outside a Mechdusa world IL_0e00 … IL_0e2a write `""` at the old last index and then
shorten `numLines` past it, so that one non-null entry is not a searched line. -/
def searched (t : Nat) (want : Array String) : Array String :=
  if t == 5334 && want.back? == some "" then want.pop else want
def showBits (b : Array Bool) : String := String.ofList (b.toList.map fun x => if x then '1' else '0')

def spriteFields (s : Sprite) : List String :=
  [s.tex] ++ ([s.sourceX, s.sourceY, s.sourceW, s.sourceH, s.destX, s.destY, s.destW, s.destH, s.originX, s.originY,
    s.rotSin, s.rotCos, s.depth].map fun f => toString f.toBits.toNat) ++ [toString s.color.toNat, toString s.effects]

def main (args : List String) : IO UInt32 := do
  let [exe, cases, fonts] := args | IO.eprintln "usage: Specials.lean Terraria.exe casesdir fontsdir"; return 2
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
  let mut states : Std.HashMap Nat OriginalItemIcon.IconRuntime := {}
  let mut stateAt : Std.HashMap Nat Nat := {}
  for l in ← IO.FS.lines s!"{cases}/specials/states.txt" do
    match l.splitOn " " with
    | ["state", k, r, g, b, fade, ess, misc, gt] =>
      states := states.insert (nat k) { discoR := int r, discoG := int g, discoB := int b, gFade := nat fade,
                                        essScale := f32 ess, miscCounter := int misc, globalTimeWrappedHourly := f32 gt }
    | ["at", frame, k] => stateAt := stateAt.insert (nat frame) (nat k)
    | _ => pure ()
  let mut cat := built.catalog
  let gridLines ← IO.FS.lines s!"{cases}/specials/grid.txt"
  let mut st : State := {}
  let mut craft : OriginalForestGuideCrafting.State := {}
  let mut opened := false
  let mut i := 0
  let mut frames := 0
  let mut badFrames := 0
  let mut sprites := 0
  let mut badSprites := 0
  let mut firstBad : Array String := #[]
  let mut focusOnly := 0
  while i < gridLines.size do
    let w := gridLines[i]!.splitOn " "
    match w with
    | [ev@"open", _, sw, sh, u, foc, af, gobj, left] | [ev@"reopen", _, sw, sh, u, foc, af, gobj, left] =>
      let inp : Input := { screenWidth := int sw, screenHeight := int sh, uiScale := f32 u, mouseX := 0, mouseY := 0,
                           mouseLeft := left == "1", guideObject := int gobj }
      let prev := if opened then some (if ev == "reopen" then st else st.close inp) else none
      match State.openWindow cat inp (int foc) (nat af) prev with
      | .ok s => st := s; opened := true
      | .error e => IO.eprintln s!"{ev}: {e}"; return 1
      -- The declared open setup sets Main.focusRecipe and availableRecipe[focus].
      -- Keep that caller state; expected frame outputs are never inputs.
      craft := { craft with focusRecipe := int foc, availableTable := (Array.replicate ((int foc).toNat + 1) 0).set! (int foc).toNat (nat af) }
      i := i + 1
    | ["frame", tag, kind, sw, sh, u, mx, my, left, rel, wheel, gt, gs, gobj, gat, gas, hold, avail, typed, held] =>
      if let some k := stateAt[frames]? then cat := { cat with icons := states.getD k {} }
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
      let o := gridLines[i + 1]!.splitOn " "
      let mut j := i + 2
      let mut want : Array (List String) := #[]
      while gridLines[j]! != "end" do
        want := want.push ((gridLines[j]!.splitOn " ").drop 1)
        j := j + 1
      i := j + 1
      frames := frames + 1
      sprites := sprites + want.size
      let mut diffs : Array String := #[]
      -- The original capture calls Recipe.UpdateRecipeList before NewCraftingUI.
      -- Desktop.advance already receives this refocused value from its crafting caller.
      -- The icon-only replay omitted that caller phase. Use the production refocus helper,
      -- including the empty-list clamp, rather than changing Layout.UpdateContents.
      let prev := if craft.focusRecipe >= 0 then craft.availableTable.getD craft.focusRecipe.toNat 0 else 0
      craft := OriginalForestGuideCrafting.tryRefocusingRecipe prev
        { craft with availableTable := inp.available, numAvailable := inp.available.size }
      st := { st with focusRecipe := craft.focusRecipe }
      match frame cat st inp with
      | .error e => diffs := diffs.push s!"boundary: {e}"; badSprites := badSprites + want.size
      | .ok (st', out) =>
        st := st'
        craft := { craft with focusRecipe := st.focusRecipe }
        let got := out.sprites.map spriteFields
        if got.size != want.size then diffs := diffs.push s!"sprite count {got.size} vs {want.size}"
        let mut sb := 0
        for k in [0:min got.size want.size] do
          if got[k]! != want[k]! then
            sb := sb + 1
            if diffs.size < 2 then diffs := diffs.push s!"sprite {k} {want[k]![0]!}"
        badSprites := badSprites + sb + (max got.size want.size - min got.size want.size)
        match o with
        | ["out", sel, foc, _, _, _, _, _, _, _, nrec, nfilt, _, _, _, srch, _, vis, _, _] =>
          let ls := match st.selected with | some s => toString s | none => "-"
          if ls != sel then diffs := diffs.push s!"selected {ls} vs {sel}"
          if toString st.focusRecipe != foc then diffs := diffs.push s!"focusRecipe {st.focusRecipe} vs {foc}"
          if st.searchString.getD "" != unhex srch then diffs := diffs.push s!"search {repr st.searchString}"
          if (if st.visible then "1" else "0") != vis then diffs := diffs.push s!"visible {st.visible} vs {vis}"
          if toString st.recipes.size != nrec || toString st.filtered.size != nfilt then
            diffs := diffs.push s!"entries {st.recipes.size}/{st.filtered.size} vs {nrec}/{nfilt}"
        | _ => diffs := diffs.push "bad out line"
      if !diffs.isEmpty && diffs.all (·.startsWith "focusRecipe") then focusOnly := focusOnly + 1
      if !diffs.isEmpty then
        badFrames := badFrames + 1
        if firstBad.size < 6 then firstBad := firstBad.push s!"{tag} ({kind}): {diffs.toList.take 3}"
    | _ => i := i + 1
  IO.println s!"special-material grid frames: {frames - badFrames} / {frames} identical, sprites {sprites - badSprites} / {sprites}"
  IO.println s!"  frames whose only difference is Main.focusRecipe: {focusOnly}"
  for m in firstBad do IO.println s!"  first difference: {m}"
  IO.println s!"TOTAL {if badFrames == 0 then "identical" else "DIFFERENCES"}"
  return if badFrames == 0 then 0 else 1
