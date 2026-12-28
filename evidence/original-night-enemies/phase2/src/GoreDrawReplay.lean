import Lean.Data.Json
import Lean4Terria.OriginalNightEnemies
import Lean4Terria.OriginalTileRules


open Lean Lean4Terria
open OriginalGreenSlime (Rng Slime)
open OriginalNightEnemies (Enemy Effect Step)
open OriginalCollision (Vector Grid TileRules)
open OriginalWorld (Tile LiquidKind)

private def arr (j : Json) : Array Json := j.getArr?.toOption.getD #[]
private def int (j : Json) : Int := j.getInt?.toOption.getD 0
private def nat (j : Json) : Nat := (int j).toNat
private def flag (j : Json) : Bool := j.getBool?.toOption.getD (int j != 0)
private def str (j : Json) : String := j.getStr?.toOption.getD ""
private def f64 (j : Json) : Float := (j.getNum?.toOption.getD 0).toFloat
private def f32 (j : Json) : Float32 := Float32.ofBits (nat j).toUInt32

private def vec (j : Json) : Vector :=
  let a := arr j
  ⟨f32 a[0]!, f32 a[1]!⟩

private def rect (j : Json) : Int × Int × Int × Int :=
  let a := arr j
  (int a[0]!, int a[1]!, int a[2]!, int a[3]!)

private def readRng (j : Json) : Rng :=
  ⟨(arr (j.getObjValD "table")).map (Int32.ofInt ∘ int), nat (j.getObjValD "index")⟩

private def readPlayer (j : Json) : OriginalGreenSlime.Player :=
  let f := j.getObjValD
  { index := 1, active := flag (f "active"), dead := flag (f "dead"), ghost := flag (f "ghost")
    position := vec (f "position"), width := nat (f "width"), height := nat (f "height")
    aggro := int (f "aggro"), itemAnimation := int (f "itemAnimation") }

private def readEnemy (j : Json) : Enemy :=
  let f := j.getObjValD
  let ai := arr (f "ai")
  { npcType := int (f "type"), netId := int (f "netID")
    lastInteraction := int (f "lastInteraction"), noGravity := flag (f "noGravity"), noTileCollide := flag (f "noTileCollide")
    wetCount := nat (f "wetCount"), lavaWet := flag (f "lavaWet"), honeyWet := flag (f "honeyWet"), shimmerWet := flag (f "shimmerWet")
    body :=
      { active := flag (f "active"), position := vec (f "position"), velocity := vec (f "velocity")
        oldPosition := vec (f "oldPosition"), oldVelocity := vec (f "oldVelocity")
        width := nat (f "width"), height := nat (f "height")
        direction := int (f "direction"), directionY := int (f "directionY")
        oldDirection := int (f "oldDirection"), oldDirectionY := int (f "oldDirectionY")
        spriteDirection := int (f "spriteDirection"), target := int (f "target")
        oldTarget := int (f "oldTarget"), targetRect := rect (f "targetRect")
        ai0 := f32 ai[0]!, ai1 := f32 ai[1]!, ai2 := f32 ai[2]!, ai3 := f32 ai[3]!
        collideX := flag (f "collideX"), collideY := flag (f "collideY"), wet := flag (f "wet")
        life := int (f "life"), lifeMax := int (f "lifeMax"), damage := int (f "damage")
        defDamage := int (f "defDamage"), defense := int (f "defense"), defDefense := int (f "defDefense")
        color := let a := arr (f "color"); ⟨nat a[0]!,nat a[1]!,nat a[2]!,nat a[3]!⟩
        value := f32 (f "value"), knockBackResist := f32 (f "knockBackResist"), alpha := nat (f "alpha"), npcSlots := f32 (f "npcSlots")
        immune := (arr (f "immune")).map int
        timeLeft := int (f "timeLeft")
        scale := f32 (f "scale"), rotation := f32 (f "rotation"), gfxOffY := f32 (f "gfxOffY")
        stepSpeed := f32 (f "stepSpeed"), stairFall := flag (f "stairFall")
        soundDelay := int (f "soundDelay"), aiAction := int (f "aiAction")
        justHit := flag (f "justHit"), netUpdate := flag (f "netUpdate")
        despawnEncouraged := flag (f "despawnEncouraged")
        frameY := (rect (f "frame")).2.1, frameCounter := Float.ofBits (nat (f "frameCounter")).toUInt64 } }

private def expect [BEq α] [Repr α] (field : String) (actual expected : α) : Except String Unit := do
  unless actual == expected do
    throw s!"{field}: Lean {repr actual}; original {repr expected}"

private def floats (f : Float32) : Float × UInt32 := (f.toFloat, f.toBits)

