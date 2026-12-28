import Lean4Terria.OriginalForestGuideCraftGridCatalog

/-!
Replay of the vanilla 1.4.5.8 catalogue dump (`../cases/*.txt`, `probe/cp_tolean.py`) against
`Lean4Terria.OriginalForestGuideCraftGridCatalog`, with the language read from the installed `Terraria.exe` (read
only) and the fonts / texture sizes from the install's XNB data.

1. every item type 1 … 6195: `Item.Name`, the 11 tab verdicts, the `BySearch` tooltip lines;
2. every recipe 0 … 3602: create type / stack, `GetRecipeRequirementsText` (corruption and crimson world), tabs and
   lines of `recipe.createItem`;
3. `build`: the production catalogue (every recipe and item visual) against 1. and 2. and against the item and recipe
   records of the grid capture `../cases/grid/grid.txt`;
4. `Built.tick` against vanilla `Main.DoUpdate_AnimateItemIcons` for 240 ticks (`../cases/anim.txt`);
5. the grid capture's 1123 frames run with the production catalogue (`OriginalForestGuideCraftGridLayout.frame`),
   every sprite compared.

usage: lean --run Catalog.lean Terraria.exe casesdir fontsdir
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

structure Tally where
  name : String
  n : Nat := 0
  bad : Nat := 0
  first : Array String := #[]

def Tally.add (t : Tally) (ok : Bool) (msg : String) : Tally :=
  { t with n := t.n + 1, bad := t.bad + (if ok then 0 else 1),
           first := if ok || t.first.size ≥ 4 then t.first else t.first.push msg }

def Tally.report (t : Tally) : IO Unit := do
  IO.println s!"{t.name}: {t.n - t.bad} / {t.n} identical"
  for m in t.first do IO.println s!"  first difference: {m}"

