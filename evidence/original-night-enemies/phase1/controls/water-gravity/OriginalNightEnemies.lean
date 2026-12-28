import Lean4Terria.OriginalGreenSlime
import Lean4Terria.OriginalPlayerLiquidHealth
import Lean4Terria.OriginalCombat.Dust
import Lean4Terria.OriginalAngryBones

namespace Lean4Terria.OriginalNightEnemies

open OriginalCollision (Grid Vector single tileIndex)
open OriginalGreenSlime (Rng Slime)

open OriginalForestGuideArrow (DustPool DustParticle)

inductive Family where
  | zombie | demonEye
  deriving BEq, Repr

/-- The NPC types with continuous dry Classic samples. A negative net ID keeps its
loaded hitbox and scale while sharing the AI of its underlying type. -/
def family? (npcType : Int) : Option Family :=
  if npcType == 3 then some .zombie
  else if npcType == 2 then some .demonEye
  else none

/-- The common NPC fields use the same representation as the dry Green Slime model.
Spawner defaults must be installed for the actual net ID before the first update. -/
structure Enemy where
  npcType : Int
  netId : Int
  body : Slime
  noGravity : Bool := false
  noTileCollide : Bool := false
  lastInteraction : Int := 255
  wetCount : Nat := 0
  lavaWet : Bool := false
  honeyWet : Bool := false
  shimmerWet : Bool := false
  deriving Repr

private structure BirthDefaults where
  npcType : Int
  width : Nat
  height : Nat
  life : Int
  damage : Int
  defense : Int
  knockBackResist : Float32
  value : Float32
  scale : Float32 := 1

/-- The five replayed Classic net IDs, positioned from the pixel anchor
passed to `NPC.NewNPC`. The caller allocates the slot. -/
def spawn (grid : Grid) (netId x y : Int) : Option Enemy := do
  let d ← (match netId with
    | 3 => some ⟨3, 18, 40, 45, 14, 6, 0.5, 60, 1⟩
    | 2 => some ⟨2, 30, 32, 60, 18, 2, 0.8, 75, 1⟩
    | _ => none : Option BirthDefaults)
  let position : Vector := ⟨single x - single d.width / 2, single (y - d.height)⟩
  let wet := OriginalPlayerWet.wetCollision grid position d.width d.height
  return {
    npcType := d.npcType, netId, honeyWet := wet.honey, shimmerWet := wet.shimmer
    body :=
    { position := ⟨single x - single d.width / 2, single (y - d.height)⟩
      wet := wet.wet
      width := d.width, height := d.height, scale := d.scale, npcSlots := d.scale
      life := d.life, lifeMax := d.life, damage := d.damage, defDamage := d.damage
      defense := d.defense, defDefense := d.defense, knockBackResist := d.knockBackResist
      value := d.value, alpha := 0, timeLeft := 937, color := ⟨0, 0, 0, 0⟩ } }

inductive Effect where
  | zombieGroan | eyeBlood
  deriving BEq, Repr

structure Sound where
  typeId : Int
  style : Int
  position : Vector
  deriving Repr

structure Step where
  enemy : Enemy
  rng : Rng
  nearby : Array (Nat × Float32) := #[]
  effect : Option Effect := none
  dustPool : DustPool := {}
  dust : Array DustParticle := #[]
  sounds : Array Sound := #[]

private def toward (v limit acceleration extra damping : Float32) (direction : Int) : Float32 :=
  if direction == 1 && v < limit then
    let next := v + acceleration
    min limit <| if next < -limit then next + extra else if next < 0 then next - damping else next
  else if direction == -1 && v > -limit then
    let next := v - acceleration
    max (-limit) <| if next > limit then next - extra else if next > 0 then next + damping else next
  else v

