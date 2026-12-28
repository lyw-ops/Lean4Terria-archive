import Lean4Terria.OriginalForestChatLayout
import Lean4Terria.OriginalDesktopDialogue
import Std.Data.HashMap

/-!
Replay of the vanilla 1.4.5.8 chat-panel capture `../cases/chat.txt` (written by `probe/cl_tolean.py`).

For every captured draw the Lean `drawPanel` gets the same inputs (backbuffer size, `Main._uiScaleUsed`, backbuffer
mouse and left button, `Main.mouseTextColor`, `Main.GlobalTimeWrappedHourly`, the chat text, the buttons from
`guideButtons` / `oldManButtons` for the NPC, day and housing state — their labels checked against the captured
`GetText()` —, and the portrait from `guidePortrait` / `oldManPortrait` with the captured name and frame counter), and
is compared with what the vanilla draw queued and changed: every sprite's 16 fields bit for bit, in order; the UI-space
screen and mouse; the wrapped line count; the interaction lines; the hovered button (`_lastHovered`); the click (a fresh
left press on a hovered button, seen in `mouseLeftRelease` and the interaction's effect); `player.mouseInterface`; the
portrait frame counter afterwards.

usage: lean --run ChatLayout.lean [--mutant NAME] chat.txt
  mutants: wrap-470 (460 px wrap width read as 470), hover-scale (hovered buttons drawn at 1.1), shadow-3 (text shadow
  spread 3), no-uiscale (UI scale ignored), name-offset (portrait name 1 px higher)
-/

open Lean4Terria.OriginalForestChatLayout

@[extern "test_hide_chat_window"] opaque hideWindow : IO Unit

def nat (s : String) : Nat := s.toNat?.getD 0
def int (s : String) : Int := s.toInt?.getD 0
def f32 (s : String) : Float32 := Float32.ofBits (nat s).toUInt32

def unhex (s : String) : String :=
  if s == "-" then "" else Id.run do
    let cs := s.toList.toArray
    let hexv (c : Char) : Nat := if c.isDigit then c.toNat - 48 else c.toNat - 87
    let mut bytes : ByteArray := .empty
    for i in [0:cs.size / 2] do
      bytes := bytes.push (hexv cs[2 * i]! * 16 + hexv cs[2 * i + 1]!).toUInt8
    return (String.fromUTF8? bytes).getD ""

def spriteFields (s : Sprite) : List String :=
  [s.tex] ++ ([s.sourceX, s.sourceY, s.sourceW, s.sourceH, s.destX, s.destY, s.destW, s.destH, s.originX, s.originY,
    s.rotSin, s.rotCos, s.depth].map fun f => toString f.toBits.toNat) ++ [toString s.color.toNat, toString s.effects]

/-- `--measure measure.txt`: `Font.measure` (MeasureString) on both fonts and `Font.wrap 460` (CreateWrappedText) on
every captured text. -/
def measureMode (mouseText itemStack : Font) (path : String) : IO UInt32 := do
  let lines ← IO.FS.lines path
  let mut n := 0
  let mut bad := 0
  let mut wrapBad := 0
  let mut multi := 0
  let mut firstBad : Array String := #[]
  for l in lines do
    match l.splitOn " " with
    | ["t", t, mx, my, ix, iy, w] =>
      n := n + 1
      let text := unhex t
      let wrapped := unhex w
      if wrapped.contains '\n' then multi := multi + 1
      let m1 := mouseText.measure text
      let m2 := itemStack.measure text
      let ok := match m1, m2 with
        | .ok (a, b), .ok (c, d) => toString a.toBits.toNat == mx && toString b.toBits.toNat == my &&
            toString c.toBits.toNat == ix && toString d.toBits.toNat == iy
        | _, _ => false
      if !ok then
        bad := bad + 1
        if firstBad.size < 5 then firstBad := firstBad.push s!"measure {repr (String.ofList (text.toList.take 40))}: lean {repr m1} {repr m2}"
      match mouseText.wrap text 460 with
      | .ok got => if got != wrapped then
          wrapBad := wrapBad + 1
          if firstBad.size < 5 then firstBad := firstBad.push s!"wrap {repr (String.ofList (text.toList.take 40))}: lean {repr (String.ofList (got.toList.take 80))} original {repr (String.ofList (wrapped.toList.take 80))}"
      | .error e => wrapBad := wrapBad + 1; if firstBad.size < 5 then firstBad := firstBad.push s!"wrap {repr (String.ofList (text.toList.take 40))}: {e}"
    | _ => pure ()
  IO.println s!"MeasureString (Mouse_Text and Item_Stack): {n - bad} / {n} texts identical"
  IO.println s!"CreateWrappedText(460): {n - wrapBad} / {n} texts identical ({multi} wrap to several lines)"
  for m in firstBad do IO.println s!"  first difference: {m}"
  return if bad == 0 && wrapBad == 0 then 0 else 1

def verify (mouseText itemStack : Font) (args : List String) : IO UInt32 := do
  if let ["--measure", p] := args then return ← measureMode mouseText itemStack p
  let (mutant, path) := match args with
    | ["--mutant", m, p] => (some m, p)
    | [p] => (none, p)
    | _ => (none, "")
  if path == "" then IO.eprintln "usage: ChatLayout.lean [--mutant NAME] chat.txt"; return 2
  let lines ← IO.FS.lines path
  let mut i := 0
  let mut draws := 0
  let mut badDraws := 0
  let mut sprites := 0
  let mut badSprites := 0
  let mut perKind : Std.HashMap String (Nat × Nat) := {}
  let mut firstBad : Array String := #[]
  let mut labelBad := 0
  let mut clicks := 0
  while i < lines.size do
    let w := (lines[i]!.splitOn " ")
    match w with
    | ["draw", tag, kind, sw, sh, u, mx, my, left, rel, mtc, time, npc, day, homeless, counter, name, text] =>
      let bl := (lines[i + 1]!.splitOn " ").drop 1 |>.filter (· != "") |>.map unhex
      let o := (lines[i + 2]!.splitOn " ")
      let mut j := i + 3
      let mut want : Array (List String) := #[]
      while lines[j]! != "end" do
        want := want.push ((lines[j]!.splitOn " ").drop 1)
        j := j + 1
      i := j + 1
      draws := draws + 1
      let isGuide := npc == "22"
      let buttons := if isGuide then guideButtons (homeless == "1") else oldManButtons (day == "1")
      if (buttons.map (·.label)).toList != bl then
        labelBad := labelBad + 1
        if firstBad.size < 8 then firstBad := firstBad.push s!"{tag}: buttons lean {buttons.map (·.label)} original {bl}"
      let portrait := if isGuide then guidePortrait (unhex name) (nat counter) else oldManPortrait (nat counter)
      let portrait := if !isGuide && unhex name != "Old Man" then { portrait with name := unhex name } else portrait
      let uiScale := if mutant == some "no-uiscale" then 1 else f32 u
      let input : Input := { screenWidth := int sw, screenHeight := int sh, uiScale, mouseX := int mx, mouseY := int my,
                             mouseLeft := left == "1", mouseLeftRelease := rel == "1", mouseTextColor := nat mtc,
                             time := f32 time, text := unhex text, buttons, portrait := some portrait }
      if mutant == some "geometry" && kind == "away" then
        match drawPanel mouseText itemStack input with
        | .ok out =>
          let r := out.panel
          IO.println s!"{tag} screen {sw}x{sh} UIScale {(f32 u)} -> UI {out.uiWidth}x{out.uiHeight}; npc {npc} {if day == "1" then "day" else "night"} {if homeless == "1" then "homeless" else "housed"}; panel ({r.x}, {r.y}, {r.w}, {r.h}); text lines {out.lines.size} at x {r.x + 20}, y {(List.range out.lines.size).map (fun (k : Nat) => r.y + 20 + 30 * (k : Int))}; portrait centre ({r.x - 62}, {r.y + 62}); buttons {(out.boxes.toList.zip buttons.toList).map fun (b, l) => (l.label, b.x, b.y, b.w, b.h)}"
        | .error e => IO.println s!"{tag}: {e}"
      match drawPanel mouseText itemStack input with
      | .error e =>
        badDraws := badDraws + 1
        if firstBad.size < 8 then firstBad := firstBad.push s!"{tag}: {e}"
      | .ok out =>
        let mut diffs : Array String := #[]
        -- out UIW UIH UIMX UIMY LINES NEED HOVER MOUSEINTERFACE RELEASE COUNTER TALK CRAFT TEXT
        match o with
        | ["out", uw, uh, umx, umy, nl, need, hov, mi, relAfter, cnt, talk, craft, textAfter] =>
          -- the clicked interaction's effect in the vanilla run (its Interact, which the caller runs)
          if let some k := out.clicked then
            let ok := match buttons[k]?.map (·.kind) with
              | some .close => talk == "-1" && unhex textAfter == ""
              | some .help => talk != "-1" && unhex textAfter != unhex text && unhex textAfter != ""
              | some .crafting => craft == "1" && unhex textAfter == ""
              | some .curse => talk != "-1"
              | _ => true
            clicks := clicks + 1
            if !ok then diffs := diffs.push s!"click effect of {buttons[k]?.map (·.kind |> repr)}: talk {talk} craft {craft}"
          else if left == "1" && rel == "1" && hov != "-1" then diffs := diffs.push "vanilla clicked, Lean did not"
          if toString out.uiWidth != uw || toString out.uiHeight != uh then diffs := diffs.push s!"ui screen {out.uiWidth}x{out.uiHeight} vs {uw}x{uh}"
          if toString out.uiMouseX != umx || toString out.uiMouseY != umy then diffs := diffs.push s!"ui mouse {out.uiMouseX},{out.uiMouseY} vs {umx},{umy}"
          if toString out.lines.size != nl then diffs := diffs.push s!"lines {out.lines.size} vs {nl}"
          if toString out.buttonLines != need then diffs := diffs.push s!"button lines {out.buttonLines} vs {need}"
          let h := match out.hovered with | some k => toString k | none => "-1"
          if h != hov then diffs := diffs.push s!"hovered {h} vs {hov}"
          if (if out.mouseInterface then "1" else "0") != mi then diffs := diffs.push s!"mouseInterface {out.mouseInterface} vs {mi}"
          if (if out.mouseLeftRelease then "1" else "0") != relAfter then diffs := diffs.push s!"mouseLeftRelease {out.mouseLeftRelease} vs {relAfter}"
          if toString (out.frameCounter.getD 0) != cnt then diffs := diffs.push s!"frame counter {out.frameCounter} vs {cnt}"
        | _ => diffs := diffs.push "bad out line"
        let got := out.sprites.map spriteFields
        sprites := sprites + want.size
        if got.size != want.size then diffs := diffs.push s!"sprite count {got.size} vs {want.size}"
        let mut sb := 0
        for k in [0:min got.size want.size] do
          if got[k]! != want[k]! then
            sb := sb + 1
            if diffs.size < 3 then diffs := diffs.push s!"sprite {k}: lean {got[k]!} original {want[k]!}"
        badSprites := badSprites + sb + (max got.size want.size - min got.size want.size)
        let (n, b) := perKind.getD kind (0, 0)
        if diffs.isEmpty then perKind := perKind.insert kind (n + 1, b)
        else
          badDraws := badDraws + 1
          perKind := perKind.insert kind (n + 1, b + 1)
          if firstBad.size < 8 then firstBad := firstBad.push s!"{tag} ({kind}): {diffs.toList.take 3}"
    | _ => i := i + 1
  for (k, (n, b)) in perKind.toList.mergeSort (fun a b => a.1 ≤ b.1) do
    IO.println s!"{k}: {n - b} / {n} draws identical"
  IO.println s!"button labels: {draws - labelBad} / {draws} draws identical"
  IO.println s!"clicks (Close / Help / Crafting / Curse, the vanilla Interact effect checked): {clicks}"
  IO.println s!"sprites: {sprites - badSprites} / {sprites} identical (all 16 SpriteInfo fields)"
  for m in firstBad do IO.println s!"  first difference: {m}"
  IO.println s!"TOTAL {draws - badDraws} / {draws} draws identical"
  return if badDraws == 0 && labelBad == 0 then 0 else 1

def main (args : List String) : IO UInt32 := do
  hideWindow
  Lean4Terria.Desktop.openWindow 1120 704 "Terraria XNB chat-font fixture"
  try
    let fonts ← Lean4Terria.OriginalDesktopDialogue.Renderer.load
    IO.println s!"Local XNB glyphs: Mouse_Text={fonts.mouseText.glyphs.size}, Item_Stack={fonts.itemStack.glyphs.size}"
    verify fonts.mouseText fonts.itemStack args
  finally Lean4Terria.Desktop.closeWindow