private def compare (actual expected : Enemy) : Except String Unit := do
  let a := actual.body
  let b := expected.body
  expect "netID/type" (actual.netId, actual.npcType) (expected.netId, expected.npcType)
  expect "position" (floats a.position.x, floats a.position.y) (floats b.position.x, floats b.position.y)
  expect "velocity" (floats a.velocity.x, floats a.velocity.y) (floats b.velocity.x, floats b.velocity.y)
  expect "oldPosition" (floats a.oldPosition.x, floats a.oldPosition.y) (floats b.oldPosition.x, floats b.oldPosition.y)
  expect "oldVelocity" (floats a.oldVelocity.x, floats a.oldVelocity.y) (floats b.oldVelocity.x, floats b.oldVelocity.y)
  expect "directions" (a.direction, a.directionY, a.spriteDirection, a.oldDirection, a.oldDirectionY)
    (b.direction, b.directionY, b.spriteDirection, b.oldDirection, b.oldDirectionY)
  expect "collisions / gravity" (a.collideX, a.collideY, a.stairFall, actual.noGravity)
    (b.collideX, b.collideY, b.stairFall, expected.noGravity)
  expect "liquid" (a.wet, actual.wetCount, actual.lavaWet, actual.honeyWet, actual.shimmerWet)
    (b.wet, expected.wetCount, expected.lavaWet, expected.honeyWet, expected.shimmerWet)
  expect "combat stats" (a.lifeMax,a.defDamage,a.defense,a.defDefense,a.immune) (b.lifeMax,b.defDamage,b.defense,b.defDefense,b.immune)
  expect "defaults bits" (a.scale.toBits,a.value.toBits,a.knockBackResist.toBits,a.npcSlots.toBits) (b.scale.toBits,b.value.toBits,b.knockBackResist.toBits,b.npcSlots.toBits)
  expect "tracking" (a.target, a.oldTarget, a.targetRect) (b.target, b.oldTarget, b.targetRect)
  expect "active / timeLeft" (a.active, a.timeLeft, a.despawnEncouraged) (b.active, b.timeLeft, b.despawnEncouraged)
  expect "gfxOffY / stepSpeed" (floats a.gfxOffY, floats a.stepSpeed) (floats b.gfxOffY, floats b.stepSpeed)
  expect "rotation" (floats a.rotation) (floats b.rotation)
  expect "animation" (a.frameY, a.frameCounter.toBits)
    (b.frameY, b.frameCounter.toBits)
  expect "AI timers" (a.ai0.toBits, a.ai1.toBits, a.ai2.toBits, a.ai3.toBits)
    (b.ai0.toBits, b.ai1.toBits, b.ai2.toBits, b.ai3.toBits)
  expect "life / effects" (a.life, a.lifeMax, a.soundDelay, a.netUpdate, a.justHit, a.aiAction)
    (b.life, b.lifeMax, b.soundDelay, b.netUpdate, b.justHit, b.aiAction)



private def color (j : Json) : OriginalForestChatLayout.Color :=
  let a := arr j
  ⟨nat a[0]!,nat a[1]!,nat a[2]!,nat a[3]!⟩
private def run (path : String) : IO Unit := do
  let j ← IO.ofExcept <| (Json.parse (← IO.FS.readFile path)).mapError IO.userError
  let rows := arr (j.getObjValD "combat")
  let mut sprites := 0
  for row in rows do
    let f := row.getObjValD
    let b := (f "before").getObjValD
    let particle : OriginalNightEnemies.Gore := {slot:=0,typeId:=nat (b "type"),position:=vec (b "position"),velocity:=vec (b "velocity"),scale:=f32 (b "scale"),rotation:=f32 (b "rotation"),alpha:=int (b "alpha"),active:=flag (b "active")}
    let result ← IO.ofExcept <| (OriginalNightEnemies.goreSprite particle (vec (f "screen")) (color (f "light"))).mapError IO.userError
    let some result := result | throw <| IO.userError "missing gore sprite"
    let drawn := arr (f "sprites")
    IO.ofExcept <| (expect "NPC draw count" drawn.size 1).mapError IO.userError
    let actual := result
    let expected := drawn[0]!.getObjValD
    let values := (expected "fields").getObjValD
    let check := do
      expect "draw texture" actual.tex (str (expected "texture"))
      let fields := #[actual.sourceX,actual.sourceY,actual.sourceW,actual.sourceH,actual.destX,actual.destY,
        actual.destW,actual.destH,actual.originX,actual.originY,actual.rotSin,actual.rotCos,actual.depth]
      let names := #["sourceX","sourceY","sourceW","sourceH","destinationX","destinationY",
        "destinationW","destinationH","originX","originY","rotationSin","rotationCos","depth"]
      for k in [:fields.size] do expect names[k]! fields[k]!.toBits (nat (values names[k]!)).toUInt32
      expect "color/effects" (actual.color,actual.effects) ((nat (values "color")).toUInt32,nat (values "effects"))
      for sample in arr (f "alphaSamples") do
        let a := OriginalNightEnemies.goreAlpha particle (color (sample.getObjValD "light"))
        expect "NPC.GetAlpha" a (color (sample.getObjValD "result"))
      expect "no RNG draw" (readRng (f "rngBefore")) (readRng (f "rngAfter"))
    match check with
    | .ok () => pure ()
    | .error e => throw <| IO.userError s!"gore draw {particle.typeId} alpha{particle.alpha} scale{particle.scale}: {e}"
    sprites := sprites + drawn.size
  IO.println s!"PASS {rows.size} full Main.DrawGore calls /{sprites} native FNA sprites, {rows.size*4} full Gore.GetAlpha calls, bit exact"

def main (args : List String) : IO Unit := do
  for path in args do run path
