import Lean.Data.Json
import Lean4Terria.OriginalDungeonSpikeBall
import Lean4Terria.OriginalTileRules
open Lean Lean4Terria
open OriginalCollision (Vector Grid)
open OriginalDungeonSpikeBall (Enemy)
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
  let e := OriginalDungeonSpikeBall.spawn 2200 3200
  { e with
    body := { e.body with
      position := vec (f "position"),velocity := vec (f "velocity")
      width := nat (f "width"),height := nat (f "height")
      direction := int (f "direction"),spriteDirection := int (f "spriteDirection")
      gfxOffY := f32 (f "gfxOffY"),scale := f32 (f "scale"),rotation := f32 (f "rotation")
      alpha := nat (f "alpha"),frameY := int (arr (f "frame"))[1]!
      ai0 := f32 (arr (f "ai"))[0]!,ai1 := f32 (arr (f "ai"))[1]!,ai2 := f32 (arr (f "ai"))[2]!,ai3 := f32 (arr (f "ai"))[3]! }
    }
private def checkState (e : Enemy) (j : Json) : Except String Unit := do
  let n := e.body
  let f := j.getObjValD
  for (key,v) in #[ ("position",n.position),("velocity",n.velocity),
      ("oldPosition",n.oldPosition),("oldVelocity",n.oldVelocity)] do
    check key (bits v) (bits (vec (f key)))
  for (key,v) in #[("direction",n.direction),("directionY",n.directionY),("oldDirection",n.oldDirection),
      ("oldDirectionY",n.oldDirectionY),("spriteDirection",n.spriteDirection),("target",n.target),
      ("oldTarget",n.oldTarget),("timeLeft",n.timeLeft),("life",n.life),("lifeMax",n.lifeMax),
      ("friendlyRegen",(0 : Int)),("aiAction",n.aiAction),("soundDelay",n.soundDelay)] do check key v (int (f key))
  for (key,v) in #[("scale",n.scale),("rotation",n.rotation),("gfxOffY",n.gfxOffY),("stepSpeed",n.stepSpeed)] do
    check key v.toBits (f32 (f key)).toBits
  for (key,v) in #[("active",n.active),("collideX",n.collideX),("collideY",n.collideY),
      ("wet",n.wet),("stairFall",n.stairFall),("justHit",n.justHit),("netUpdate",n.netUpdate),
      ("despawnEncouraged",n.despawnEncouraged)] do check key v (flag (f key))
  check "AI" #[n.ai0.toBits,n.ai1.toBits,n.ai2.toBits,n.ai3.toBits] ((arr (f "ai")).map (fun v => (nat v).toUInt32))
  check "frame" (n.frameY,n.frameCounter.toFloat32.toBits) (int (arr (f "frame"))[1]!, (f32 (f "frameCounter")).toBits)
  check "oldPos cache" (Array.replicate 10 ((0 : UInt32),(0 : UInt32))) ((arr (f "oldPos")).map (bits ∘ vec))
  if (j.getObjVal? "oldRot").isOk then
    check "oldRot cache" (Array.replicate 10 (0 : UInt32)) ((arr (f "oldRot")).map (fun v => (nat v).toUInt32))
private def sprite (a : OriginalForestChatLayout.Sprite) (j : Json) : Except String Unit := do
  let f := j.getObjValD
  let values := (f "values").getObjValD
  check "texture" a.tex ((f "texture").getStr?.toOption.getD "")
  let fields := #[a.sourceX,a.sourceY,a.sourceW,a.sourceH,a.destX,a.destY,a.destW,a.destH,a.originX,a.originY,a.rotSin,a.rotCos,a.depth]
  let names := #["sourceX","sourceY","sourceW","sourceH","destinationX","destinationY","destinationW","destinationH","originX","originY","rotationSin","rotationCos","depth"]
  for i in [:names.size] do
    let a := fields[i]!.toBits
    let b := (nat (values names[i]!)).toUInt32
    -- Invalid IEEE operations do not specify a portable NaN sign/payload.
    -- Compare that category, while retaining exact bits for every finite value.
    let nan := fun v : UInt32 => (v &&& 0x7f800000) == 0x7f800000 && (v &&& 0x007fffff) != 0
    unless nan a && nan b do check names[i]! a b
  check "color/effects" (a.color,a.effects) ((nat (values "color")).toUInt32,nat (values "effects"))