/-- Ordinary `AI_002_FloatingEye` during the night. Rebound uses the aim and the
unclipped velocity from the previous update. The target is refreshed afterwards. -/
private def steerEye (world : OriginalGreenSlime.World) (players : Array OriginalGreenSlime.Player) (graveyard : Bool)
    (n : Slime) : Slime := Id.run do
  let mut n := n
  if n.collideX then
    let rebound := n.oldVelocity.x * -0.5
    n := { n with velocity.x :=
      if n.direction == -1 && 0 < rebound && rebound < 2 then 2
      else if n.direction == 1 && -2 < rebound && rebound < 0 then -2 else rebound }
  if n.collideY then
    let rebound := n.oldVelocity.y * -0.5
    n := { n with velocity.y :=
      if 0 < rebound && rebound < 1 then 1
      else if -1 < rebound && rebound < 0 then -1 else rebound }
  n := if world.dayTime && !graveyard && n.position.y.toFloat ≤ world.worldSurface * 16 then
    { n with
      timeLeft := min n.timeLeft 10
      despawnEncouraged := true
      directionY := -1
      direction := if n.velocity.x > 0 then 1 else -1 }
    else OriginalGreenSlime.targetClosest players n
  let scaleAdjustment := 1 + (1 - n.scale)
  n := { n with velocity :=
    ⟨toward n.velocity.x (4 * scaleAdjustment) 0.1 0.1 0.05 n.direction,
     toward n.velocity.y (1.5 * scaleAdjustment) 0.04 0.05 0.03 n.directionY⟩ }
  if !n.wet then return n
  let vy := if n.velocity.y > 0 then n.velocity.y * 0.95 else n.velocity.y
  return OriginalGreenSlime.targetClosest players { n with velocity.y := max (-4) (vy - 0.5) }

private def tileAt (grid : Grid) (x y : Int) : OriginalWorld.Tile :=
  if x < 0 || y < 0 || x ≥ (grid.width : Int) || y ≥ (grid.height : Int) then {}
  else grid.tileAt x.toNat y.toNat

private def solidTile (grid : Grid) (t : OriginalWorld.Tile) (allowSolidTop : Bool := false) : Bool :=
  !t.actuated && (t.id.any fun id =>
    let rule := grid.rules id
    rule.solid && (allowSolidTop || !rule.solidTop))

private def topSlope (t : OriginalWorld.Tile) : Bool :=
  t.shape == .slope 1 || t.shape == .slope 2

private def solidNoPlatforms (grid : Grid) (x y : Int) : Bool :=
  let t := tileAt grid x y
  !t.actuated && (t.id.any fun id =>
    let rule := grid.rules id
    (rule.solid || rule.solidTop) && !rule.platform)

private def solidAllowBottomSlope (grid : Grid) (x y : Int) : Bool :=
  let t := tileAt grid x y
  !t.actuated && (t.id.any fun id =>
    let rule := grid.rules id
    let frame := ((t.frame.map Prod.fst).getD (-18)).tdiv 18
    let platformTop := rule.platform &&
      ((0 ≤ frame && frame ≤ 7) || (12 ≤ frame && frame ≤ 16) || (25 ≤ frame && frame ≤ 26))
    (rule.solid || rule.solidTop) && t.shape != .halfBlock && (!topSlope t || platformTop))

/-- The fighter tests the loaded tiles below its feet even when `collideY` is set.
A real solid tile at head height invalidates the grounded jump branch. -/
private def grounded (grid : Grid) (n : Slime) : Bool := Id.run do
  if n.velocity.y != 0 then return false
  let left := tileIndex n.position.x
  let right := tileIndex (n.position.x + single n.width)
  let first := tileIndex (n.position.x + 8)
  let last := tileIndex (n.position.x + single n.width - 8)
  let feet := tileIndex (n.position.y + single n.height + 7)
  let head := tileIndex (n.position.y - 9)
  let mut supported := false
  for x in [first.toNat:last.toNat + 1] do
    if solidNoPlatforms grid x head then return false
    if left ≤ (x : Int) && (x : Int) ≤ right then
      let tile := tileAt grid x feet
      if !tile.actuated && (tile.id.any fun id => (grid.rules id).solid) then supported := true
  return supported

private def trackZombie (players : Array OriginalGreenSlime.Player) (n : Slime) : Slime :=
  let n := OriginalGreenSlime.targetClosest players n
  let target := OriginalGreenSlime.playerAt players n.target
  if n.directionY > 0 && target.center.y ≤ n.position.y + single n.height then
    { n with directionY := -1 }
  else n

