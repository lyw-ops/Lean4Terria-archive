import Lean
import Lean4Terria.OriginalPlayerMovement
import Lean4Terria.OriginalSpawn
import Lean4Terria.OriginalTileRules

open Lean Lean4Terria.OriginalPlayerMovement
open Lean4Terria.OriginalCollision (Grid Vector)
open Lean4Terria.OriginalWorld (Tile Terrain decode)

structure Cell where
  x : Nat
  y : Nat
  type : Nat
  deriving FromJson

structure Snapshot where
  position : Array Nat
  velocity : Array Nat
  gravity : Nat
  gravDir : Nat
  direction : Int
  fallStart : Int
  jump : Int
  jumpHeight : Int
  jumpSpeed : Nat
  releaseJump : Bool
  justJumped : Bool
  rocketRelease : Bool
  sliding : Bool
  slideDir : Int
  maxRunSpeed : Nat
  accRunSpeed : Nat
  maxFallSpeed : Nat
  runAcceleration : Nat
  runSlowdown : Nat
  gfxOffY : Nat
  stepSpeed : Nat
  dashDelay : Int
  onWrongGround : Bool
  up : Option Bool
  down : Option Bool
  sloping : Option Bool
  stairFall : Bool
  deriving FromJson, ToJson, BEq, Repr

deriving instance FromJson for Controls

structure Event where
  method : String
  controls : Controls
  after : Snapshot
  deriving FromJson


structure Trace where
  name : String
  layout : String
  initial : Snapshot
  events : Array Event
  deriving FromJson

structure Suite where
  layouts : Std.TreeMap String (Array Cell)
  cases : Array Trace
  deriving FromJson

private def ofBits (n : Nat) : Float32 := Float32.ofBits n.toUInt32
private def vector (a : Array Nat) : Vector := ⟨ofBits a[0]!, ofBits a[1]!⟩

private def state (s : Snapshot) : State :=
  { body :=
      { position := vector s.position
        velocity := vector s.velocity
        gravity := ofBits s.gravity
        gravityDirection := ofBits s.gravDir
        jump := s.jump
        fallStart := s.fallStart
        gfxOffY := ofBits s.gfxOffY
        stepSpeed := ofBits s.stepSpeed
        stairFall := s.stairFall
        sloping := s.sloping.getD false
        collision := { up := s.up.getD false, down := s.down.getD false } }
    direction := s.direction
    releaseJump := s.releaseJump
    justJumped := s.justJumped
    rocketRelease := s.rocketRelease
    sliding := s.sliding
    slideDir := s.slideDir
    maxRunSpeed := ofBits s.maxRunSpeed
    accRunSpeed := ofBits s.accRunSpeed
    maxFallSpeed := ofBits s.maxFallSpeed
    runAcceleration := ofBits s.runAcceleration
    runSlowdown := ofBits s.runSlowdown
    jumpHeight := s.jumpHeight
    jumpSpeed := ofBits s.jumpSpeed
    dashDelay := s.dashDelay
    onWrongGround := s.onWrongGround }

private def bits (value : Float32) : Nat := value.toBits.toNat
private def vectorBits (value : Vector) : Array Nat := #[bits value.x, bits value.y]
private def snapshot (s : State) (fields : Snapshot) : Snapshot :=
  { position := vectorBits s.body.position
    velocity := vectorBits s.body.velocity
    gravity := bits s.body.gravity
    gravDir := bits s.body.gravityDirection
    direction := s.direction
    fallStart := s.body.fallStart
    jump := s.body.jump
    jumpHeight := s.jumpHeight
    jumpSpeed := bits s.jumpSpeed
    releaseJump := s.releaseJump
    justJumped := s.justJumped
    rocketRelease := s.rocketRelease
    sliding := s.sliding
    slideDir := s.slideDir
    maxRunSpeed := bits s.maxRunSpeed
    accRunSpeed := bits s.accRunSpeed
    maxFallSpeed := bits s.maxFallSpeed
    runAcceleration := bits s.runAcceleration
    runSlowdown := bits s.runSlowdown
    gfxOffY := bits s.body.gfxOffY
    stepSpeed := bits s.body.stepSpeed
    dashDelay := s.dashDelay
    onWrongGround := s.onWrongGround
    up := fields.up.map fun _ => s.body.collision.up
    down := fields.down.map fun _ => s.body.collision.down
    sloping := fields.sloping.map fun _ => s.body.sloping
    stairFall := s.body.stairFall }

