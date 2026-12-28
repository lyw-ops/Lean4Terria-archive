import Lean.Data.Json
import Lean4Terria.OriginalGore
open Lean Lean4Terria
open OriginalForestChatLayout
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def n (j : Json) := j.getNat?.toOption.getD 0
private def i (j : Json) := j.getInt?.toOption.getD 0
private def f := Json.getObjValD
private def number (j : Json) := ((fromJson? j : Except String Float).toOption.getD 0).toFloat32
private def color (j : Json) : Color :=
  let a := arr j
  ⟨n a[0]!,n a[1]!,n a[2]!,n a[3]!⟩
private def vector (j : Json) : OriginalCollision.Vector :=
  let a := arr j
  ⟨number a[0]!,number a[1]!⟩
private def check [BEq α] [Repr α] (label : String) (a b : α) : IO Unit := do
  unless a == b do throw (IO.userError s!"{label}: Lean {repr a}, original {repr b}")
private def sprite (actual : Sprite) (expected : Json) : IO Unit := do
  check "texture" actual.tex ((f expected "tex").getStr?.toOption.getD "")
  let values := #[actual.sourceX,actual.sourceY,actual.sourceW,actual.sourceH,actual.destX,actual.destY,
    actual.destW,actual.destH,actual.originX,actual.originY,actual.rotSin,actual.rotCos,actual.depth]
  check "13 Single sprite fields" (values.map Float32.toBits) ((arr (f expected "f")).map (fun j => (n j).toUInt32))
  check "color/effects" (actual.color,actual.effects) ((n (f expected "color")).toUInt32,n (f expected "effects"))

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected original DrawGore trace")
  let j ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  for c in arr (f j "cases") do
    let p : OriginalGore.Particle := {
      typeId := n (f c "type"), active := true, position := vector (f c "position")
      rotation := number (f c "rotation"), scale := number (f c "scale"), alpha := i (f c "alpha") }
    let result ← IO.ofExcept (OriginalGore.sprite p (vector (f c "camera")) (color (f c "light")))
    let some result := result | throw (IO.userError "expected active sprite")
    check "sprite count" (arr (f c "sprites")).size 1
    sprite result (arr (f c "sprites"))[0]!
  for c in arr (f j "alphas") do
    let p : OriginalGore.Particle := { typeId := n (f c "type"),alpha := i (f c "alpha") }
    check "GetAlpha" (OriginalGore.getAlpha p (color (f c "light"))).packed (color (f c "result")).packed
  IO.println s!"PASS {(arr (f j "cases")).size} real DrawGore sprites and {(arr (f j "alphas")).size} GetAlpha results"