private def zombieStuck (players : Array OriginalGreenSlime.Player) (n : Slime) : Slime :=
  let vx := n.velocity.x
  let reversed := n.velocity.y == 0 &&
    ((vx > 0 && n.direction < 0) || (vx < 0 && n.direction > 0))
  let counter := if n.position.x == n.oldPosition.x || n.ai3 ≥ 60 || reversed then n.ai3 + 1
    else if vx.abs.toFloat > 0.9 && n.ai3 > 0 then n.ai3 - 1 else n.ai3
  let p := OriginalGreenSlime.playerAt players n.target
  let x := n.position.x.toInt32.toInt
  let y := n.position.y.toInt32.toInt
  let px := p.position.x.toInt32.toInt
  let py := p.position.y.toInt32.toInt
  let overlaps := x < px + p.width && px < x + n.width && y < py + p.height && py < y + n.height
  { n with ai3 := if counter > 600 || n.justHit || overlaps then 0 else counter }

private def seekZombie (world : OriginalGreenSlime.World) (players : Array OriginalGreenSlime.Player) (graveyard eclipse : Bool)
    (n : Slime) : Slime :=
  let target := OriginalGreenSlime.playerAt players n.target
  let n := if target.position.y + single target.height == n.position.y + single n.height then
    { n with directionY := -1 } else n
  if n.ai3 < 60 && (!world.dayTime || eclipse || graveyard ||
      n.position.y.toFloat > world.worldSurface * 16) then trackZombie players n
  else
    let n := if world.dayTime && (n.position.y / 16).toFloat < world.worldSurface then
      { n with timeLeft := min n.timeLeft 10, despawnEncouraged := true } else n
    let n := if n.velocity.x != 0 then { n with ai0 := 0 }
      else if n.velocity.y != 0 then n
      else if n.ai0 + 1 < 2 then { n with ai0 := n.ai0 + 1 }
      else { n with direction := -n.direction, spriteDirection := -n.direction, ai0 := 0 }
    if n.direction == 0 then { n with direction := 1 } else n

private def zombieAcceleration (npcType : Int) (n : Slime) : Slime :=
  let base : Float32 := if npcType == 189 then 0.8 else if npcType == 132 then 0.95 else 1
  let cap := base * (1 + (1 - n.scale))
  let vx := n.velocity.x
  if vx.abs > cap then
    if n.velocity.y == 0 then { n with velocity := ⟨vx * 0.8, n.velocity.y * 0.8⟩ } else n
  else if n.direction == 1 && vx < cap then { n with velocity.x := min cap (vx + 0.07) }
  else if n.direction == -1 && vx > -cap then { n with velocity.x := max (-cap) (vx - 0.07) }
  else n

/-- The inline fighter step in `AI_003` checks three rows even for a small
variant. The two leading tiles' upper slopes cannot serve as a ledge. -/
private def zombieStepUp (grid : Grid) (n : Slime) : Slime := Id.run do
  if n.velocity.y < 0 then return n
  let direction : Int := if n.velocity.x < 0 then -1 else if n.velocity.x > 0 then 1 else 0
  let nextX := n.position.x + n.velocity.x
  let half : Int := n.width / 2
  let x := tileIndex (nextX + single half + single ((half + 1) * direction))
  let bottom := n.position.y + single n.height
  let y := tileIndex (bottom - 1)
  if x < 4 || y < 4 || x ≥ (grid.width : Int) - 4 || y ≥ (grid.height : Int) - 4 then return n
  let left := single (x * 16)
  if left ≥ nextX + single n.width || left + 16 ≤ nextX then return n
  let atY := tileAt grid x
  let ahead := atY y
  let above := atY (y - 1)
  let upperHalf := above.id.isSome && !above.actuated && above.shape == .halfBlock
  let ledge := solidTile grid ahead && !topSlope ahead && !topSlope above
  if !ledge && !upperHalf then return n
  if solidTile grid above && (!upperHalf || solidTile grid (atY (y - 4))) then return n
  if solidTile grid (atY (y - 2)) || solidTile grid (atY (y - 3)) ||
      solidTile grid (tileAt grid (x - direction) (y - 3)) true then return n
  let surface : Float32 := single (y * 16) + (if ahead.shape == .halfBlock then 8 else 0) -
    (if above.shape == .halfBlock then 8 else 0)
  let rise := bottom - surface
  if rise ≤ 0 || rise > 16.1 then return n
  return { n with
    position.y := surface - single n.height
    gfxOffY := n.gfxOffY + rise
    stepSpeed := if rise < 9 then 1 else 2 }

