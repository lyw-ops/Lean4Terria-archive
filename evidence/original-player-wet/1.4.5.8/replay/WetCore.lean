import Lean4Terria.OriginalSession
import Lean4Terria.OriginalTileRules

/-! Differential replay of player movement inside `Lean4Terria.OriginalSession.State.step` against vanilla 1.4.5.8 traces (../traces).
Inputs: the starting position and the held keys. The fixture tiles and liquids are applied to the seed42 terrain. -/

open Lean4Terria Lean4Terria.OriginalPlayerWet OriginalCollision

structure Exp where
  px : UInt32
  py : UInt32
  vx : UInt32
  vy : UInt32
  wet : Bool
  wetCount : Nat
  jump : Int
  gravity : UInt32
  maxFall : UInt32
  jumpHeight : Int
  jumpSpeed : UInt32
  direction : Int
  releaseJump : Bool
  gfxOffY : UInt32
  deriving Inhabited, BEq, Repr

structure Frame where
  left : Bool
  right : Bool
  jump : Bool
  down : Bool := false
  exp : Exp
  deriving Inhabited

structure Scenario where
  name : String
  x : Float32
  y : Float32
  tiles : Array (Nat × Nat × Nat × Bool)        -- x, y, type, active
  liquids : Array (Nat × Nat × Nat × Nat)       -- x, y, amount, kind (0 water, 1 lava, 2 honey, 3 shimmer)
  frames : Array Frame

def observe (p : Player) : Exp :=
  let s := p.move; let b := s.body
  { px := b.position.x.toBits, py := b.position.y.toBits, vx := b.velocity.x.toBits, vy := b.velocity.y.toBits,
    wet := p.liquid.wet, wetCount := p.liquid.wetCount, jump := b.jump, gravity := b.gravity.toBits,
    maxFall := s.maxFallSpeed.toBits, jumpHeight := s.jumpHeight, jumpSpeed := s.jumpSpeed.toBits,
    direction := s.direction, releaseJump := s.releaseJump, gfxOffY := b.gfxOffY.toBits }

def kindOf : Nat → OriginalWorld.LiquidKind
  | 1 => .lava | 2 => .honey | 3 => .shimmer | _ => .water

def runScenario (terrain : OriginalWorld.Terrain) (sc : Scenario) : IO (Nat × Nat) := do
  let mut t := terrain
  for (x, y, id, active) in sc.tiles do
    let tile : OriginalWorld.Tile := if active then { id := some id.toUInt16, frame := some (0, 0) } else {}
    t := (t.replaceTile x y tile).getD t
  for (x, y, amount, kind) in sc.liquids do
    let old := (t.tile? x y).getD default
    t := (t.replaceTile x y { old with liquid := some { kind := kindOf kind, amount := amount.toUInt8 } }).getD t
  let mut state : OriginalSession.State := {
    terrain := t
    inventory := Array.replicate 50 none
    player := { body := { position := ⟨sc.x, sc.y⟩, velocity := ⟨0, 0⟩, fallStart := tileIndex sc.y } } }
  let mut bad := 0
  for k in [0:sc.frames.size] do
    let f := sc.frames[k]!
    state := state.step { left := f.left, right := f.right, jump := f.jump, down := f.down }
      0 false none
    let got := observe ⟨state.player, state.playerLiquid⟩
    if got != f.exp then
      bad := bad + 1
      if bad ≤ 3 then
        IO.println s!"  {sc.name} t{k+1}:\n    lean    {repr got}\n    vanilla {repr f.exp}"
  return (sc.frames.size, bad)

/-SCENARIOS-/

#eval show IO Unit from do
  let bytes ← IO.FS.readBinFile ".lake/original-player-wet/1.4.5.8/probe/source/seed42_small.wld"
  let terrain ← IO.ofExcept ((OriginalWorld.decode bytes).mapError IO.userError)
  let mut total := 0
  let mut failed := 0
  for sc in scenarios do
    let (n, bad) ← runScenario terrain sc
    IO.println s!"{sc.name}: {n - bad}/{n} frames match"
    total := total + n
    failed := failed + bad
  IO.println s!"TOTAL {total - failed}/{total} frames"
  if failed != 0 then throw (IO.userError "Player movement diverged")
