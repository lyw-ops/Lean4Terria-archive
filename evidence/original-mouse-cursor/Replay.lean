import Lean.Data.Json
import Lean4Terria.OriginalMouseCursor
import Lean4Terria.UnifiedRandom
open Lean Lean4Terria OriginalMouseCursor
open OriginalForestChatLayout (Color Sprite)
open OriginalCursorItemIcon (Clock)
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def n (j : Json) := j.getNat?.toOption.getD 0
private def i (j : Json) := j.getInt?.toOption.getD 0
private def b (j : Json) := j.getBool?.toOption.getD false
private def f := Json.getObjValD
private def num (j : Json) := Float32.ofBits (n j).toUInt32
private def check [BEq α] [Repr α] (label : String) (a b : α) : IO Unit := do
  unless a == b do throw (IO.userError s!"{label}: Lean {repr a}, original {repr b}")
private def color (j : Json) : Color :=
  let v := (n j).toUInt32
  ⟨(v &&& 255).toNat,((v >>> 8) &&& 255).toNat,((v >>> 16) &&& 255).toNat,(v >>> 24).toNat⟩
private def input (j : Json) : Input := {
  mouseX := i (f j "x"), mouseY := i (f j "y"), cursorScale := num (f j "scale")
  cursorColor := color (f j "color"), borderColor := color (f j "border")
  gameMenu := b (f j "menu"), alreadyGrabbingSunOrMoon := b (f j "grabbing") }
private def checkClock (tag : String) (actual : Clock) (cursor : Color) (expected : Json) : IO Unit :=
  check (tag++" clock/color") (actual.alpha.toBits,actual.direction,actual.scale.toBits,cursor.packed)
    ((n (f expected "alpha")).toUInt32,i (f expected "direction"),(n (f expected "scale")).toUInt32,(n (f expected "color")).toUInt32)
private def random (tag : String) (expected : Json) : IO Unit := do
  let rng := UnifiedRandom.seed 42
  check (tag++" random cursor") rng.state.2 (n (f expected "index"))
  check (tag++" full random table") (rng.state.1.map Int32.toInt) ((arr (f expected "table")).map i)
private def sprite (tag : String) (actual : OriginalForestChatLayout.Sprite) (expected : Json) : IO Unit := do
  check (tag++" texture") actual.tex ((f expected "texture").getStr?.toOption.getD "")
  let values := (f expected "values").getObjValD
  let fields := #[actual.sourceX,actual.sourceY,actual.sourceW,actual.sourceH,actual.destX,actual.destY,
    actual.destW,actual.destH,actual.originX,actual.originY,actual.rotSin,actual.rotCos,actual.depth]
  let names := #["sourceX","sourceY","sourceW","sourceH","destinationX","destinationY",
    "destinationW","destinationH","originX","originY","rotationSin","rotationCos","depth"]
  for k in [:fields.size] do check (tag++" "++names[k]!) fields[k]!.toBits (n (values names[k]!)).toUInt32
  check (tag++" color/effects") (actual.color,actual.effects) ((n (values "color")).toUInt32,n (values "effects"))

private def runDraw (tag : String) (j : Json) (override : Option (Clock × Color) := none) : IO Nat := do
  let actualInput := input j
  if let some (clock,cursor) := override then
    check (tag++" independently carried scale/color") (clock.scale.toBits,cursor.packed)
      (actualInput.cursorScale.toBits,actualInput.cursorColor.packed)
  let actualInput := match override with
    | none => actualInput
    | some (clock,cursor) => {actualInput with cursorScale := clock.scale,cursorColor := cursor}
  let thick := drawThick {} actualInput
  check (tag++" ThickMouse") (thickMouse actualInput.borderColor) (b (f j "thick"))
  check (tag++" thick offset") (thick.offset.1.toBits,thick.offset.2.toBits)
    ((n (arr (f j "offset"))[0]!).toUInt32,(n (arr (f j "offset"))[1]!).toUInt32)
  check (tag++" thick sprite count") thick.sprites.size (n (f j "thickCount"))
  let actual := draw {} actualInput
  let expected := arr (f j "sprites")
  check (tag++" total sprite count") actual.size expected.size
  for k in [:expected.size] do sprite s!"{tag} sprite{k}" actual[k]! expected[k]!
  random (tag++" before") (f j "randomBefore")
  random (tag++" after") (f j "randomAfter")
  return actual.size

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected native pointer JSON")
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let initial := f data "initial"
  check "static default mouse" defaultMouseColor.packed (n (f initial "mouse")).toUInt32
  check "static default border" defaultBorderColor.packed (n (f initial "border")).toUInt32
  check "static initial cursor" initialCursorColor.packed (n (f initial "cursor")).toUInt32
  let mut clock : Clock := {}
  let mut cursor : Color := initialCursorColor
  checkClock "initial" clock cursor (f initial "clock")
  let mut calls := 0
  let mut sprites := 0
  let mut updates := 0
  for j in arr (f data "draws") do
    sprites := sprites + (← runDraw s!"matrix{calls}" j)
    calls := calls + 1
  for row in arr (f data "steps") do
    let tick := n (f row "tick")
    checkClock s!"tick{tick} before" clock cursor (f row "before")
    random s!"tick{tick} before clock" (f row "randomBefore")
    let mouse := color (f row "mouse")
    for _ in [:n (f row "updates")] do
      clock := clock.update
      cursor := colorFromClock clock mouse
      updates := updates + 1
    checkClock s!"tick{tick} after update" clock cursor (f row "after")
    for j in arr (f row "draws") do
      sprites := sprites + (← runDraw s!"tick{tick} draw{calls}" j (some (clock,cursor)))
      calls := calls + 1
    checkClock s!"tick{tick} after draw" clock cursor (f row "afterDraw")
    random s!"tick{tick} after clock/draw" (f row "randomAfter")
  IO.println s!"PASS {calls} full DrawThickCursor+DrawCursor pairs / {sprites} FNA sprites / {updates} full CursorColor updates; every sprite field, color, defaults, offset, continuous state and full RNG"