private def zombieJump (grid : Grid) (n : Slime) : Except String Slime := do
  let x := tileIndex (n.position.x + single (n.width / 2) + single (15 * n.direction))
  let bottom := n.position.y + single n.height
  let y := tileIndex (bottom - 15)
  let ahead := tileAt grid x (y - 1)
  if !ahead.actuated && (ahead.id.any fun id => (grid.rules id).closedDoor || id == 388) then
    throw "fighter door interaction"
  unless (n.spriteDirection == -1 && n.velocity.x < 0) ||
      (n.spriteDirection == 1 && n.velocity.x > 0) do return n
  if n.height ≥ 32 && solidNoPlatforms grid x (y - 2) then
    return { n with velocity.y := if solidNoPlatforms grid x (y - 3) then -8 else -7, netUpdate := true }
  if solidNoPlatforms grid x (y - 1) then
    return { n with velocity.y := -6, netUpdate := true }
  if bottom - single (y * 16) > 20 && !topSlope (tileAt grid x y) && solidNoPlatforms grid x y then
    return { n with velocity.y := -5, netUpdate := true }
  if n.directionY < 0 && !solidAllowBottomSlope grid x (y + 1) &&
      !solidAllowBottomSlope grid (x + n.direction) (y + 1) then
    return { n with velocity := ⟨n.velocity.x * 1.5, -8⟩, netUpdate := true }
  return n

private def prepare (n : Slime) : Slime :=
  let step := (1 + n.velocity.x.abs / 3) * n.stepSpeed
  let gfx := if n.gfxOffY > 0 then max 0 (n.gfxOffY - step)
    else if n.gfxOffY < 0 then min 0 (n.gfxOffY + step) else n.gfxOffY
  { n with
    soundDelay := if n.soundDelay > 0 then n.soundDelay - 1 else n.soundDelay
    oldTarget := n.target, oldDirection := n.direction, oldDirectionY := n.directionY
    gfxOffY := max (-16) (min 16 gfx) }

private def move (grid : Grid) (kind : Family) (gravity : Float32) (n : Slime) : Slime :=
  let fallThrough := kind == .demonEye || n.directionY == 1
  let velocity := OriginalCollision.walkDownSlope grid n.position n.velocity n.width n.height gravity
  let hit := OriginalCollision.tileCollision grid n.position velocity n.width n.height
    { fallThrough, fall2 := fallThrough, hoik := true }
  let displacement := if hit.hitAbove then { hit.displacement with y := 0.01 } else hit.displacement
  let physical : Vector := if n.wet then
    ⟨if displacement.x != velocity.x then displacement.x else displacement.x * 0.5,
     if displacement.y != velocity.y then displacement.y else displacement.y * 0.5⟩ else displacement
  let position := n.position + physical
  let slope := OriginalCollision.slopeCollision grid position displacement n.width n.height
    (fallThrough || n.stairFall)
  let dy := slope.position.y - position.y
  let step := slope.stair && dy.abs > 8
  { n with
    position := slope.position + ⟨0, 0⟩, velocity := slope.velocity
    oldPosition := n.position, oldVelocity := velocity, oldDirection := n.direction
    collideX := velocity.x != displacement.x, collideY := velocity.y != displacement.y
    stairFall := fallThrough || slope.stairFall
    gfxOffY := if step then n.gfxOffY - dy else n.gfxOffY
    stepSpeed := if step then 2 else n.stepSpeed }

