import Lean.Data.Json
import Lean4Terria.OriginalStorageRename.Keyboard

/-! Compares `OriginalStorageRename.Keyboard.layout` with the dimensions the original
`UIElement.Recalculate` computed for the same keyboard tree (harness/ui_layout_probe.py), bit for bit.
usage: lake env lean --run CheckKeyboard.lean [--control-scale] <dir>  (the control shifts UIScale by 0.001)   (reads data/font_death_text.json, results/ui_layout.json) -/

open Lean Lean4Terria
open OriginalStorageRename.Keyboard

private def num (j : Json) : Float32 :=
  match j.getNum? with
  | .ok n => n.toFloat.toFloat32
  | .error _ => 0

/-- `ReLogic.Graphics.DynamicSpriteFont.MeasureString(text).X` for one line, per UTF-16 unit. -/
def measureWith (glyphs : Std.HashMap UInt16 (Float32 × Float32 × Float32)) (fallback : Float32 × Float32 × Float32)
    (spacing : Float32) (text : String) : Float32 := Id.run do
  let mut x : Float32 := 0
  let mut pending : Float32 := 0
  let mut first := true
  for unit in OriginalStorageRename.utf16 text do
    let (left, width, right) := glyphs.getD unit fallback
    let left := if first then max left 0 else left
    if !first then x := x + (spacing + pending)
    x := x + (left + width)
    pending := right
    first := false
  return x + max pending 0

private def bits (v : Float32) : UInt32 :=
  let b := v.toBits
  if b == 0x80000000 then 0 else b

private def partName : Part → String
  | .panel => "panel" | .textBox => "textBox" | .label => "label"
  | .gamepadLayer => "gamepadLayer" | .desktopLayer => "desktopLayer" | .keyPanel => "keyPanel"
  | .key i => s!"key{i}" | .shift => "shift" | .shiftIcon => "shiftIcon" | .symbols => "symbols"
  | .space => "space" | .backspace => "backspace" | .backspaceIcon => "backspaceIcon"
  | .save => "save" | .cancel => "cancel" | .saveText => "saveText" | .cancelText => "cancelText"

def main (args : List String) : IO UInt32 := do
  let control := args.contains "--control-scale"
  let dir := (args.filter (· != "--control-scale")).head!
  let font ← IO.ofExcept (Json.parse (← IO.FS.readFile s!"{dir}/data/font_death_text.json"))
  let header := font.getObjValD "font"
  let mut glyphs : Std.HashMap UInt16 (Float32 × Float32 × Float32) := {}
  match font.getObjValD "glyphs" with
  | .obj kvs =>
    for (k, v) in kvs.toArray do
      let units := OriginalStorageRename.utf16 k
      if units.size == 1 then
        glyphs := glyphs.insert units[0]! (num (v.getObjValD "left"), num (v.getObjValD "width"), num (v.getObjValD "right"))
  | _ => throw (IO.userError "font glyphs missing")
  let defaultChar := (header.getObjValAs? String "defaultCharacter").toOption.getD "*"
  let fallback := glyphs.getD (OriginalStorageRename.utf16 defaultChar)[0]! (0, 0, 0)
  let measure := measureWith glyphs fallback (num (header.getObjValD "spacing"))
  let rows ← IO.ofExcept ((Json.parse (← IO.FS.readFile s!"{dir}/results/ui_layout.json")).bind (·.getArr?))
  let mut ok := 0
  let mut total := 0
  let mut configsOk := 0
  for row in rows do
    let c := row.getObjValD "config"
    let b (k : String) := (c.getObjValAs? Bool k).toOption.getD false
    let view : View := {
      screenWidth := num (c.getObjValD "screenWidth"), screenHeight := num (c.getObjValD "screenHeight")
      uiScale := num (c.getObjValD "uiScale") + (if control then 0.001 else 0), gamepadHints := b "gamepadHints", parked := b "parked"
      text := (c.getObjValAs? String "text").toOption.getD "", keyState := (c.getObjValAs? Nat "keyState").toOption.getD 0
      saveHovered := b "saveHovered", cancelHovered := b "cancelHovered" }
    let placed := layout view measure
    let elements := row.getObjValD "elements"
    let mut configOk := true
    let tw := num (row.getObjValD "textWidth")
    if bits (measure view.text) != bits tw then
      configOk := false
      IO.println s!"measure differs for {view.text}: lean {measure view.text} original {tw}"
    for p in placed do
      let e := elements.getObjValD (partName p.part)
      let want (k : String) : Array UInt32 :=
        ((e.getObjValD k).getArr?.toOption.getD #[]).map fun v => (v.getNat?.toOption.getD 0).toUInt32
      let got (box : Box) : Array UInt32 := #[bits box.x, bits box.y, bits box.width, bits box.height]
      total := total + 1
      if got p.dims == want "_dimensionsBits" && got p.inner == want "_innerDimensionsBits" then ok := ok + 1
      else
        configOk := false
        if !control then IO.println s!"MISMATCH {view.screenWidth}x{view.screenHeight}@{view.uiScale} hints={view.gamepadHints} {partName p.part}: lean {repr p.dims} / {repr p.inner}"
    let expectedCount := match elements with
      | .obj kvs => kvs.size
      | _ => 0
    if expectedCount != placed.size then
      configOk := false
      IO.println s!"element count lean {placed.size} original {expectedCount}"
    if configOk then configsOk := configsOk + 1
  IO.println s!"keyboard layout: {configsOk}/{rows.size} configurations, {ok}/{total} elements bit-identical (dimensions and inner dimensions)"
  return if ok == total && configsOk == rows.size then 0 else 1
