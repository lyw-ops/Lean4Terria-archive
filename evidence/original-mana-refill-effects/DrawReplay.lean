import Lean.Data.Json
import Lean4Terria.OriginalManaRefillEffects
open Lean Lean4Terria
open OriginalManaRefillEffects
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def n (j : Json) := j.getNat?.toOption.getD 0
private def b (j : Json) := j.getBool?.toOption.getD false
private def f := Json.getObjValD
private def num (j : Json) := Float32.ofBits (n j).toUInt32
private def color (j : Json) : OriginalForestChatLayout.Color :=
 let value := (n j).toUInt32
 ⟨(value &&& 255).toNat,((value >>> 8) &&& 255).toNat,((value >>> 16) &&& 255).toNat,(value >>> 24).toNat⟩
private def check [BEq α] [Repr α] (label : String) (a b : α) : IO Unit := do
 unless a == b do throw (IO.userError s!"{label}: Lean {repr a}, original {repr b}")
private def sprite (actual : OriginalForestChatLayout.Sprite) (expected : Json) : IO Unit := do
 check "texture" actual.tex ((f expected "texture").getStr?.toOption.getD "")
 let values := (f expected "values").getObjValD
 let a := #[actual.sourceX,actual.sourceY,actual.sourceW,actual.sourceH,actual.destX,actual.destY,
  actual.destW,actual.destH,actual.originX,actual.originY,actual.rotSin,actual.rotCos,actual.depth]
 let names := #["sourceX","sourceY","sourceW","sourceH","destinationX","destinationY","destinationW","destinationH","originX","originY","rotationSin","rotationCos","depth"]
 for i in [:names.size] do check names[i]! a[i]!.toBits (n (values names[i]!)).toUInt32
 check "color/effects" (actual.color,actual.effects) ((n (values "color")).toUInt32,n (values "effects"))
def main (args : List String) : IO Unit := do
 let [path] := args | throw (IO.userError "expected native draw trace")
 let j ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
 let mut sprites := 0
 for c in arr (f j "draws") do
  let pos := arr (f c "position")
  let p : Particle := { dust := {
   slot := 0,request := { position := ⟨num pos[0]!,num pos[1]!⟩,width := 20,height := 42,typeId := 45,alpha := 255 }
   position := ⟨num pos[0]!,num pos[1]!⟩,velocity := ⟨0,0⟩
   frame := ⟨450,10,8,8⟩,scale := num (f c "scale"),rotation := num (f c "rotation"),noGravity := true } }
  let camera := arr (f c "camera")
  let camera := if camera.isEmpty then ⟨0,0⟩ else (⟨num camera[0]!,num camera[1]!⟩ : OriginalCollision.Vector)
  let result := p.draw ⟨camera,1120,704⟩ 0x6080c0ff
  check "draw RNG unchanged" (f c "rngBefore").compress (f c "rngAfter").compress
  check "DrawDust active writeback" result.particle.active (b (f c "active"))
  check "sprite count" result.sprites.size (arr (f c "sprites")).size
  for i in [:result.sprites.size] do sprite result.sprites[i]! (arr (f c "sprites"))[i]!
  sprites := sprites+result.sprites.size
 IO.println s!"PASS {(arr (f j "draws")).size} real Main.DrawDust calls, {sprites} native FNA sprites, culling/active writeback and every sprite field"