private def grid (cells : Array Cell) : Grid :=
  let tiles : Std.HashMap (Nat × Nat) Tile := cells.foldl (fun m c =>
    m.insert (c.x, c.y) { id := some c.type.toUInt16 }) {}
  { width := 4200
    height := 1200
    tileAt := fun x y => tiles.getD (x, y) default
    rules := fun id => { solid := true, solidTop := id == 19, platform := id == 19 } }

private def advance (s : State) (world : Grid) (surface : Float) (event : Event) : Except String State := do
  match event.method with
  | "HorizontalMovement" => return s.horizontalMovement event.controls
  | "JumpMovement" => return s.jumpMovement event.controls
  | "Update" => return (s.prepareDryTick world.width surface).stepOnFoot world event.controls
  | unknown => throw s!"Unexpected method {unknown}"

def main (args : List String) : IO Unit := do
  let (filename, worldPath) ← match args with
    | [filename] => pure (filename, none)
    | [filename, worldPath] => pure (filename, some worldPath)
    | _ => throw (IO.userError "Usage: compare INPUT.json [WORLD.wld]")
  let terrain : Option Terrain ← worldPath.mapM fun path => do
    let bytes ← IO.FS.readBinFile path
    IO.ofExcept ((decode bytes).mapError IO.userError)
  let raw ← IO.FS.readFile filename
  let suite : Suite ← IO.ofExcept ((Json.parse raw >>= fromJson?) |>.mapError IO.userError)
  let mut counts : Std.TreeMap String (Nat × Nat) := {}
  let mut failed : Nat := 0
  for trace in suite.cases do
    let mut s := state trace.initial
    let world := match terrain with
      | some t => Grid.ofTerrain t Lean4Terria.OriginalTileRules.collision
      | none => grid (suite.layouts.getD trace.layout #[])
    let surface := terrain.map (·.header.surface) |>.getD 323
    if let some t := terrain then
      let spawn := Lean4Terria.OriginalSpawn.worldSpawn world
        (fun id => Lean4Terria.OriginalTileRules.canHurtAtSpawn id) t.header.spawnX t.header.spawnY
      let position := spawn.position s.body.width s.body.height
      unless !spawn.requiresClearance && vectorBits position == trace.initial.position do
        throw (IO.userError s!"{trace.name}: native spawn {repr s.body.position} vs {repr position}")
      let fallStart := Lean4Terria.OriginalCollision.tileIndex position.y
      unless fallStart == s.body.fallStart do
        throw (IO.userError s!"{trace.name}: native fallStart {s.body.fallStart} vs {fallStart}")
      s := { s with body := { s.body with position, fallStart } }
    for h : i in [:trace.events.size] do
      let e := trace.events[i]
      s ← IO.ofExcept ((advance s world surface e).mapError IO.userError)
      let actual := snapshot s e.after
      let matchNative := actual == e.after
      let (matched, total) := counts.getD e.method (0, 0)
      counts := counts.insert e.method (matched + matchNative.toNat, total + 1)
      if !matchNative then
        failed := failed + 1
        if failed ≤ 30 then
          let fields := ((toJson actual).getObj?.toOption.get!).toList
          let wanted := toJson e.after
          let diffs := fields.filterMap fun (field, value) =>
            let expected := (wanted.getObjVal? field).toOption.get!
            if expected == value then none else some s!"{field} expected {expected.compress} actual {value.compress}"
          IO.eprintln s!"{trace.name} tick {i} ({e.method}): {String.intercalate ", " diffs}"
  for (method, matched, total) in counts.toList do
    IO.println s!"{method}: {matched}/{total}"
  IO.println s!"{suite.cases.size} sequential runs"
  unless failed == 0 do throw (IO.userError s!"{failed} native state mismatches")
