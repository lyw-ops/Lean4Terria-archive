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
    noGravity := flag (f "noGravity"), noTileCollide := flag (f "noTileCollide")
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


private def world (name : String) (day : Bool) : OriginalGreenSlime.World :=
  { grid := { width := 512, height := 600
              tileAt := fun x y =>
                let solid := (y ≥ 150 && !(name == "cliff" && x ≥ 247 && x < 260 && y < 180)) ||
                  (name == "wall" && x == 248 && y ≥ 142 && y < 150) ||
                  (name == "step" && x ≥ 248 && x < 250 && y == 149)
                { id := if solid then some 0 else none
                  liquid := if name == "water" && x ≥ 244 && x < 251 && y ≥ 145 && y < 150 then some ⟨.water,255⟩ else none }
              rules := fun id => { solid := id == 0 } }
    dayTime := day, worldSurface := 150, rockLayer := 300, screenWidth := 1920, screenHeight := 1200 }


private def unified (r : Rng) : UnifiedRandom := ⟨r.table,r.inext⟩
private def oldRng (r : UnifiedRandom) : Rng := let (table,inext) := r.state; {table,inext}
private def checkDust (actual : Array OriginalForestGuideArrow.DustParticle) (j : Json) : Except String Unit := do
  let expected := arr j
  expect "dust count" actual.size expected.size
  for i in [:actual.size] do
    let some a := actual[i]? | throw "dust index"
    let b := expected[i]!.getObjValD
    expect "dust position" (a.position.x.toBits,a.position.y.toBits) ((vec (b "position")).x.toBits,(vec (b "position")).y.toBits)
    expect "dust velocity" (a.velocity.x.toBits,a.velocity.y.toBits) ((vec (b "velocity")).x.toBits,(vec (b "velocity")).y.toBits)
    expect "dust attributes" (a.request.typeId,a.request.alpha,a.scale.toBits,a.noGravity) (nat (b "type"),int (b "alpha"),(f32 (b "scale")).toBits,flag (b "noGravity"))
    expect "dust frame" (a.frame.x,a.frame.y,a.frame.w,a.frame.h) (rect (b "frame"))
private def checkGore (actual : Array OriginalNightEnemies.Gore) (j : Json) : Except String Unit := do
  let expected := arr j
  expect "gore count" actual.size expected.size
  for i in [:actual.size] do
    let some a := actual[i]? | throw "gore index"
    let b := expected[i]!.getObjValD
    expect "gore type" a.typeId (nat (b "type"))
    expect "gore position" (a.position.x.toBits,a.position.y.toBits) ((vec (b "position")).x.toBits,(vec (b "position")).y.toBits)
    expect "gore velocity" (a.velocity.x.toBits,a.velocity.y.toBits) ((vec (b "velocity")).x.toBits,(vec (b "velocity")).y.toBits)
    expect "gore scale" a.scale.toBits (f32 (b "scale")).toBits
    expect "gore reset" (a.active,a.rotation.toBits,a.alpha,a.timeLeft,a.sticky,a.behindTiles) (flag (b "active"),(f32 (b "rotation")).toBits,int (b "alpha"),int (b "timeLeft"),flag (b "sticky"),flag (b "behindTiles"))
private def checkItems (actual : Array OriginalItems.Drop) (j : Json) : Except String Unit := do
  let expected := arr j
  expect "drop count" actual.size expected.size
  for i in [:actual.size] do
    let some a := actual[i]? | throw "drop index"
    let b := expected[i]!.getObjValD
    expect "drop stack" (a.stack.item.toNat,a.stack.count,a.stack.prefixId.toNat) (nat (b "type"),nat (b "count"),nat (b "prefix"))
    expect "drop position" (a.position.x.toBits,a.position.y.toBits) ((vec (b "position")).x.toBits,(vec (b "position")).y.toBits)
    expect "drop velocity" (a.velocity.x.toBits,a.velocity.y.toBits) ((vec (b "velocity")).x.toBits,(vec (b "velocity")).y.toBits)


private def run (path : String) : IO Unit := do
  let j ← IO.ofExcept <| (Json.parse (← IO.FS.readFile path)).mapError IO.userError
  let cases := arr (j.getObjValD "combat")
  let mut total := 0
  let mut executed := 0
  for c in cases do
    let f := c.getObjValD
    let id := nat (f "id")
    let random := UnifiedRandom.seed (int (f "seed"))
    IO.ofExcept <| (expect "Gore entry random" (oldRng random) (readRng (f "randomBefore"))).mapError IO.userError
    let (_,created,random) ← IO.ofExcept <| (OriginalNightEnemies.newGore (world "" false).grid (Array.replicate 600 false) id ⟨3910.75,2320.25⟩ (vec (f "rawVelocity")) (f32 (f "scale")) random).mapError IO.userError
    let some particle := created | throw <| IO.userError "gore not created"
    IO.ofExcept <| (checkGore #[particle] (.arr #[f "birth"])).mapError IO.userError
    IO.ofExcept <| (expect "Gore birth random" (oldRng random) (readRng (f "randomAfterBirth"))).mapError IO.userError
    let mut particle := particle
    for row in arr (f "frames") do
      let tick := nat (row.getObjValD "tick")
      if particle.active then executed := executed+1
      let next ← IO.ofExcept <| (OriginalNightEnemies.updateGore (world "" false).grid particle).mapError IO.userError
      let check := do
        checkGore #[next] (.arr #[row.getObjValD "body"])
        expect "Gore full56 RNG" (oldRng random) (readRng (row.getObjValD "rng"))
      match check with
      | .ok () => pure ()
      | .error e => throw <| IO.userError s!"Gore{id}/scale{particle.scale}/tick{tick}: {e}"
      particle := next
      total := total+1
  IO.println s!"PASS {cases.size} Gore births, {total} continuous ticks /{executed} full Gore.Update calls, f32 bits + full56 RNG"

def main (args : List String) : IO Unit := do
  for path in args do run path
