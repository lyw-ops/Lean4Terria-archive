import Lean.Data.Json
import Lean4Terria.OriginalOldSlime
import Lean4Terria.OriginalTileRules
open Lean Lean4Terria
open OriginalCollision (Vector Grid)
open OriginalOldSlime (Enemy)
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def int (j : Json) := j.getInt?.toOption.getD 0
private def nat (j : Json) := (int j).toNat
private def flag (j : Json) := j.getBool?.toOption.getD false
private def f32 (j : Json) := Float32.ofBits (nat j).toUInt32
private def vec (j : Json) : Vector := ⟨f32 (arr j)[0]!,f32 (arr j)[1]!⟩
private def bits (v : Vector) := (v.x.toBits,v.y.toBits)
private def check [BEq α] [Repr α] (field : String) (a b : α) : Except String Unit := do
  unless a == b do throw s!"{field}: Lean {repr a}; native {repr b}"
private def readRng (j : Json) : OriginalGreenSlime.Rng :=
  ⟨(arr (j.getObjValD "table")).map (Int32.ofInt ∘ int),nat (j.getObjValD "index")⟩
private def drawingEnemy (j : Json) : Enemy :=
  let f := j.getObjValD
  let e := OriginalOldSlime.spawn 2200 3200
  { e with
    body := { e.body with
      position := vec (f "position"),velocity := vec (f "velocity")
      width := nat (f "width"),height := nat (f "height")
      direction := int (f "direction"),spriteDirection := int (f "spriteDirection")
      gfxOffY := f32 (f "gfxOffY"),scale := f32 (f "scale"),rotation := f32 (f "rotation")
      alpha := nat (f "alpha"),frameY := int (arr (f "frame"))[1]! }
    oldPos := (arr (f "oldPos")).map vec }
private def checkState (e : Enemy) (j : Json) : Except String Unit := do
  let n := e.body
  let f := j.getObjValD
  for (key,v) in #[ ("position",n.position),("velocity",n.velocity),
      ("oldPosition",n.oldPosition),("oldVelocity",n.oldVelocity)] do
    check key (bits v) (bits (vec (f key)))
  for (key,v) in #[("direction",n.direction),("directionY",n.directionY),("oldDirection",n.oldDirection),
      ("oldDirectionY",n.oldDirectionY),("spriteDirection",n.spriteDirection),("target",n.target),
      ("oldTarget",n.oldTarget),("timeLeft",n.timeLeft),("life",n.life),("lifeMax",n.lifeMax),
      ("friendlyRegen",e.friendlyRegen),("aiAction",n.aiAction),("soundDelay",n.soundDelay)] do check key v (int (f key))
  for (key,v) in #[("scale",n.scale),("rotation",n.rotation),("gfxOffY",n.gfxOffY),("stepSpeed",n.stepSpeed)] do
    check key v.toBits (f32 (f key)).toBits
  for (key,v) in #[("active",n.active),("collideX",n.collideX),("collideY",n.collideY),
      ("wet",n.wet),("stairFall",n.stairFall),("justHit",n.justHit),("netUpdate",n.netUpdate),
      ("despawnEncouraged",n.despawnEncouraged)] do check key v (flag (f key))
  check "AI" #[n.ai0.toBits,n.ai1.toBits,n.ai2.toBits,n.ai3.toBits] ((arr (f "ai")).map (fun v => (nat v).toUInt32))
  check "frame" (n.frameY,n.frameCounter.toFloat32.toBits) (int (arr (f "frame"))[1]!, (f32 (f "frameCounter")).toBits)
  check "oldPos cache" (e.oldPos.map bits) ((arr (f "oldPos")).map (bits ∘ vec))
  if (j.getObjVal? "oldRot").isOk then
    check "oldRot cache" (e.oldRot.map Float32.toBits) ((arr (f "oldRot")).map (fun v => (nat v).toUInt32))
private def checkDraw (enemy : Enemy) (j : Json) : Except String Unit := do
  let f := j.getObjValD
  let rgba := arr (f "light")
  let light : OriginalGreenSlime.Color := ⟨nat rgba[0]!,nat rgba[1]!,nat rgba[2]!,nat rgba[3]!⟩
  let sprite := OriginalOldSlime.npcSprite enemy (vec (f "screen")) light
  let draws := arr (f "draws")
  check "one body draw" draws.size 1
  let d := draws[0]!.getObjValD
  let (x,y,w,h) := sprite.source
  check "source" #[x,y,w,h] ((arr (d "source")).map int)
  check "position" (bits sprite.position) (bits (vec (d "position")))
  check "origin" (bits sprite.origin) (bits (vec (d "origin")))
  check "vector scale" (bits sprite.scale) (bits (vec (d "scale")))
  check "rotation" sprite.rotation.toBits (f32 (d "rotation")).toBits
  check "color" #[sprite.color.r,sprite.color.g,sprite.color.b,sprite.color.a] ((arr (d "rgba")).map nat)
  check "effects" (if sprite.flip then 1 else 0 : Nat) (nat (d "effects"))
  check "depth" (0 : UInt32) (f32 (d "depth")).toBits
  let before := readRng (f "rngBefore")
  let after := readRng (f "rngAfter")
  check "draw does not consume RNG" (before.table,before.inext) (after.table,after.inext)

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "native drawing JSON required")
  let j ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  IO.ofExcept (check "TrailingMode / TrailCacheLength" (nat (j.getObjValD "trailingMode"),nat (j.getObjValD "trailLength")) (7,10))
  let mut posed := 0
  for row in arr (j.getObjValD "posed") do
    let e := drawingEnemy (row.getObjValD "before")
    IO.ofExcept ((checkDraw e row).mapError fun why => s!"posed {posed}: {why}")
    posed := posed + 1
  let grid : Grid := {
    width := 360,height := 600
    tileAt := fun _ y => if y ≥ 200 then { id := some 44 } else {}
    rules := OriginalTileRules.collision }
  let world : OriginalGreenSlime.World := { grid,worldSurface := 115,rockLayer := 170,frameHeight := 28,frameCount := 1 }
  let mut e := OriginalOldSlime.spawn 2200 3200
  let mut rng := OriginalGreenSlime.Rng.seed 1212
  let mut count := 0
  for row in arr (j.getObjValD "continuous") do
    let f := row.getObjValD
    let tick := nat (f "tick")
    let direction := int (f "direction")
    if tick == 0 then
      e := OriginalOldSlime.spawn 2200 3200
      rng := OriginalGreenSlime.Rng.seed 1212
    let p : OriginalGreenSlime.Player := { index := 0,position := ⟨if direction == 1 then 2360 else 2040,3158⟩ }
    let checks : Except String (OriginalOldSlime.Step) := do
      checkState e (f "before")
      let nativeRng := readRng (f "rngBefore")
      check "entry RNG" (rng.table,rng.inext) (nativeRng.table,nativeRng.inext)
      let step ← OriginalOldSlime.update world #[p] rng e
      checkState step.enemy (f "after")
      let nativeRng := readRng (f "rngAfter")
      check "exit RNG" (step.rng.table,step.rng.inext) (nativeRng.table,nativeRng.inext)
      checkDraw step.enemy (f "drawing")
      return step
    let step ← IO.ofExcept (checks.mapError fun why => s!"continuous dir {direction} tick {tick}: {why}")
    e := step.enemy
    rng := step.rng
    count := count + 1
  IO.println s!"PASS {posed} native DrawNPCDirect poses and {count} independent continuous UpdateNPC -> npcSprite frames, ten-position cache and full RNG carried"