/-- Ordinary water transitions in Collision_WaterCollision. Honey/shimmer/lava
are explicit boundaries until their buffs, strike and specialized particles are owned. -/
private def waterContact (grid : Grid) (enemy : Enemy) (pool : DustPool) (rng : Rng)
    (playSound : Sound → Rng → Rng) : Except String (Enemy × DustPool × Rng × Array DustParticle × Array Sound) := do
  let n := enemy.body
  let hit := OriginalPlayerWet.wetCollision grid n.position n.width n.height
  if hit.honey || hit.shimmer || enemy.honeyWet || enemy.shimmerWet || enemy.lavaWet ||
      OriginalPlayerLiquidHealth.lavaCollision grid n.position n.width n.height then
    throw "NPC honey/shimmer/lava collision"
  let changed := hit.wet != n.wet
  let splash := changed && enemy.wetCount == 0
  let leaving := n.wet && !hit.wet
  let n := { n with wet := hit.wet, velocity.x := if leaving then n.velocity.x * 0.5 else n.velocity.x }
  let mut pool := pool
  let mut random : UnifiedRandom := ⟨rng.table, rng.inext⟩
  let mut particles := #[]
  if splash then
    for _ in [:30] do
      let request : OriginalForestGuideArrow.DustRequest := {
        position := ⟨n.position.x - 6, n.position.y + single (n.height / 2) - 8⟩
        width := n.width + 12, height := 24, typeId := 33 }
      let (nextPool, particle, nextRandom) := pool.create request random
      pool := nextPool
      random := nextRandom
      if let some p := particle then
        particles := particles.push { p with
          velocity := ⟨(p.velocity.x * 0.5) * 2.5, (p.velocity.y * 0.5 + 1) - 4⟩
          request := { p.request with alpha := 100 }, scale := p.scale * 0.8, noGravity := true }
  let (table, inext) := random.state
  let rng : Rng := { table, inext }
  let sounds : Array Sound := if splash && !enemy.noGravity then
    #[{ typeId := 19, style := if leaving then 1 else 0, position := n.position }] else #[]
  let rng := sounds.foldl (fun r s => playSound s r) rng
  return ({ enemy with body := n, wetCount := if splash then 9 else enemy.wetCount - 1 }, pool, rng, particles, sounds)

private def animation (kind : Family) (n : Slime) : Slime :=
  match kind with
  | .zombie =>
    let vx := n.velocity.x
    let sprite := if n.velocity.y == 0 && (n.direction == 1 || n.direction == -1)
      then n.direction else n.spriteDirection
    if n.velocity.y != 0 || (n.direction == 1 && vx < 0) || (n.direction == -1 && vx > 0) then
      { n with spriteDirection := sprite, frameY := 96, frameCounter := 0 }
    else if vx == 0 then
      { n with spriteDirection := sprite, frameY := 0, frameCounter := 0 }
    else
      let counter := n.frameCounter + vx.abs.toFloat
      if counter ≥ 32 then { n with spriteDirection := sprite, frameCounter := 0 }
      else
        let row := if counter < 8 then 0 else if counter < 16 then 1 else if counter < 24 then 2 else 1
        { n with spriteDirection := sprite, frameY := row * 48, frameCounter := counter }
  | .demonEye =>
    let vx := n.velocity.x
    let vy := n.velocity.y
    let sprite := if vx > 0 then 1 else if vx < 0 then -1 else n.spriteDirection
    let angle := if vx == 0 then n.rotation
      else
        let angle := (Float.atan2 vy.toFloat vx.toFloat).toFloat32
        if vx < 0 then angle + 3.14 else angle
    let counter := n.frameCounter + 1
    if counter ≥ 8 then
      { n with spriteDirection := sprite, rotation := angle, frameY := (n.frameY + 24) % 48, frameCounter := 0 }
    else
      { n with spriteDirection := sprite, rotation := angle, frameCounter := counter }

