import Lean.Data.Json
import Lean4Terria.OriginalForestSkyLighting

open Lean Lean4Terria OriginalForestSky OriginalForestSkyLighting

private def nat (value : Json) : Nat := value.getNat?.toOption.getD 0
private def f32 (value : Json) : Float32 := Float32.ofBits (nat value).toUInt32
private def f64 (value : Json) : Float := Float.ofBits (nat value).toUInt64
private def rgba (value : Json) : Rgba :=
  let channels := value.getArr?.toOption.getD #[]
  ⟨nat channels[0]!, nat channels[1]!, nat channels[2]!, nat channels[3]!⟩

private def check [BEq α] [Repr α] (label : String) (actual expected : α) : IO Unit :=
  unless actual == expected do throw (IO.userError s!"{label}: Lean {repr actual}, desktop {repr expected}")

private def bird : Entity :=
  { kind := .birdsV, position := ⟨35561.703125, 626.7744140625⟩, depth := 5.438783645629883
    atlas := .birdsVShape, flipX := true, life := 5880, opacity := 1 }

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "Expected native sample path")
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let samples ← IO.ofExcept ((data.getObjValD "cases").getArr?)
  let mut grid := 0
  let mut production := 0
  let mut dryExtra := 0
  let mut draws := 0
  let mut previous : Float32 := 1
  for row in samples do
    let field := row.getObjValD
    let label := (field "label").getStr?.toOption.getD ""
    let view : DayView :=
      { time := f64 (field "time"), moonPhase := nat (field "moonPhase")
        worldWidth := nat (field "worldWidth"), worldSurface := f64 (field "surface")
        screenY := f32 (field "screenY"), screenHeight := nat (field "screenHeight")
        previousAtmosphere := f32 (field "previousAtmo") }
    let result := forestDay view
    let tag := s!"{label} time {view.time} moon {view.moonPhase} world {view.worldWidth} y {view.screenY} previous atmo {view.previousAtmosphere}"
    check (tag ++ " SetBackColor") result.beforeAtmosphere (rgba (field "before"))
    check (tag ++ " background RGBA") result.color (rgba (field "color"))
    check (tag ++ " atmo bits") result.atmosphere.toBits (f32 (field "atmosphere")).toBits
    if label == "day-grid" then grid := grid + 1
    if label == "dry-weather" then dryExtra := dryExtra + 1
    if label.startsWith "production-" then
      check (tag ++ " previous draw atmo") view.previousAtmosphere.toBits previous.toBits
      previous := result.atmosphere
      production := production + 1
    let nativeDraws ← IO.ofExcept (field "draws").getArr?
    for nativeDraw in nativeDraws do
      let draw := nativeDraw.getObjValD
      check (tag ++ " Draw input RGBA") result.color (rgba (draw "inputColor"))
      check (tag ++ " Draw input atmo bits") result.atmosphere.toBits (f32 (draw "atmo")).toBits
      let camera : Camera :=
        ⟨⟨f32 (field "screenX"), view.screenY⟩, ⟨1120, view.screenHeight.toFloat32⟩⟩
      let some sprite := bird.draw {
        camera, color := result.color, atmosphere := result.atmosphere, minDepth := 5
        maxDepth := 1 / 0.15 } | throw (IO.userError "Expected Bird in mountain depth range")
      check (tag ++ " Bird SpriteBatch RGBA") sprite.color (rgba (draw "rgba"))
      let position ← IO.ofExcept (draw "position").getArr?
      check (tag ++ " Bird SpriteBatch position")
        (sprite.position.x.toBits, sprite.position.y.toBits)
        ((f32 position[0]!).toBits, (f32 position[1]!).toBits)
      draws := draws + 1
  check "day grid count" grid 10608
  check "production count" production 4920
  check "dry weather variations" dryExtra 3
  check "background pass draw count" draws 3
  IO.println s!"{grid} daytime grid samples, {production} production frames and {dryExtra} dry weather variations matched native RGBA and Float32 atmosphere."
  IO.println s!"{draws} native Bird Draw calls in the surface mountain pass matched RGBA and position."
