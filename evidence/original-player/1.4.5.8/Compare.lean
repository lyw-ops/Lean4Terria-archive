import Lean
import Lean4Terria.OriginalPlayerCollision

open Lean Lean4Terria.OriginalPlayerCollision
open Lean4Terria.OriginalCollision (Grid Vector)

structure Cell where
  x : Nat
  y : Nat
  id : Nat
  half : Bool
  slope : Nat
  actuated : Bool
  frameY : Int
  deriving FromJson

structure Snapshot where
  position : Array Nat
  velocity : Array Nat
  stairFall : Bool
  gfxOffY : Nat
  stepSpeed : Nat
  sloping : Bool
  jump : Int
  fallStart : Int
  flags : Nat
  deriving FromJson, BEq, Repr

structure Event where
  method : String
  fallThrough : Bool
  ignorePlats : Bool
  input : Array Nat
  after : Snapshot
  deriving FromJson

structure Trace where
  name : String
  cells : Array Cell
  gravityDirection : Int
  controlDown : Bool
  initial : Snapshot
  events : Array Event
  deriving FromJson

private def ofBits (n : Nat) : Float32 := Float32.ofBits n.toUInt32
private def vector (a : Array Nat) : Vector := ⟨ofBits a[0]!, ofBits a[1]!⟩
private def state (trace : Trace) : Body :=
  let s := trace.initial
  let has := fun n => s.flags &&& n != 0
  { position := vector s.position
    velocity := vector s.velocity
    gravityDirection := (Int32.ofInt trace.gravityDirection).toFloat32
    controlDown := trace.controlDown
    stairFall := s.stairFall
    gfxOffY := ofBits s.gfxOffY
    stepSpeed := ofBits s.stepSpeed
    sloping := s.sloping
    jump := s.jump
    fallStart := s.fallStart
    collision := { up := has 1, down := has 2, stair := has 4, stairFall := has 8, sloping := has 16 } }

private def bits (f : Float32) : Nat := f.toBits.toNat
private def snapshot (s : Body) : Snapshot :=
  { position := #[bits s.position.x, bits s.position.y]
    velocity := #[bits s.velocity.x, bits s.velocity.y]
    stairFall := s.stairFall
    gfxOffY := bits s.gfxOffY
    stepSpeed := bits s.stepSpeed
    sloping := s.sloping
    jump := s.jump
    fallStart := s.fallStart
    flags := s.collision.up.toNat + 2 * s.collision.down.toNat + 4 * s.collision.stair.toNat +
      8 * s.collision.stairFall.toNat + 16 * s.collision.sloping.toNat }

private def grid (trace : Trace) : Grid := {
  width := 8401, height := 2401
  tileAt := fun x y => match trace.cells.find? (fun c => c.x == x && c.y == y) with
    | none => default
    | some c => { id := some c.id.toUInt16, shape := if c.half then .halfBlock else
        if c.slope == 0 then .full else .slope c.slope.toUInt8, actuated := c.actuated, frame := some (0, c.frameY) }
  rules := fun id => { solid := true, solidTop := id == 19, platform := id == 19 } }

private def advance (body : Body) (world : Grid) (event : Event) : Body :=
  match event.method with
  | "DryCollision" => body.dryCollision world event.fallThrough event.ignorePlats
  | "SlopingCollision" => (body.slopingCollision world event.fallThrough event.ignorePlats).1
  | "SlopeDownMovement" => body.slopeDownMovement world
  | "tick_velocity" => { body with velocity := ⟨ofBits event.input[0]!,
        min (body.velocity.y + ofBits event.input[1]!) (ofBits event.input[2]!)⟩ }
  | _ => body

def main (args : List String) : IO Unit := do
  let [filename] := args | throw (IO.userError "Usage: compare INPUT.json")
  let raw ← IO.FS.readFile filename
  let traces : Array Trace ← IO.ofExcept ((Json.parse raw >>= fromJson?) |>.mapError IO.userError)
  let mut failed : Nat := 0
  let mut events : Nat := 0
  for trace in traces do
    let mut body := state trace
    let world := grid trace
    for e in trace.events do
      body := advance body world e
      events := events + 1
      let actual := snapshot body
      if actual != e.after then
        failed := failed + 1
        if failed ≤ 15 then IO.eprintln s!"{trace.name}/{e.method}\nexpected: {repr e.after}\nactual: {repr actual}"
  IO.println s!"{events-failed}/{events} player trace states match native Float32 bits and flags across {traces.size} runs"
  unless failed == 0 do throw (IO.userError s!"{failed} player state mismatches")