/-- A complete NPC update in the declared ordinary Classic environment. Sound
callbacks execute at their original AI site, before the next slot; an identity
callback means the audio device is disabled. Dust allocation carries the shared
pool and the same random stream. Frame Y is stored in pixels. -/
def update (world : OriginalGreenSlime.World) (players : Array OriginalGreenSlime.Player) (rng : Rng) (enemy : Enemy)
    (pool : DustPool := {}) (playSound : Sound → Rng → Rng := fun _ r => r)
    (graveyard : Bool := false) (eclipse : Bool := false) : Except String Step := do
  if !enemy.body.active then return { enemy, rng, dustPool := pool }
  let some kind := family? enemy.npcType | throw s!"unsupported night enemy type {enemy.npcType}"
  if enemy.noTileCollide || (kind == .zombie && enemy.noGravity) then
    throw "unsupported NPC collision flags"
  if enemy.body.life ≤ 0 then
    return { enemy := { enemy with body := { enemy.body with active := false, netUpdate := false, justHit := false } }, rng, dustPool := pool }
  if enemy.body.ai1 != 0 || enemy.body.ai2 != 0 then throw "unsupported fighter door/action state"
  let (gravity, maxFall) := if enemy.body.wet then (0.21, 7) else OriginalGreenSlime.gravityFor world enemy.body
  let n := prepare enemy.body
  let (n, effect, rng, pool, dust) ← match kind with
    | .demonEye => do
      let n := steerEye world players graveyard n
      let (roll, rng) := rng.next 40
      let effect := if roll == 0 then some .eyeBlood else none
      let stream : UnifiedRandom := ⟨rng.table, rng.inext⟩
      let request : OriginalForestGuideArrow.DustRequest := {
        position := ⟨n.position.x, n.position.y + single n.height * 0.25⟩
        width := n.width, height := (single n.height * 0.5).toInt32.toInt.toNat
        typeId := 5, speed := ⟨n.velocity.x, 2⟩ }
      let (pool, particle, stream) := if roll == 0 then pool.create request stream else (pool, none, stream)
      let dust := (particle.map fun p => { p with velocity := ⟨p.velocity.x * 0.5, p.velocity.y * 0.1⟩ }).toArray
      let (table, inext) := stream.state
      pure (n, effect, { table, inext }, pool, dust)
    | .zombie => do
      let n := zombieStuck players n
      let pursue := n.ai3 < 60 && (!world.dayTime || eclipse || graveyard || n.position.y.toFloat > world.worldSurface * 16)
      let (roll, rng) := if pursue then rng.next 1000 else (1, rng)
      let effect := if roll == 0 then some .zombieGroan else none
      let rng := if roll == 0 then playSound ⟨14, 1, n.position⟩ rng else rng
      let n := zombieAcceleration enemy.npcType (seekZombie world players graveyard eclipse n)
      let canJump := grounded world.grid n
      let n := zombieStepUp world.grid n
      let n ← if canJump then zombieJump world.grid n else pure n
      pure (n, effect, rng, pool, #[])
  let noGravity := kind == .demonEye || enemy.noGravity
  let n := { n with immune := n.immune.map fun value => if value > 0 then value - 1 else value }
  let n := if noGravity then n else { n with velocity.y := min maxFall (n.velocity.y + gravity) }
  let n := if n.velocity.x.toFloat < 0.005 && n.velocity.x.toFloat > -0.005 then { n with velocity.x := 0 } else n
  let velocity := OriginalCollision.walkDownSlope world.grid n.position n.velocity n.width n.height gravity
  let (wetEnemy, pool, rng, splashDust, splashSounds) ← waterContact world.grid
    { enemy with body := { n with velocity }, noGravity } pool rng playSound
  let n := move world.grid kind gravity wetEnemy.body
  let (n, nearby) := OriginalGreenSlime.checkActive world players (animation kind n)
  let n := { n with netUpdate := false, justHit := false }
  let sounds := if effect == some .zombieGroan then #[Sound.mk 14 1 (prepare enemy.body).position] else #[]
  return {
    enemy := { wetEnemy with body := n, noGravity }, nearby, effect, rng, dustPool := pool
    dust := dust ++ splashDust, sounds := sounds ++ splashSounds }

end Lean4Terria.OriginalNightEnemies