def main (args : List String) : IO UInt32 := do
  let [exe, cases, fonts] := args | IO.eprintln "usage: Catalog.lean Terraria.exe casesdir fontsdir"; return 2
  let dict ← IO.ofExcept ((OriginalResidentText.load (← IO.FS.readBinFile exe)).mapError fun e => IO.userError (toString e))
  IO.println s!"language: {dict.texts.size} texts, vanilla 1.4.5.8 en-US files: {dict.isVanilla1458EnUS}"
  -- the host's player and world (name "", default keyboard): no grid line uses a name substitution
  let te := OriginalResidentText.env dict { playerName := "", worldName := "" }
  let defs ← IO.ofExcept (metadata.mapError IO.userError)
  let rc := OriginalRecipeCatalog.catalog
  let env : Env := {}
  -- 1. items
  let mut tName : Tally := { name := "Item.Name" }
  let mut tFits : Tally := { name := "item tabs (11 FitsFilter)" }
  let mut tLines : Tally := { name := "item BySearch lines" }
  let mut lineCount := 0
  for l in ← IO.FS.lines s!"{cases}/items.txt" do
    let ["i", t, nm, fs, ls] := l.splitOn " " | continue
    let t := nat t
    let n := (itemNameValue defs dict te t).toOption.getD "<error>"
    tName := tName.add (n == unhex nm) s!"{t}: {repr n} vs {repr (unhex nm)}"
    let f := (fits defs t).toOption.getD #[]
    tFits := tFits.add (f == bits fs) s!"{t}: {showBits f} vs {fs}"
    let want := searched ((defs.item t).toOption.map (·.type) |>.getD t) (hexLines ls)
    lineCount := lineCount + want.size
    match searchLines defs dict te env t with
    | .ok got => tLines := tLines.add (got == want) s!"{t}: {got} vs {want}"
    | .error e => tLines := tLines.add false s!"{t}: boundary {e}"
  tName.report; tFits.report; tLines.report
  IO.println s!"  ({lineCount} vanilla lines)"
  -- 2. recipes
  let mut tCreate : Tally := { name := "recipe create type / stack" }
  let mut tReq : Tally := { name := "GetRecipeRequirementsText (corruption, crimson)" }
  let mut tRFits : Tally := { name := "recipe tabs" }
  let mut tRLines : Tally := { name := "recipe BySearch lines" }
  let mut wantRecipes : Std.HashMap Nat (String × Array Bool × Array String) := {}
  for l in ← IO.FS.lines s!"{cases}/recipes.txt" do
    let ["r", i, c, n, q0, q1, fs, ls] := l.splitOn " " | continue
    let i := nat i
    let some r := rc.recipes[i]? | tCreate := tCreate.add false s!"recipe {i} missing"; continue
    tCreate := tCreate.add (r.create == nat c && r.createStack == nat n) s!"{i}: {r.create}x{r.createStack} vs {c}x{n}"
    for (crimson, q) in [(false, q0), (true, q1)] do
      let got := (requirementsText defs dict te { env with crimson } r).toOption.getD "<error>"
      tReq := tReq.add (got == unhex q) s!"{i} crimson {crimson}: {repr got} vs {repr (unhex q)}"
    let f := (fits defs r.create).toOption.getD #[]
    tRFits := tRFits.add (f == bits fs) s!"{i}: {showBits f} vs {fs}"
    let got := (searchLines defs dict te env r.create).toOption.getD #["<error>"]
    let want := searched r.create (hexLines ls)
    tRLines := tRLines.add (got == want) s!"{i}: {got} vs {want}"
    wantRecipes := wantRecipes.insert i (unhex q0, bits fs, want)
  tCreate.report; tReq.report; tRFits.report; tRLines.report
  -- 3. the production catalogue
  let mouseText := Font.parse "Fonts/Mouse_Text" (← IO.FS.readFile s!"{fonts}/mouse_text.txt")
  let itemStack := Font.parse "Fonts/Item_Stack" (← IO.FS.readFile s!"{fonts}/item_stack.txt")
  let mut textures : Std.HashMap String (Nat × Nat) := {}
  for l in ← IO.FS.lines s!"{cases}/textures.txt" do
    let ["tex", n, w, h] := l.splitOn " " | continue
    textures := textures.insert n (nat w, nat h)
  let needed ← IO.ofExcept ((textureNames rc).mapError IO.userError)
  let absent := needed.filter (!textures.contains ·)
  IO.println s!"textureNames: {needed.size} ({absent.size} absent from the install {absent.toList.take 5})"
  let mut tTex : Tally := { name := "Defs.itemTexture vs TextureAssets.Item[t] after LoadTextures (aliases and sources)" }
  for l in ← IO.FS.lines s!"{cases}/texalias.txt" do
    let ["x", t, path] := l.splitOn " " | continue
    let got := (defs.itemTexture (nat t)).toOption.getD "<error>"
    tTex := tTex.add (got == path) s!"{t}: {got} vs {path}"
  tTex.report
  let aliased := (itemTypes rc).filter (defs.textureCopy.contains ·)
  IO.println s!"  items drawn through ItemID.Sets.TextureCopyLoad: {aliased.size} {aliased.toList.take 8}"
  let built ← match build rc dict te mouseText itemStack textures with
    | .ok b => pure b
    | .error e => IO.eprintln s!"build: {e}"; return 1
  let cat := built.catalog
  IO.println s!"build: {cat.recipes.size} recipes, {cat.items.size} item visuals, {built.clock.size} animated, title {repr cat.title}, hint {repr cat.searchHint}"
  let mut tCat : Tally := { name := "catalogue recipes vs vanilla (requirements, tabs, lines, materials)" }
  for (i, (q, f, ls)) in wantRecipes.toList do
    match cat.recipes[i]? with
    | none => tCat := tCat.add false s!"{i} missing"
    | some r =>
      let mats := (rc.recipes[i]!).ingredients.map fun x => (x.item, x.stack)
      tCat := tCat.add (r.requirements == q && r.fits == f && r.searchLines == ls && r.materials == mats) s!"{i}"
  tCat.report
  -- against the grid capture's own item / recipe records
  let gridLines ← IO.FS.lines s!"{cases}/grid/grid.txt"
  let mut tGI : Tally := { name := "catalogue item visuals vs grid capture records" }
  let mut tGR : Tally := { name := "catalogue recipes vs grid capture records" }
  let mut tGL : Tally := { name := "catalogue UI strings / textures vs grid capture" }
  for l in gridLines do
    match l.splitOn " " with
    | ["item", t, w, h, c, a, nm, sp, an, _, _, _, _] =>
      match cat.items[nat t]? with
      | none => tGI := tGI.add false s!"{t} missing"
      | some v =>
        let anim := match an.splitOn ":" with | [n, f, pp] => some (nat n, nat f, pp == "1") | _ => none
        let ok := v.texW == nat w && v.texH == nat h && v.color.packed.toNat == nat c && v.alpha == nat a &&
          v.name == unhex nm && v.animation == anim &&
          -- the capture marks what the generic path did not draw; the catalogue now carries how to draw it
          (match (unhex sp).splitOn " " with
            | ["glowMask", n] => v.glow.map (·.1) == some s!"Images/Glow_{n}"
            | ["ItemID.Sets.BossBag"] => v.bossBag
            | [""] => v.glow.isNone && !v.bossBag && v.special.isNone && !v.scryingOrb
            | _ => v.scryingOrb || v.special.isSome)
        tGI := tGI.add ok s!"{t}: {repr v} vs {l}"
    | ["recipe", i, c, n, req, fs, mats, ls] =>
      match cat.recipes[nat i]? with
      | none => tGR := tGR.add false s!"{i} missing"
      | some r =>
        let ms := if mats == "-" then #[] else ((mats.splitOn ",").map fun m => match m.splitOn ":" with
          | [a, b] => (nat a, nat b) | _ => (0, 0)).toArray
        let ok := r.create == nat c && r.createStack == nat n && r.requirements == unhex req && r.fits == bits fs &&
          r.materials == ms && r.searchLines == hexLines ls
        tGR := tGR.add ok s!"{i}: {repr r} vs {l.take 200}"
    | ["lang", k, v] =>
      let got := match k with
        | "title" => cat.title | "guideEmpty" => cat.guideEmpty | "guideShowing" => cat.guideShowing | _ => cat.searchHint
      tGL := tGL.add (got == unhex v) s!"{k}: {repr got} vs {repr (unhex v)}"
    | ["tex", n, w, h] =>
      tGL := tGL.add (cat.textures[n]? == some (nat w, nat h)) s!"{n}"
    | _ => pure ()
  tGI.report; tGR.report; tGL.report
  -- 4. the animation clock
  let mut tAnim : Tally := { name := "Built.tick frames vs DoUpdate_AnimateItemIcons (240 ticks)" }
  let animWant : Array (Nat × Array Nat) := (← IO.FS.lines s!"{cases}/anim.txt").filterMap fun l =>
    match l.splitOn " " with
    | ["a", t, fs] => some (nat t, ((fs.splitOn ",").map nat).toArray)
    | _ => none
  let mut b := built
  for tick in [0:241] do
    if tick > 0 then b := b.tick
    for (t, fs) in animWant do
      let got : Option Nat := match b.clock.find? (·.1 == t) with
        | some (_, a) => some a.frame
        | none => none
      let shown : Option Nat := (b.catalog.items[t]?).bind (·.animation) |>.map (·.2.1)
      let ok := match got with
        | some g => g == fs[tick]! && (shown.isNone || shown == some g)
        | none => (defs.items[t]?).any (fun d => match d.anim with | .other .. => true | _ => false)
      tAnim := tAnim.add ok s!"item {t} tick {tick}: {got} / {shown} vs {fs[tick]!}"
  tAnim.report
  -- 5. the grid capture's frames with the production catalogue
  let mut st : State := {}
  let mut opened := false
  let mut i := 0
  let mut frames := 0
  let mut badFrames := 0
  let mut sprites := 0
  let mut badSprites := 0
  let mut firstBad : Array String := #[]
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
      match frame cat st inp with
      | .error e => diffs := diffs.push s!"boundary: {e}"; badSprites := badSprites + want.size
      | .ok (st', out) =>
        st := st'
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
      if !diffs.isEmpty then
        badFrames := badFrames + 1
        if firstBad.size < 6 then firstBad := firstBad.push s!"{tag} ({kind}): {diffs.toList.take 3}"
    | _ => i := i + 1
  IO.println s!"grid frames with the production catalogue: {frames - badFrames} / {frames} identical, sprites {sprites - badSprites} / {sprites}"
  for m in firstBad do IO.println s!"  first difference: {m}"
  let all := [tTex, tName, tFits, tLines, tCreate, tReq, tRFits, tRLines, tCat, tGI, tGR, tGL, tAnim]
  let ok := all.all (·.bad == 0) && badFrames == 0
  IO.println s!"TOTAL {if ok then "identical" else "DIFFERENCES"}"
  return if ok then 0 else 1
