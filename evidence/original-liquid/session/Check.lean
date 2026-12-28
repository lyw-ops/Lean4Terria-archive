import Lean.Data.Json
import Lean4Terria.OriginalSession

open Lean Lean4Terria

structure Snapshot where
  tag : String
  cells : Array (Array Int)
  queue : Array (Array Int)
  buffer : Array (Array Int)
  statics : Array Int
  draws : Int
  deriving FromJson, Inhabited

structure Fixture where
  digs : Array (Array Nat)
  frames : Array Snapshot
  deriving FromJson

private def fail (message : String) : IO α := throw (IO.userError message)

private def pack (c : OriginalLiquid.Cell) : Int :=
  c.liquid + c.kind * 256 + (if c.skip then 1024 else 0) + (if c.checking then 2048 else 0) +
    (if c.active then 4096 else 0) + (if c.halfBrick then 8192 else 0) +
    (if c.actuated then 16384 else 0) + c.slope * 32768 + c.type * 262144

private def compare (game : OriginalSession.State) (expected : Snapshot) : IO Unit := do
  let some runtime := game.liquids | fail "The normal world session did not enable liquids"
  let s := runtime.liquid
  for row in expected.cells do
    let #[x,y,v] := row | fail "Malformed expected cell"
    let actual := pack (s.cell x y)
    unless actual == v do
      fail s!"{expected.tag}, ({x}, {y}): Lean {actual}, native {v}"
    let tile := (game.terrain.tile? x.toNat y.toNat).getD default
    let original := OriginalLiquid.Cell.ofTile tile
    let current := s.cell x y
    unless original.id == current.id && original.actuated == current.actuated &&
        original.shape == current.shape && original.liquid == current.liquid &&
        (current.liquid == 0 || original.kind == current.kind) do
      fail s!"{expected.tag}, ({x}, {y}): committed terrain differs from the runtime"
  let queue := (s.liquid.extract 0 s.numLiquid).map fun e => #[e.x,e.y,e.kill,e.delay]
  unless queue == expected.queue do
    fail s!"{expected.tag}: queue differs, Lean {queue.size}, native {expected.queue.size}"
  let buffer := (s.buffer.extract 0 s.numBuffer).map fun (x,y) => #[x,y]
  unless buffer == expected.buffer do fail s!"{expected.tag}: buffer differs"
  let statics := #[Int.ofNat s.numLiquid, s.wetCounter, s.stuckCount, s.stuckAmount,
    s.panicCounter, Int.ofNat s.numBuffer, if s.quickFall then 1 else 0]
  unless statics == expected.statics do fail s!"{expected.tag}: statics differ"
  unless s.draws == expected.draws do
    fail s!"{expected.tag}: {s.draws} liquid draws, native {expected.draws}"

private def dig (game : OriginalSession.State) (coords : Array Nat) : IO OriginalSession.State := do
  let #[x,y] := coords | fail "Malformed dig coordinate"
  let target : OriginalMining.Cell := ⟨x,y⟩
  let position := ⟨OriginalCollision.single (x * 16 - 32), OriginalCollision.single (y * 16 - 24)⟩
  let mut game := { game with player.body.position := position }
  for _ in [:90] do
    game := (game.useCopperPick true (some target)).1
    if (game.terrain.tile? x y).all (·.id.isNone) then return game
  fail s!"Copper Pickaxe could not clear ({x}, {y})"

def main (args : List String) : IO Unit := do
  let world :: fixtures := args | fail "Expected a world followed by fixture files"
  let terrain ← IO.ofExcept ((OriginalWorld.decode (← IO.FS.readBinFile ⟨world⟩)).mapError IO.userError)
  for fixture in fixtures do
    let expected : Fixture ← IO.ofExcept (Json.parse (← IO.FS.readFile ⟨fixture⟩) >>= fromJson?)
    let mut state ← IO.ofExcept ((OriginalSession.startWithLiquids terrain
      (UnifiedRandom.seed 20261117)).mapError IO.userError)
    compare state expected.frames[0]!
    for cell in expected.digs do state ← dig state cell
    compare state expected.frames[1]!
    for frame in expected.frames.extract 2 expected.frames.size do
      state := state.step {} 1 false none
      let some runtime := state.liquids | fail "Lost liquid runtime"
      unless runtime.skipCount == 1 do fail "Liquid update did not wait one game frame"
      state := state.step {} 1 false none
      compare state frame
    IO.println s!"{fixture}: verified load, {expected.digs.size} player-phase edits and {expected.frames.size - 2} native liquid updates."
