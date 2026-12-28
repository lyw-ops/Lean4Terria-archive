import Lean4Terria.OriginalCollision
import Lean4Terria.UnifiedRandom

namespace Lean4Terria.GroundDustLifecycleReference

open OriginalCollision (Vector single)

private def truncF32 (x : Float32) : Int := x.toInt64.toInt

structure Viewport where
  position : Vector
  width : Nat
  height : Nat

structure DustPool where
  viewport : Option Viewport := none
  capacity : Nat := 6000
  drawBudget : Nat := 6000
  occupied : Array Bool := #[]
  density : Float32 := 0
  enabled : Bool := true

structure DustRequest where
  position : Vector
  width : Nat
  height : Nat
  typeId : Nat
  speed : Vector := ⟨0, 0⟩
  alpha : Int := 0
  color : UInt32 := 0
  scale : Float32 := 1
  deriving Repr

structure DustFrame where
  x : Int
  y : Int
  w : Int
  h : Int
  deriving Repr

structure DustParticle where
  slot : Nat
  request : DustRequest
  position : Vector
  velocity : Vector
  frame : DustFrame
  scale : Float32
  rotation : Float32 := 0
  noGravity : Bool := false
  deriving Repr

def DustPool.occupy (pool : DustPool) (dust : Array DustParticle) : DustPool :=
  let occupied := dust.foldl (init := pool.occupied) fun slots particle =>
    let slots := slots ++ Array.replicate (particle.slot + 1 - slots.size) false
    slots.set! particle.slot true
  { pool with occupied }

/-- Ordinary type 4, 5, 7 and 26 dust in `UpdateDust`, after its creation phase.
These particles advance freely through the dry tiles without drawing RNG. -/
def DustParticle.advance (dust : DustParticle) (view : Viewport) : Option DustParticle := do
  let position := dust.position + dust.velocity
  let velocity : Vector :=
    ⟨dust.velocity.x * 0.99, dust.velocity.y + if dust.noGravity then 0 else 0.1⟩
  let rotation := dust.rotation + velocity.x * 0.5
  let scale := dust.scale - 0.01
  let velocity := if dust.noGravity then ⟨velocity.x * 0.92, velocity.y * 0.92⟩ else velocity
  let scale := if dust.noGravity then scale - 0.04 else scale
  guard (scale ≥ 0.1 && position.y ≤ view.position.y + single view.height)
  return { dust with position, velocity, rotation, scale }

/-- Terraria draws the lit particle, then overlays the dust's own color if set. -/
def DustParticle.drawColors (dust : DustParticle) (light : UInt32) : UInt32 × UInt32 :=
  let channel := fun (color shift : UInt32) => (color >>> shift) &&& 255
  let opacity := single (255 - dust.request.alpha) / 255
  let rgb := fun shift => ((channel light shift).toFloat32 * opacity).toUInt32 <<< shift
  let alpha := ((channel light 0).toNat - dust.request.alpha.toNat).toUInt32
  let base := rgb 24 ||| rgb 16 ||| rgb 8 ||| alpha
  let overlay := fun shift =>
    ((channel dust.request.color shift).toNat + (channel base shift).toNat - 255).toUInt32 <<< shift
  (base, overlay 24 ||| overlay 16 ||| overlay 8 ||| overlay 0)

private def DustPool.visible (pool : DustPool) (position : Vector) : Bool :=
  match pool.viewport with
  | none => true
  | some view =>
    let margin := truncF32 (400 * (1 - pool.density))
    let screen : DustFrame := ⟨truncF32 (view.position.x - single margin),
      truncF32 (view.position.y - single margin), (view.width : Int) + 2 * margin,
      (view.height : Int) + 2 * margin⟩
    let x := truncF32 position.x
    let y := truncF32 position.y
    x < screen.x + screen.w && screen.x < x + 10 &&
      y < screen.y + screen.h && screen.y < y + 10

/-- Ordinary dust creation, including viewport and
dust-pool pressure before drawing positions, velocity, frame and scale. -/
def DustPool.create (pool : DustPool) (request : DustRequest) (random : UnifiedRandom) :
    DustPool × Option DustParticle × UnifiedRandom := Id.run do
  if !pool.enabled || !pool.visible request.position then return (pool, none, random)
  let slot := (pool.occupied.findIdx? (!·)).getD pool.occupied.size
  if slot ≥ pool.capacity then return (pool, none, random)
  let (bound, keepZero) :=
    if slot.toFloat > pool.drawBudget.toFloat * 0.9 then (4, true)
    else if slot.toFloat > pool.drawBudget.toFloat * 0.8 then (3, true)
    else if slot.toFloat > pool.drawBudget.toFloat * 0.7 then (2, false)
    else if slot.toFloat > pool.drawBudget.toFloat * 0.6 then (4, false)
    else if slot.toFloat > pool.drawBudget.toFloat * 0.5 then (5, false)
    else (0, false)
  let mut stream := random
  if bound != 0 then
    let (roll, next) := stream.next 0 bound
    stream := next
    if (roll == 0) != keepZero then return (pool, none, stream)
  let (x, random) := stream.next 0 (max 5 request.width - 4 : Nat)
  let (y, random) := random.next 0 (max 5 request.height - 4 : Nat)
  let (vx, random) := random.next (-20) 21
  let (vy, random) := random.next (-20) 21
  let (row, random) := random.next 0 3
  let (scaleRoll, random) := random.next (-20) 21
  let particle : DustParticle := {
    slot, request
    position := ⟨request.position.x + single x + 4, request.position.y + single y + 4⟩
    velocity := ⟨single vx * 0.1 + request.speed.x, single vy * 0.1 + request.speed.y⟩
    frame := ⟨10 * request.typeId, 10 * row, 8, 8⟩
    scale := (1 + single scaleRoll * 0.01) * request.scale
  }
  let occupied :=
    if slot < pool.occupied.size then pool.occupied.set! slot true else pool.occupied.push true
  let density := if bound == 0 then 0 else pool.density
  return ({ pool with occupied, density }, some particle, random)

end Lean4Terria.GroundDustLifecycleReference
