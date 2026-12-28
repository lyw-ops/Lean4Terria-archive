import Lean.Data.Json
import Lean4Terria.OriginalCursedSkull
import Lean4Terria.OriginalDarkCasterEffects
import Lean4Terria.OriginalTileRules

open Lean Lean4Terria
open OriginalCursedSkull (Enemy)
open OriginalAngryBones (BannerProgress)
open OriginalCollision (Vector Grid)
open OriginalForestGuideArrow (DustPool DustParticle)
open OriginalPlayerLiquidHealth (Health)

private def arr (j : Json) : Array Json := j.getArr?.toOption.getD #[]
private def int (j : Json) : Int := j.getInt?.toOption.getD 0
private def nat (j : Json) : Nat := (int j).toNat
private def flag (j : Json) : Bool := j.getBool?.toOption.getD false
private def f32 (j : Json) : Float32 := Float32.ofBits (nat j).toUInt32

private def vec (j : Json) : Vector :=
  let v := arr j
  ⟨f32 v[0]!, f32 v[1]!⟩

private def bits (v : Vector) : UInt32 × UInt32 := (v.x.toBits, v.y.toBits)

private def rect (j : Json) : Int × Int × Int × Int :=
  let a := arr j
  (int a[0]!, int a[1]!, int a[2]!, int a[3]!)

private def check [BEq α] [Repr α] (field : String) (actual expected : α) : Except String Unit := do
  unless actual == expected do
    throw s!"{field}: Lean {repr actual}, original {repr expected}"

private def readEnemy (j : Json) : Enemy :=
  let f := j.getObjValD
  let ai := (arr (f "ai")).map f32
  { body :=
    { active := flag (f "active"), position := vec (f "position"), velocity := vec (f "velocity")
      oldPosition := vec (f "oldPosition"), oldVelocity := vec (f "oldVelocity")
      width := nat (f "width"), height := nat (f "height")
      direction := int (f "direction"), directionY := int (f "directionY")
      oldDirection := int (f "oldDirection"), oldDirectionY := int (f "oldDirectionY")
      spriteDirection := int (f "spriteDirection"), target := int (f "target"), oldTarget := int (f "oldTarget")
      targetRect := rect (f "targetRect"), aiAction := int (f "aiAction")
      ai0 := ai[0]!, ai1 := ai[1]!, ai2 := ai[2]!, ai3 := ai[3]!
      life := int (f "life"), lifeMax := int (f "lifeMax"), damage := int (f "damage"), defense := int (f "defense")
      collideX := flag (f "collideX"), collideY := flag (f "collideY"), wet := flag (f "wet")
      justHit := flag (f "justHit"), netUpdate := flag (f "netUpdate")
      gfxOffY := f32 (f "gfxOffY"), stepSpeed := f32 (f "stepSpeed"), rotation := f32 (f "rotation")
      knockBackResist := f32 (f "knockBackResist"), value := f32 (f "value"), scale := f32 (f "scale")
      npcSlots := f32 (f "npcSlots"), timeLeft := int (f "timeLeft"), soundDelay := int (f "soundDelay")
      despawnEncouraged := flag (f "despawnEncouraged"), stairFall := flag (f "stairFall")
      immune := (Array.replicate 256 0).set! 0 (int (f "immune"))
      playerInteraction := flag (f "playerInteraction"), frameY := int (arr (f "frame"))[1]!
      frameCounter := (f32 (f "frameCounter")).toFloat } }

