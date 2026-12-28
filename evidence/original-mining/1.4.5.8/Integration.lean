import Lean
import Lean4Terria.OriginalSession

open Lean Lean4Terria.OriginalMining
open Lean4Terria.OriginalCollision (Grid Vector)
open Lean4Terria.OriginalPlayerCollision (Body)
open Lean4Terria.OriginalWorld (Tile Terrain decode)

structure Snapshot where
  position : Array Nat
  velocity : Array Nat
  itemTime : Nat
  itemAnimation : Nat
  toolTime : Nat
  deriving FromJson, Repr

structure SimpleItemFrame extends Snapshot where
  damage : Nat
  deriving FromJson, Inhabited

structure Reach where
  position : Array Nat
  x : Nat
  y : Nat
  reachable : Bool
  deriving FromJson

structure TileSample where
  tile : Option Nat
  liquid : Nat
  kind : Nat
  deriving FromJson, Inhabited, BEq, Repr

structure Frame where
  method : String
  after : Snapshot
  target : Option (Array Nat)
  held : Bool
  cell : Option TileSample
  damage : Nat
  drops : Array (Array Nat)
  deriving FromJson

structure Corpus where
  start : Snapshot
  reach : Array Reach
  itemFrames : Array SimpleItemFrame
  frames : Array Frame
  deriving FromJson

private def bits (a : Array Nat) : Vector :=
  ⟨Float32.ofBits a[0]!.toUInt32, Float32.ofBits a[1]!.toUInt32⟩

private def vecBits (v : Vector) : Array Nat := #[v.x.toBits.toNat, v.y.toBits.toNat]

private def fail (text : String) : IO α := throw (IO.userError text)

private def bodyAt (pos : Array Nat) : Body :=
  { position := bits pos, velocity := ⟨0, 0⟩ }

private def gridFor (target : Cell) (tile : Tile) : Grid :=
  { width := 4200, height := 1200, rules := Lean4Terria.OriginalTileRules.collision
    tileAt := fun x y => if target.x == x && target.y == y then tile else default }

private def compareIsolated (corpus : Corpus) : IO Unit := do
  for check in corpus.reach do
    let body := bodyAt check.position
    let cell : Cell := ⟨check.x, check.y⟩
    let result := inToolRange body cell 5 3 (-1)
    unless result == check.reachable do
      fail s!"Reach {repr body.position} {repr cell}: native {check.reachable}, Lean {result}"
  let target : Cell := ⟨1002, 282⟩
  let mut pick : CopperPick := {}
  let mut tile : Tile := { id := some 1 }
  for h : i in [:corpus.itemFrames.size] do
    let expect := corpus.itemFrames[i]
    let body := bodyAt expect.position
    let remaining := pick.itemTime - 1
    let (next, hit) := pick.advance body (gridFor target tile) { surface := 323 } true (some target)
    tile := hit.changed.getD tile
    pick := next
    unless pick.itemAnimation == expect.itemAnimation && pick.itemTime == expect.itemTime &&
      remaining == expect.toolTime && pick.hits.damage target == expect.damage do
      fail s!"ItemCheck frame {i}: native {repr expect.toSnapshot}, Lean {repr pick}"
  IO.println s!"Copper Pickaxe reach: {corpus.reach.size}/{corpus.reach.size}"
  IO.println s!"Native ItemCheck timers and cache: {corpus.itemFrames.size}/{corpus.itemFrames.size}"

private def tileSnapshot (tile : Tile) : TileSample :=
  let kind := fun
    | Lean4Terria.OriginalWorld.LiquidKind.water => 0
    | .lava => 1
    | .honey => 2
    | .shimmer => 3
  { tile := tile.id.map (·.toNat)
    liquid := (tile.liquid.map (·.amount.toNat)).getD 0
    kind := (tile.liquid.map fun l => kind l.kind).getD 0 }

private def compareWorld (corpus : Corpus) (terrain : Terrain) : IO Unit := do
  let mut state ← IO.ofExcept ((Lean4Terria.OriginalSession.start terrain).mapError IO.userError)
  unless vecBits state.player.body.position == corpus.start.position do fail "Spawn mismatch"
  let mut moveCount := 0
  let mut mineCount := 0
  for h : i in [:corpus.frames.size] do
    let frame := corpus.frames[i]
    if frame.method == "walk" then
      state := state.move { right := true }
      moveCount := moveCount + 1
      unless vecBits state.player.body.position == frame.after.position &&
        vecBits state.player.body.velocity == frame.after.velocity do
        fail s!"World walk {i}: native {repr frame.after}, Lean {repr state.player.body}"
    else if frame.method == "mine" then
      let some target := frame.target.map (fun a => (⟨a[0]!, a[1]!⟩ : Cell))
        | fail s!"No target in world mining frame {i}"
      let remaining := state.copperPick.itemTime - 1
      let (next, drop) := state.useCopperPick frame.held (some target)
      state := next
      let tile := (state.terrain.tile? target.x target.y).getD default
      let drops := (drop.map (fun id => #[#[id.toNat, 1]])).getD #[]
      mineCount := mineCount + 1
      unless some (tileSnapshot tile) == frame.cell && state.copperPick.hits.damage target == frame.damage &&
        state.copperPick.itemTime == frame.after.itemTime && state.copperPick.itemAnimation == frame.after.itemAnimation &&
        remaining == frame.after.toolTime && drops == frame.drops do
        fail s!"World mine {i}: native tile {repr frame.cell}, actual tile {repr (tileSnapshot tile)}; native timers {repr frame.after}, Lean {repr state.copperPick}; native drops {frame.drops}, actual {drops}"
    else fail s!"Unexpected phase {frame.method}"
  IO.println s!"Seed 42 spawn, {moveCount} dry movement frames, {mineCount} local ItemCheck frames, one world state"
  IO.println s!"End position: {repr state.player.body.position}"

def main (args : List String) : IO Unit := do
  let [suitePath, worldPath] := args | fail "Usage: Integration.lean SUITE.json WORLD.wld"
  let suite ← IO.FS.readFile suitePath
  let corpus : Corpus ← IO.ofExcept ((Json.parse suite >>= fromJson?) |>.mapError IO.userError)
  let worldBytes ← IO.FS.readBinFile worldPath
  let world ← IO.ofExcept ((decode worldBytes).mapError IO.userError)
  compareIsolated corpus
  compareWorld corpus world
