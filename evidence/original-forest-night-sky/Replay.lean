import Lean.Data.Json
import Lean4Terria.OriginalForestNightSky

open Lean Lean4Terria OriginalForestNightSky

private def integer (j : Json) : Int := j.getInt?.toOption.getD 0
private def nat (j : Json) : Nat := (integer j).toNat
private def array (j : Json) : Array Json := j.getArr?.toOption.getD #[]
private def f32 (j : Json) : Float32 := Float32.ofBits (nat j).toUInt32
private def f64 (j : Json) : Float := Float.ofBits (nat j).toUInt64
private def boolean (j : Json) : Bool := j.getBool?.toOption.getD false
private def string (j : Json) : String := j.getStr?.toOption.getD ""

private def check [BEq α] [Repr α] (tag : String) (actual expected : α) : IO Unit := do
  unless actual == expected do
    throw <| IO.userError s!"{tag}: Lean {repr actual}; native {repr expected}"

private def rgba (color : OriginalForestSky.Rgba) : Array Nat :=
  #[color.r, color.g, color.b, color.a]

private def bits (v : OriginalCollision.Vector) : Array Nat :=
  #[v.x.toBits.toNat, v.y.toBits.toNat]

private def vecCheck (label : String) (v : OriginalCollision.Vector) (expected : Json) :
    IO Unit := check label (bits v) ((array expected).map nat)

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "Expected a native capture JSON")
  let doc ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let rows := array (doc.getObjValD "cases")
  unless rows.size == 4820 do throw (IO.userError "Expected the 4,820 native sample corpus")
  let mut moonCount := 0
  let mut dryNightCount := 0
  let mut phases := #[]
  let mut textures := #[]
  let mut views := #[]
  for (row, i) in rows.zipIdx do
    let field := row.getObjValD
    let label := s!"{string (field "label")} [{i}]"
    let view : View := {
      time := f64 (field "time"), dayTime := boolean (field "dayTime")
      moonPhase := nat (field "moonPhase"), moonType := nat (field "moonType")
      worldWidth := nat (field "worldWidth"), worldSurface := f64 (field "surface")
      screenY := f32 (field "screenY"), screenWidth := nat (field "screenWidth")
      screenHeight := nat (field "screenHeight"), previousAtmosphere := f32 (field "previousAtmo") }
    let result := frame view
    check (label ++ " scene top") (backdropTop view.toDayView) (integer (field "bgTopY"))
    check (label ++ " before atmosphere") (rgba result.lighting.beforeAtmosphere) ((array (field "before")).map nat)
    check (label ++ " sky RGBA") (rgba result.lighting.color) ((array (field "color")).map nat)
    check (label ++ " atmosphere bits") result.lighting.atmosphere.toBits.toNat (nat (field "atmosphere"))
    check (label ++ " native SetBackColor moon tint") (#[255, 255, 255, 255] : Array Nat)
      ((array (field "moonTint")).map nat)
    if !view.dayTime then dryNightCount := dryNightCount + 1
    let native := array (field "draws")
    match result.moon with
    | none => check (label ++ " moon draw count") native.size 0
    | some moon =>
      check (label ++ " moon draw count") native.size 1
      let m := native[0]!.getObjValD
      let s := moon.source
      check (label ++ " texture") moon.texturePath ("Images/" ++ string (m "texture"))
      check (label ++ " source rectangle") #[s.x, s.y, s.width, s.height] ((array (m "source")).map nat)
      check (label ++ " Draw RGBA") (rgba moon.tint) ((array (m "rgba")).map nat)
      vecCheck (label ++ " position bits") moon.position (m "position")
      vecCheck (label ++ " origin bits") moon.origin (m "origin")
      check (label ++ " rotation bits") moon.rotation.toBits.toNat (nat (m "rotation"))
      check (label ++ " scale bits") moon.scale.toBits.toNat (nat (m "scale"))
      check (label ++ " effect bits") (nat (m "effects")) 0
      check (label ++ " depth bits") (nat (m "depth")) 0
      vecCheck (label ++ " normalized position bits") moon.normalizedPosition (field "lastCelestialPosition")
      moonCount := moonCount + 1
      if !phases.contains view.moonPhase then phases := phases.push view.moonPhase
      if !textures.contains moon.texture then textures := textures.push moon.texture
      let size := (view.screenWidth, view.screenHeight)
      if !views.contains size then views := views.push size
  check "dry night count" dryNightCount 4628
  check "native moon draws" moonCount 4508
  check "ordinary lunar phases" phases (List.range 8).toArray
  check "ordinary moon textures" textures (List.range 9).toArray
  check "view sizes" views #[(1120, 704), (1537, 865)]
  IO.println s!"Native dry-sky samples: {rows.size}, including {dryNightCount} night samples."
  IO.println s!"SpriteBatch moon draws matched: {moonCount}; 8 phases, 9 textures, viewports {repr views}."
  IO.println "Sky RGBA before and after atmosphere, atmosphere bits and the complete moon arguments matched."
