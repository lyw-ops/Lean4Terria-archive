import Lean4Terria.OriginalSkeletronPresentation
import Lean

open Lean Lean4Terria OriginalSkeletronPresentation
open OriginalForestChatLayout (Font Sprite Color Rect draw)

def need (ok : Bool) (text : String) : Except String Unit :=
  if ok then pure () else throw text

def get [FromJson α] (row : Json) (field : String) : Except String α := row.getObjValAs? α field

def vec2 (row : Json) (field : String) : Except String (Float32 × Float32) := do
  let bits : Array Nat ← get row field
  let #[x,y] := bits | throw s!"{field} must contain two Float32 words"
  return (Float32.ofBits x.toUInt32, Float32.ofBits y.toUInt32)

def color32 (bits : Nat) : Color :=
  ⟨bits % 256, bits / 256 % 256, bits / 65536 % 256, bits / 16777216 % 256⟩

def nativeSprite (row : Json) : Except String Sprite := do
  let texture : String ← get row "texture"
  let (asset, w, h) := if texture == "bar" then ("Images/UI/UI_BossBar", 516, 348) else ("Images/NPC_Head_Boss_19", 26, 30)
  let (px, py) ← vec2 row "position"
  let src : Array Int ← get row "source"
  let #[x, y, sw, sh] := src | throw "invalid native rectangle"
  let color : Nat ← get row "color"
  let rotation : Nat ← get row "rotation"
  let (ox, oy) ← vec2 row "origin"
  let (sx, sy) ← vec2 row "scale"
  let depth : Nat ← get row "depth"
  let effects : Nat ← get row "effect"
  return draw asset w h px py (some ⟨x, y, sw, sh⟩) (color32 color)
    (Float32.ofBits rotation.toUInt32) ox oy sx sy effects (Float32.ofBits depth.toUInt32)

def spriteBits (s : Sprite) : Array UInt32 :=
  #[s.sourceX, s.sourceY, s.sourceW, s.sourceH, s.destX, s.destY, s.destW, s.destH,
    s.originX, s.originY, s.rotSin, s.rotCos, s.depth].map (·.toBits)

def checkSprites (label : String) (got want : Array Sprite) : Except String Unit := do
  need (got.size == want.size) s!"{label} sprite length {got.size} vs {want.size}"
  for i in [:want.size] do
    let a := got[i]!
    let b := want[i]!
    need (a.tex == b.tex && spriteBits a == spriteBits b && a.color == b.color && a.effects == b.effects)
      s!"{label} sprite {i}\nactual {repr a}\nnative {repr b}"

def fixtureFont : Font := Font.parse "testItemStack" "F 0 18 120\nP 32,32\nG 120 0 0 0 8 16 0 0 8 16 0 1090519040 0"

def textureCases (cases : Array Json) : Except String (Nat × Nat) := do
  let mut icons := 0
  let mut glyphs := 0
  for row in cases do
    let width : Nat ← get row "width"
    let height : Nat ← get row "height"
    let life : Int ← get row "life"
    let showText : Bool ← get row "showText"
    let want : Array Json ← get row "sprites"
    let want ← want.mapM nativeSprite
    let label := s!"{width}×{height} life {life}"
    checkSprites (label ++ " meter") (meter width height life 4400) want
    icons := icons + want.size
    let labels : Array Json ← get row "text"
    need (showText == !labels.isEmpty) s!"{label} native text state"
    if showText then
      let mut want := #[]
      for r in labels do
        let label : String ← get r "text"
        let (x,y) ← vec2 r "position"
        let (ox,oy) ← vec2 r "origin"
        let color : Nat ← get r "color"
        let scale : Nat ← get r "scale"
        let scale := Float32.ofBits scale.toUInt32
        want := want ++ (← fixtureFont.drawString label x y (color32 color) ox oy scale scale)
      checkSprites (label ++ " text") (← meterText fixtureFont width height life 4400) want
      glyphs := glyphs + want.size
  return (icons, glyphs)

def screen : OriginalStarterMelee.Rect := ⟨1750, 1820, 1120, 704⟩

def actor (slot kind : Nat) (x : Float32) (active : Bool) : OriginalCombat.Actor :=
  if kind != 35 && kind != 36 then .savedNpc kind else
    .skeletronPart {
      slot, active, typeId := kind, position := ⟨x, 2250⟩,
      width := if kind == 35 then 80 else 52, height := if kind == 35 then 102 else 52,
      life := 1, lifeMax := 4400, damage := 32, defense := 10, aiStyle := 11, timeLeft := 749 }

def trackingCases (cases : Array Json) : Except String Nat := do
  let mut count := 0
  for row in cases do
    let label : String ← get row "label"
    let steps : Array Json ← get row "steps"
    let mut past := none
    for frame in steps do
      let parts : Array Json ← get frame "parts"
      let mut actors := Array.replicate 200 OriginalCombat.Actor.empty
      for r in parts do
        let slot : Nat ← get r "slot"
        let kind : Nat ← get r "type"
        let x : Nat ← get r "x"
        let active : Bool ← get r "active"
        actors := actors.set! slot (actor slot kind (Float32.ofBits x.toUInt32) active)
      past := track past actors screen ⟨2210, 2321⟩
      let want : Int ← get frame "track"
      need ((past.map Int.ofNat).getD (-1) == want)
        s!"{label}, got {past}, expected {want}"
      count := count + 1
  return count

def musicCases (cases : Array Json) : Except String Nat := do
  for row in cases do
    let kind : Nat ← get row "type"
    let x : Nat ← get row "x"
    let active : Bool ← get row "active"
    let cue : Nat ← get row "music"
    let x := Float32.ofBits x.toUInt32
    let got := musicNearby #[actor 0 kind x active] screen
    need (got == (cue == 104)) s!"type {kind}, x {x}, active {active}. Lean {got}, native cue {cue}"
  return cases.size

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected native capture path")
  let row ← IO.ofExcept ((Json.parse (← IO.FS.readFile path)).mapError IO.userError)
  let result : Except String String := do
    let styles : Array Json ← get row "styles"
    let (sprites, glyphs) ← textureCases styles
    let tracking ← trackingCases (← get row "tracking")
    let music ← musicCases (← get row "music")
    return s!"PASS {styles.size} health bar cases, {sprites} sprite calls, {glyphs} glyph placements, {tracking} target steps and {music} native music queries."
  IO.println (← IO.ofExcept (result.mapError IO.userError))
