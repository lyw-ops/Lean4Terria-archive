import Lean4Terria.OriginalForestGuideCraftGridCatalog

/-!
Replay of vanilla `ItemSlot.DrawItemIcon` draws (`../cases/icons.txt`, `probe/cp_icons.py`) against
`OriginalForestGuideCraftGridLayout.itemIcon` with the production catalogue's item visuals: every reachable item in
the start state, and every non-generic item under four sets of the globals it reads, three contexts and two slot
colours. Each sprite is compared field by field (all 16 `SpriteInfo` fields, in order).

usage: lean --run Icons.lean Terraria.exe casesdir fontsdir
-/

open Lean4Terria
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
  let [exe, cases, fonts] := args | IO.eprintln "usage: Icons.lean Terraria.exe casesdir fontsdir"; return 2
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
  let cat := built.catalog
  let lines ← IO.FS.lines s!"{cases}/icons.txt"
  let mut states : Std.HashMap Nat OriginalItemIcon.IconRuntime := {}
  let mut draws := 0
  let mut bad := 0
  let mut sprites := 0
  let mut badSprites := 0
  let mut special := 0
  let mut badItems : Std.HashSet Nat := {}
  let mut first : Array String := #[]
  let mut i := 0
  while i < lines.size do
    match lines[i]!.splitOn " " with
    | ["state", k, r, g, b, fade, ess, misc, gt] =>
      states := states.insert (nat k) { discoR := int r, discoG := int g, discoB := int b, gFade := nat fade,
                                        essScale := f32 ess, miscCounter := int misc, globalTimeWrappedHourly := f32 gt }
      i := i + 1
    | ["d", t, st, ctx, sc, col, n] =>
      let want := (lines.extract (i + 1) (i + 1 + nat n)).map fun l => (l.splitOn " ").drop 1
      i := i + 1 + nat n
      draws := draws + 1
      sprites := sprites + want.size
      if nat st > 0 then special := special + 1
      let c : Color := if col == "white" then white else disabledSlotColor
      let catS := { cat with icons := states.getD (nat st) {} }
      let res : Except String (Array Sprite) := do
        -- an item no recipe reaches is not in the catalogue: its visual is built the same way (`visualOf`)
        let it ← match catS.items[nat t]? with
          | some v => pure v
          | none => do
            let d ← built.defs.item (nat t)
            let texture ← built.defs.itemTexture d.type
            let tex ← match textures[texture]? with | some x => pure x | none => throw s!"no size for {texture}"
            visualOf built.defs d "" texture tex textures (built.clock.foldl (fun m (t, a) => m.insert t a) {})
        itemIcon catS it (nat ctx) 100.5 200.25 (f32 sc) c
      let ok ← match res with
        | .error e =>
          if first.size < 8 then first := first.push s!"item {t} state {st} ctx {ctx} {col}: boundary {e}"
          badSprites := badSprites + want.size
          pure false
        | .ok got =>
          let got := got.map spriteFields
          let mut diffs := 0
          for k in [0:max got.size want.size] do
            if got[k]? != want[k]? then diffs := diffs + 1
          badSprites := badSprites + diffs
          if diffs > 0 && first.size < 8 then
            let k := ((List.range (max got.size want.size)).find? (fun k => got[k]? != want[k]?)).getD 0
            first := first.push s!"item {t} state {st} ctx {ctx} {col}: sprite {k} {got[k]?} vs {want[k]?}"
          pure (diffs == 0)
      if !ok then
        bad := bad + 1
        badItems := badItems.insert (nat t)
    | _ => i := i + 1
  IO.println s!"DrawItemIcon draws: {draws - bad} / {draws} identical ({special} under non-start globals), sprites {sprites - badSprites} / {sprites}"
  IO.println s!"items with a difference: {badItems.size} {(badItems.toList.mergeSort (· ≤ ·)).take 30}"
  for m in first do IO.println s!"  first difference: {m}"
  -- the clocks: Built.tick's updateTick (DoUpdate_AnimateDiscoRGB, DoUpdate_AnimateVisualPlayerAura) and
  -- playerTick (Player.UpdateMiscCounter) against vanilla, from the start state
  let mut rt : OriginalItemIcon.IconRuntime := {}
  let mut ticks := 0
  let mut badTicks := 0
  let mut firstTick : Option String := none
  for l in ← IO.FS.lines s!"{cases}/clocks.txt" do
    let ["c", k, r, g, b, style, fade, fader, dir, misc] := l.splitOn " " | continue
    if nat k > 0 then rt := rt.updateTick.playerTick
    ticks := ticks + 1
    let got := [toString rt.discoR, toString rt.discoG, toString rt.discoB, toString rt.discoStyle, toString rt.gFade,
                toString rt.gFader.toBits.toNat, toString rt.gFadeDir, toString rt.miscCounter]
    let want := [r, g, b, style, fade, fader, dir, misc]
    if got != want then
      badTicks := badTicks + 1
      if firstTick.isNone then firstTick := some s!"tick {k}: {got} vs {want}"
  IO.println s!"icon clocks (Disco, DiscoStyle, gFade, gFader, gFadeDir, miscCounter): {ticks - badTicks} / {ticks} ticks identical"
  if let some m := firstTick then IO.println s!"  first difference: {m}"
  let ok := bad == 0 && badTicks == 0
  IO.println s!"TOTAL {if ok then "identical" else "DIFFERENCES"}"
  return if ok then 0 else 1