private def checkDraw (e : Enemy) (j : Json) : Except String OriginalDungeonSpikeBall.Drawing := do
  let f := j.getObjValD
  let base := arr (f "light")
  let lighting := fun x y => ({
    r := ((int base[0]! + x*13) % 256).toNat
    g := ((int base[1]! + y*17) % 256).toNat
    b := ((int base[2]! + (x-y)*7) % 256).toNat
    a := nat base[3]! } : OriginalGreenSlime.Color)
  let result := OriginalDungeonSpikeBall.draw e (vec (f "screen")) lighting
  let expected := arr (f "sprites")
  check "sprite count" result.sprites.size expected.size
  for i in [:expected.size] do
    (sprite result.sprites[i]! expected[i]!).mapError fun why => s!"sprite {i}: {why}"
  check "draw rotation writeback" result.enemy.body.rotation.toBits (f32 ((f "after").getObjValD "rotation")).toBits
  let a := readRng (f "rngBefore")
  let b := readRng (f "rngAfter")
  check "draw RNG" (a.table,a.inext) (b.table,b.inext)
  return result

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "native drawing JSON required")
  let j ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let mut posed := 0
  let mut sprites := 0
  for row in arr (j.getObjValD "posed") do
    let result ← IO.ofExcept ((checkDraw (drawingEnemy (row.getObjValD "before")) row).mapError fun why => s!"posed {posed}: {why}")
    sprites := sprites + result.sprites.size
    posed := posed + 1
  let grid : Grid := {
    width := 360,height := 600
    tileAt := fun _ y => if y ≥ 200 then { id := some 44 } else {}
    rules := OriginalTileRules.collision }
  let world : OriginalGreenSlime.World := { grid,worldSurface := 115,rockLayer := 170,frameHeight := 34,frameCount := 1 }
  let mut e := OriginalDungeonSpikeBall.spawn 2200 3200
  let mut rng := OriginalGreenSlime.Rng.seed 1212
  let mut count := 0
  for row in arr (j.getObjValD "continuous") do
    let f := row.getObjValD
    let tick := nat (f "tick")
    let direction := int (f "direction")
    if tick == 0 then
      e := OriginalDungeonSpikeBall.spawn 2200 3200
      rng := OriginalGreenSlime.Rng.seed 1212
    let p : OriginalGreenSlime.Player := { index := 0,position := ⟨if direction == 1 then 2360 else 2040,3158⟩ }
    let checks : Except String (Enemy × OriginalGreenSlime.Rng × Nat) := do
      checkState e (f "before")
      let original := readRng (f "rngBefore")
      check "entry RNG" (rng.table,rng.inext) (original.table,original.inext)
      let next ← OriginalDungeonSpikeBall.update world #[p] rng e
      checkState next.enemy (f "after")
      let original := readRng (f "rngAfter")
      check "exit RNG" (next.rng.table,next.rng.inext) (original.table,original.inext)
      let drawing ← checkDraw next.enemy (f "drawing")
      checkState drawing.enemy ((f "drawing").getObjValD "after")
      return (drawing.enemy,next.rng,drawing.sprites.size)
    let (after,random,drawCount) ← IO.ofExcept (checks.mapError fun why => s!"dir {direction} tick {tick}: {why}")
    e := after
    rng := random
    sprites := sprites + drawCount
    count := count + 1
  IO.println s!"PASS {posed} poses and {count} independent continuous UpdateNPC -> DrawNPCDirect frames, {sprites} sprites x16 fields, spatial light and rotation writeback, full RNG carried"
