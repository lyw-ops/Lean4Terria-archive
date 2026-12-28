import Lean.Data.Json
import Lean4Terria.OriginalForestSky

open Lean Lean4Terria OriginalForestSky
open OriginalCollision (Vector)

private def field (row : Json) (key : String) := row.getObjValD key
private def int (value : Json) := value.getInt?.toOption.getD 0
private def real (value : Json) := (value.getNum?.toOption.map JsonNumber.toFloat).getD 0
private def nat (value : Json) := (int value).toNat
private def flag (value : Json) := value.getBool?.toOption.getD false
private def str (value : Json) := value.getStr?.toOption.getD ""
private def arr (value : Json) := value.getArr?.toOption.getD #[]
private def bits (value : Json) := (nat value).toUInt32
private def float32 (value : Json) := Float32.ofBits (bits value)
private def vecBits (v : Vector) := (v.x.toBits, v.y.toBits)
private def vec (value : Json) : Vector :=
  let xy := arr value
  ⟨float32 xy[0]!, float32 xy[1]!⟩
private def rect (value : Json) : Rect :=
  let cells := arr value
  ⟨nat cells[0]!, nat cells[1]!, nat cells[2]!, nat cells[3]!⟩
private def rgba (value : Json) : Rgba :=
  let cells := arr value
  ⟨nat cells[0]!, nat cells[1]!, nat cells[2]!, nat cells[3]!⟩

private def check [BEq α] [Repr α] (path : String) (actual expected : α) : IO Unit := do
  unless actual == expected do
    throw (IO.userError s!"{path}: Lean {repr actual}, native {repr expected}")

private def stateCheck (tag : String) (entity : Entity) (row : Json) : IO Unit := do
  let f := field row
  check (tag ++ " original asset") entity.atlas.name (str (f "texture"))
  check (tag ++ " position") (vecBits entity.position) (vecBits (vec (f "position")))
  check (tag ++ " velocity") (vecBits entity.velocity) (vecBits (vec (f "velocity")))
  check (tag ++ " depth/opacity") (entity.depth.toBits, entity.opacity.toBits)
    (bits (f "depth"), bits (f "opacity"))
  check (tag ++ " source/row/row count/flip")
    (entity.atlas.source entity.row, entity.row, entity.atlas.rows, entity.flipX)
    (rect (f "source"), nat (f "row"), nat (f "rows"), nat (f "effect") == 1)
  check (tag ++ " lifespan/start/active") (entity.life, entity.startFrame, true)
    (nat (f "life"), int (f "start"), flag (f "active"))

private def drawCheck (tag : String) (sprite : Sprite) (row : Json) : IO Unit := do
  let f := field row
  check (tag ++ " original texture and source") (sprite.atlas.name, sprite.source)
    (str (f "texture"), rect (f "source"))
  check (tag ++ " position and origin")
    (vecBits sprite.position, vecBits sprite.origin)
    (vecBits (vec (f "position")), vecBits (vec (f "origin")))
  check (tag ++ " RGBA") sprite.color (rgba (f "rgba"))
  check (tag ++ " rotation/scale/flip/layer")
    (sprite.rotation.toBits, sprite.scale.toBits, sprite.flipX, sprite.layerDepth.toBits)
    (bits (f "rotation"), bits (f "scale"), nat (f "effects") == 1, bits (f "depth"))

private def replayScenario (data : Json) : IO Unit := do
  let label := str (field data "label")
  let info := field data "constructor"
  let dims : Vector := ⟨OriginalCollision.single (int (field info "width")),
    OriginalCollision.single (int (field info "height"))⟩
  let startWind := float32 (field data "startWind")
  let surface := real (field info "surface")
  let kindId := (nat (field info "kind")).toUInt8
  let initialCam : Camera := ⟨vec (field info "camera"), dims⟩
  let seed := int (field info "seed")
  let initial : SpawnView := {
    playerCenter := vec (field info "center")
    camera := initialCam, worldSurface := surface, visualWind := startWind
    virtualSize := vec (field info "virtualSize") }
  let some kind := Kind.ofTypeId kindId | throw (IO.userError "Missing native kind")
  let (entity, fastSeed) := construct kind seed initial
  check (label ++ " constructor RNG tail") fastSeed (nat (field (field data "random") "final")).toUInt64
  let start : Sky := { frameCounter := int (field data "beforeTick") }
  let some initialSky := start.spawn ⟨1, kindId, seed⟩ initial | throw (IO.userError "Missing constructor")
  check (label ++ " construction") initialSky.entities #[entity]
  let mut sky := initialSky
  let natives := arr (field data "initial")
  check (label ++ " initial count") natives.size sky.entities.size
  stateCheck (label ++ " new entity") entity natives[0]!
  let beforeView : DrawView := {
    camera := initialCam, color := ⟨132, 157, 211, 255⟩, atmosphere := 0.91
    minDepth := float32 (field data "initialMin"), maxDepth := float32 (field data "initialMax") }
  let beforeSprites := (sky.draw beforeView).2
  let beforeDraws := arr (field data "initialDraws")
  check (label ++ " after-packet Draw count") beforeSprites.size beforeDraws.size
  for (sprite, native) in beforeSprites.zip beforeDraws do drawCheck (label ++ " after packet") sprite native
  let mut drawn := beforeDraws.size
  let rows := arr (field data "frames")
  for row in rows do
    let f := field row
    let tag := s!"{label} frame {nat (f "tick")}"
    let camera : Camera := ⟨vec (f "camera"), dims⟩
    let wind := float32 (f "wind")
    let conflict := flag (f "conflict")
    let spawn := f "nextSpawn"
    if spawn != Json.null then
      let request : OriginalForestAmbience.SkySpawn :=
        ⟨1, (nat (field spawn "kind")).toUInt8, int (field spawn "seed")⟩
      let some next := sky.spawn request { initial with camera, visualWind := wind } conflict
        | throw (IO.userError "Missing repeat constructor")
      sky := next
    let motion : Motion := {
      worldSurface := surface, visualWind := wind
      dayTime := flag (f "day"), raining := !flag (f "dry"), eclipse := flag (f "eclipse") }
    sky := sky.update { motion, paused := flag (f "paused"), conflict, dayRate := nat (f "dayRate") }
    let drawView : DrawView := {
      camera, atmosphere := float32 (f "atmo"), color := rgba (f "color")
      oceanScreenY := float32 (f "waterLine"), oceanOpacity := float32 (f "ocean")
      minDepth := float32 (f "minDepth"), maxDepth := float32 (f "maxDepth"), gameMenu := flag (f "menu") }
    let (next, sprites) := sky.draw drawView
    sky := next
    let entities := arr (f "entities")
    let draws := arr (f "draws")
    check (tag ++ " sky clock/active/count/Draw count") (sky.frameCounter, sky.active, sky.entities.size, sprites.size)
      (int (f "frame"), flag (f "isActive"), entities.size, draws.size)
    for (state, native) in sky.entities.zip entities do stateCheck tag state native
    for (sprite, native) in sprites.zip draws do drawCheck tag sprite native
    drawn := drawn + draws.size
  if kindId == 0 then
    check (label ++ " completed lifecycle") (sky.entities.size, sky.active) (0, false)
  IO.println s!"{label}: {rows.size} game ticks, {drawn} native SpriteBatch.Draw calls, final {sky.entities.size} entities (active {sky.active})"

def main (args : List String) : IO Unit := do
  match args with
  | [capture] =>
    let data ← IO.ofExcept (Json.parse (← IO.FS.readFile capture))
    for row in arr data do replayScenario row
  | _ => throw (IO.userError "Expected native capture")
