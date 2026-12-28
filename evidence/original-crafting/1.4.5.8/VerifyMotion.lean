import Lean
import Lean4Terria.OriginalCrafting
import Lean4Terria.OriginalSession

open Lean Lean4Terria
open OriginalCollision (Vector)
open OriginalWorld (Terrain)

structure Tick where
  jump : Bool
  down : Bool
  pos : Array Nat
  vel : Array Nat
  deriving FromJson

structure Station where
  pos : Array Nat
  found : Bool
  deriving FromJson

structure Fixture where
  frames : Array Tick
  station : Array Station
  deriving FromJson

def exact (p : Vector) (bits : Array Nat) : Bool :=
  p.x.toBits.toNat == bits[0]! && p.y.toBits.toNat == bits[1]!

def vec (bits : Array Nat) : Vector :=
  ⟨Float32.ofBits bits[0]!.toUInt32, Float32.ofBits bits[1]!.toUInt32⟩

def put (terrain : Terrain) (x y : Nat) (tile : UInt16) (fx : Int) : Terrain :=
  (terrain.replaceTile x y { id := some tile, frame := some (fx,0) }).getD terrain

def main (args : List String) : IO UInt32 := do
  let [world, fixture] := args | throw (IO.userError "VerifyMotion WORLD FIXTURE")
  let d ← IO.ofExcept ((Json.parse (← IO.FS.readFile fixture) >>= fromJson? (α := Fixture)).mapError IO.userError)
  let terrain ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile world)).map (·.terrain) |>.mapError IO.userError)
  let initial := (List.range 6).foldl (fun ground i =>
    put ground (2053+i) 291 19 (if i == 0 then 36 else if i == 5 then 18 else 0)) terrain
  let body : OriginalPlayerCollision.Body := { position := ⟨32880,4694⟩, velocity := ⟨0,0⟩, fallStart := 293 }
  let mut state : OriginalSession.State := { terrain := initial, player := { body, releaseJump := true } }
  let mut firstMismatch : Option Nat := none
  let mut matched := 0
  for i in [:d.frames.size] do
    let some sample := d.frames[i]? | continue
    state := state.move { jump := sample.jump, down := sample.down }
    if exact state.player.body.position sample.pos && exact state.player.body.velocity sample.vel then
      matched := matched + 1
    else if firstMismatch.isNone then
      firstMismatch := some (i+103)
      IO.println s!"Platform motion first differs at frame {i+103}. Actual y {state.player.body.position.y}, expected {(vec sample.pos).y}"
  IO.println s!"Platform jumping and pressing down: {matched}/{d.frames.size} native movement frames"
  let ground := put (put terrain 2060 295 18 0) 2061 295 18 18
  let mut count := 0
  let inventory := (Array.replicate 50 none).set! 0 (some (OriginalItems.Stack.ofItem 9))
  for s in d.station do
    let body := { body with position := vec s.pos }
    let seen := (OriginalCrafting.available ground body inventory).any (·.index == 973)
    if seen == s.found then count := count + 1
  IO.println s!"Workbench adjacency: {count}/{d.station.size} native player positions"
  return if matched == d.frames.size && count == d.station.size then 0 else 1