private def checkNpc (label : String) (actual expected : Enemy) : Except String Unit := do
  let a := actual.body
  let b := expected.body
  check (label ++ " hp and flags") (a.life, a.active, a.justHit, a.netUpdate) (b.life, b.active, b.justHit, b.netUpdate)
  check (label ++ " position") (bits a.position) (bits b.position)
  check (label ++ " velocity") (bits a.velocity) (bits b.velocity)
  check (label ++ " old position/velocity") (bits a.oldPosition, bits a.oldVelocity)
    (bits b.oldPosition, bits b.oldVelocity)
  check (label ++ " AI") (a.ai0.toBits, a.ai1.toBits, a.ai2.toBits, a.ai3.toBits)
    (b.ai0.toBits, b.ai1.toBits, b.ai2.toBits, b.ai3.toBits)
  check (label ++ " tracking") (a.target, a.oldTarget, a.targetRect, a.direction, a.directionY,
    a.oldDirection, a.oldDirectionY, a.spriteDirection)
    (b.target, b.oldTarget, b.targetRect, b.direction, b.directionY, b.oldDirection, b.oldDirectionY, b.spriteDirection)
  check (label ++ " credit and immunity") (a.playerInteraction, a.immune[0]!)
    (b.playerInteraction, b.immune[0]!)
  check (label ++ " current frame and activity")
    (a.frameY, a.frameCounter.toFloat32.toBits, a.timeLeft, a.despawnEncouraged)
    (b.frameY, b.frameCounter.toFloat32.toBits, b.timeLeft, b.despawnEncouraged)
  check (label ++ " terrain contacts")
    (a.collideX, a.collideY, a.stairFall, a.gfxOffY.toBits, a.stepSpeed.toBits)
    (b.collideX, b.collideY, b.stairFall, b.gfxOffY.toBits, b.stepSpeed.toBits)


private def frameCase (before : Enemy) (row : Json) : Except String Enemy := do
  let f := row.getObjValD
  checkNpc "continuous entry" before (readEnemy (f "before"))
  let after := readEnemy (f "after")
  let direction := int (f "direction")
  let player : OriginalGreenSlime.Player :=
    { index := 0, active := true
      position := ⟨(if direction == 1 then 2360 else 2040),2374⟩ }
  let grid : Grid :=
    { width := 360, height := 600
      tileAt := fun _ y => if y ≥ 151 then { id := some 44, wall := 96 } else { wall := 96 }
      rules := OriginalTileRules.collision }
  let world : OriginalGreenSlime.World :=
    { grid, worldSurface := 115, rockLayer := 170, frameHeight := 30, frameCount := 3 }
  let next ← OriginalCursedSkull.update world #[player] (UnifiedRandom.seed 1212) before
  checkNpc "production update" next.enemy after
  let sprite := OriginalCursedSkull.npcSprite next.enemy (vec (f "screen"))
  let draws := arr (f "draws")
  check "one sprite" draws.size 1
  let draw := draws[0]!.getObjValD
  check "pixel frame range" (sprite.source.y == 0 || sprite.source.y == 30 || sprite.source.y == 60) true
  check "runtime pixel frame source" sprite.source.y next.enemy.body.frameY
  check "sprite source" (sprite.source.x,sprite.source.y,sprite.source.w,sprite.source.h) (rect (draw "source"))
  check "sprite position" (bits sprite.position) (bits (vec (draw "position")))
  check "sprite origin" (bits sprite.origin) (bits (vec (draw "origin")))
  check "sprite rotation/scale" (sprite.rotation.toBits,sprite.scale.toBits) ((f32 (draw "rotation")).toBits,(f32 (draw "scale")).toBits)
  check "sprite flip" sprite.flip (nat (draw "effects") == 1)
  let rgba := (arr (draw "rgba")).map nat
  check "white RGBA" rgba #[255,255,255,255]
  return next.enemy

def main (args : List String) : IO Unit := do
  let some path := args.head? | throw (IO.userError "native JSON required")
  let j ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let rows := arr (j.getObjValD "result")
  let mut current : Option Enemy := none
  for row in rows do
    let start := if nat (row.getObjValD "tick") == 0 then readEnemy (row.getObjValD "before")
      else match current with
        | some enemy => enemy
        | none => readEnemy (row.getObjValD "before")
    current := some (← IO.ofExcept (frameCase start row))
  IO.println s!"PASS {rows.size} native UpdateNPC → production update(frameHeight 30) → npcSprite draws, all three pixel frames"
