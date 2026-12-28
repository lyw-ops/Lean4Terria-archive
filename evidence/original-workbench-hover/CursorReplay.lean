import Lean.Data.Json
import Lean4Terria.OriginalCursorItemIcon
import Lean4Terria.UnifiedRandom
open Lean Lean4Terria OriginalCursorItemIcon
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def n (j : Json) := j.getNat?.toOption.getD 0
private def i (j : Json) := j.getInt?.toOption.getD 0
private def b (j : Json) := j.getBool?.toOption.getD false
private def f := Json.getObjValD
private def num (j : Json) := Float32.ofBits (n j).toUInt32
private def check [BEq α] [Repr α] (label : String) (a b : α) : IO Unit := do
  unless a == b do throw (IO.userError s!"{label}: Lean {repr a}, original {repr b}")
private def font : OriginalForestChatLayout.Font := {
  name := "unused", spacing := 0, lineSpacing := 0, default := '?', pages := #[], ranges := #[], glyphs := {} }
private def catalog : OriginalForestGuideCraftGridLayout.Catalog := {
  recipes := {}, textures := {}, mouseText := font, itemStack := font
  items := Std.HashMap.ofList [
    (36, { type := 36, texW := 32, texH := 18 }),
    (148, { type := 148, texW := 12, texH := 20 }),
    (3117, { type := 3117, texW := 16, texH := 20 }),
    (5322, { type := 5322, texW := 12, texH := 20 }) ]
  title := "", guideEmpty := "", guideShowing := "", searchHint := "" }
private def inputs (j : Json) : Input := {
  mouseX := i (f j "x"), mouseY := i (f j "y"), cursorScale := num (f j "scale")
  iconEnabled := b (f j "enabled"), iconID := i (f j "id"), iconPush := i (f j "push")
  iconReversed := b (f j "reversed"), hoveringOverNPC := b (f j "npc"), mouseInterface := b (f j "ui")
  selectedItemType := i (f j "held"), selectedItemAlpha := n (f j "alpha")
  mouseItemType := i (f j "mouseType")
  mouseDisplayItemIsAir := !(i (f j "fakeType") > 0 && i (f j "fakeStack") > 0) &&
    !(i (f j "mouseType") > 0 && i (f j "mouseStack") > 0) }
private def cache (tag : String) (actual : Cache) (expected : Json) : IO Unit := do
  check (tag++" cache") (actual.time,actual.selectedItemID,actual.screenPosition.1.toBits,actual.screenPosition.2.toBits)
    (i (f expected "time"),i (f expected "item"), (n (arr (f expected "position"))[0]!).toUInt32,
      (n (arr (f expected "position"))[1]!).toUInt32)
private def clock (tag : String) (actual : Clock) (expected : Json) : IO Unit := do
  check (tag++" clock") (actual.alpha.toBits,actual.direction,actual.scale.toBits)
    ((n (f expected "alpha")).toUInt32,i (f expected "direction"),(n (f expected "scale")).toUInt32)
private def sprite (tag : String) (actual : OriginalForestChatLayout.Sprite) (expected : Json) : IO Unit := do
  check (tag++" texture") actual.tex ((f expected "texture").getStr?.toOption.getD "")
  let values := (f expected "values").getObjValD
  let fields := #[actual.sourceX,actual.sourceY,actual.sourceW,actual.sourceH,actual.destX,actual.destY,
    actual.destW,actual.destH,actual.originX,actual.originY,actual.rotSin,actual.rotCos,actual.depth]
  let names := #["sourceX","sourceY","sourceW","sourceH","destinationX","destinationY",
    "destinationW","destinationH","originX","originY","rotationSin","rotationCos","depth"]
  for k in [:fields.size] do check (tag++" "++names[k]!) fields[k]!.toBits (n (values names[k]!)).toUInt32
  check (tag++" color/effects") (actual.color,actual.effects) ((n (values "color")).toUInt32,n (values "effects"))
private def runDraw (tag : String) (before : Cache) (j : Json) (overrideScale : Option Float32 := none) : IO Cache := do
  cache (tag++" before") before (f j "before")
  let input := inputs j
  if let some scale := overrideScale then check (tag++" independent cursor scale") scale.toBits input.cursorScale.toBits
  let input := { input with cursorScale := overrideScale.getD input.cursorScale }
  let result ← IO.ofExcept (draw catalog before input)
  cache (tag++" after") result.cache (f j "after")
  check (tag++" icon ID restored") input.iconID (i (f j "iconID"))
  let expected := arr (f j "sprites")
  check (tag++" sprite count") result.sprites.size expected.size
  for k in [:expected.size] do sprite s!"{tag} sprite{k}" result.sprites[k]! expected[k]!
  let rng := UnifiedRandom.seed 42
  check (tag++" RNG cursor") rng.state.2 (n (f (f j "random") "index"))
  check (tag++" full RNG table") (rng.state.1.map Int32.toInt) ((arr (f (f j "random") "table")).map i)
  return result.cache

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected cursor-icon native JSON")
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  for row in arr (f data "metadata") do
    let id := n (f row "id")
    check s!"candle{id} metadata" (i (f row "alpha"),n (f row "color"),i (f row "glowMask"),b (f row "animation"),b (f row "pulse"))
      (0,0,-1,false,false)
    check s!"candle{id} hitbox" ((arr (f row "hitbox")).map i) (if id == 36 then #[0,0,32,18] else if id == 3117 then #[0,0,16,20] else #[0,0,12,20])
  let mut value : Cache := {}
  let mut calls := 0
  let mut sprites := 0
  for j in arr (f data "draws") do
    value ← runDraw s!"matrix{calls}" value j
    calls := calls + 1
    sprites := sprites + (arr (f j "sprites")).size
  value := {}
  for row in arr (f data "caches") do
    if let .ok item := (f row "remember").getInt? then
      value := value.remember (i (f row "anchorX")) (i (f row "anchorY")) item
    let j := f row "draw"
    value ← runDraw s!"cache{calls}" value j
    calls := calls + 1
    sprites := sprites + (arr (f j "sprites")).size
  value := {}
  let mut time : Clock := {}
  clock "initial" time (f data "initialClock")
  let mut updates := 0
  for row in arr (f data "clockRows") do
    let tick := n (f row "tick")
    clock s!"tick{tick} before" time (f row "before")
    for _ in [:n (f row "updates")] do
      time := time.update
      updates := updates + 1
    clock s!"tick{tick} after updates" time (f row "afterUpdate")
    for j in arr (f row "draws") do
      value ← runDraw s!"clock draw{calls}" value j (some time.scale)
      calls := calls + 1
      sprites := sprites + (arr (f j "sprites")).size
    clock s!"tick{tick} after draws" time (f row "afterDraw")
  for c in arr (f data "clockCases") do
    let mut boundaryClock : Clock := { alpha := num (f c "alpha"), direction := i (f c "direction"), scale := 0 }
    clock "controlled boundary initial" boundaryClock (f c "initial")
    for row in arr (f c "values") do
      boundaryClock := boundaryClock.update
      clock "controlled CursorColor boundary" boundaryClock row
      updates := updates + 1
    let rng := UnifiedRandom.seed 42
    check "boundary RNG cursor" rng.state.2 (n (f (f c "random") "index"))
    check "boundary full RNG table" (rng.state.1.map Int32.toInt) ((arr (f (f c "random") "table")).map i)
  IO.println s!"PASS {calls} full DrawInterface_40 calls / {sprites} FNA sprites, {updates} real CursorColor updates, continuous cache/clock, all sprite fields and full RNG"
