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
        playerInteraction := (arr (f "playerInteraction")).any flag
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
  expect "body metadata" (a.width,a.height,a.damage,a.alpha,a.color,actual.lastInteraction,a.playerInteraction,actual.noTileCollide)
    (b.width,b.height,b.damage,b.alpha,b.color,expected.lastInteraction,b.playerInteraction,expected.noTileCollide)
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
  let combat := j.getObjValD "combat"
  let mode := str (combat.getObjValD "mode")
  let pool : OriginalForestGuideArrow.DustPool := { viewport := some {position:=⟨3400,1900⟩,width:=1120,height:=704} }
  let rows := arr (combat.getObjValD "rows")
  for row in rows do
    let f := row.getObjValD
    let seed := int (f "seed")
    let n := readEnemy (f "before")
    let rng := unified (readRng (f "rngBefore"))
    let context : OriginalCombat.Loot.Context := {grid:=some (world "" false).grid,needsLife:=seed%3==1,needsMana:=seed%3==2}
    let check : Except String Unit := do
      if mode == "loot" then
        let out := OriginalNightEnemies.dropLoot context n rng
        checkItems out.drops (f "items")
        expect "full56 loot RNG" (oldRng out.random) (readRng (f "rngAfter"))
      else if mode == "effects" then
        let out := OriginalNightEnemies.hitEffects (world "" false).grid pool (Array.replicate 600 false) n (seed%3-1) (Float.ofInt (seed%5*7)) rng
        checkDust out.dust (f "dust")
        checkGore out.gore (f "gore")
        expect "full56 effects RNG" (oldRng out.random) (readRng (f "rngAfter"))
      else if mode == "contact" then
        let before := (f "playerBefore").getObjValD
        let after := (f "playerAfter").getObjValD
        let body : OriginalPlayerCollision.Body := {position:=vec (before "position"),velocity:=vec (before "velocity"),fallStart:=int (before "fallStart")}
        let health : OriginalPlayerLiquidHealth.Health := {statLife:=int (before "statLife"),statLifeMax:=100,statLifeMax2:=100,lifeRegenTime:=f32 (before "lifeRegenTime"),immune:=flag (before "immune"),immuneTime:=int (before "immuneTime")}
        let result := OriginalNightEnemies.contact n body health (int (before "statDefense")) pool rng
        let (body,health,dust,random) := match result with
          | none => (body,health,#[],rng)
          | some hit => (hit.body,hit.health,hit.effects.dust,hit.effects.random)
        expect "player HP/immunity" (health.statLife,health.immune,health.immuneTime,health.dead,health.lifeRegenTime.toBits) (int (after "statLife"),flag (after "immune"),int (after "immuneTime"),flag (after "dead"),(f32 (after "lifeRegenTime")).toBits)
        expect "player knockback" (body.velocity.x.toBits,body.velocity.y.toBits,body.fallStart) ((vec (after "velocity")).x.toBits,(vec (after "velocity")).y.toBits,int (after "fallStart"))
        checkDust dust (f "dust")
        expect "full56 contact RNG" (oldRng random) (readRng (f "rngAfter"))
      else
        let (hit,damage,random) := OriginalStarterMelee.strikeNpc n.toCombatNpc (seed%8*7) 3.75 (seed%3-1) (seed%4==3) rng
        let n := n.applyHit hit
        let effects := OriginalNightEnemies.hitEffects (world "" false).grid pool (Array.replicate 600 false) n (seed%3-1) (Float.ofInt damage) random
        let mut random := effects.random
        if flag (f "audioOn") then
          let ctx : OriginalNightEnemies.AudioContext := {supported:=true,cameraCenter:=⟨3960,2252⟩}
          let hit ← OriginalNightEnemies.playAudio ctx {} n.hitSound (oldRng random)
          let mut played := hit.played.toArray
          random := unified hit.random
          if n.body.life ≤ 0 then
            let died ← OriginalNightEnemies.playAudio ctx hit.state n.deathSound (oldRng random)
            played := played ++ died.played.toArray
            random := unified died.random
          let native := (arr (f "voiceOps")).filter fun (x : Json) => str (x.getObjValD "kind") == "play"
          expect "strike/death played count" played.size native.size
          for k in [:played.size] do
            let some p := played[k]? | throw "missing strike sound"
            let v := native[k]!.getObjValD
            expect "strike/death sound" p.asset (str (v "asset"))
            expect "strike/death sound bits" (p.volume.toBits,p.pan.toBits,p.pitch.toBits)
              ((nat (v "volume")).toUInt32,(nat (v "pan")).toUInt32,(nat (v "pitch")).toUInt32)
        let loot := if n.body.life ≤ 0 then OriginalNightEnemies.dropLoot context n random else {random}
        let n := if n.body.life ≤ 0 then {n with body.active:=false} else n
        compare n (readEnemy (f "after"))
        expect "strike damage" damage (int (f "dealt"))
        checkDust effects.dust (f "dust")
        checkGore effects.gore (f "gore")
        checkItems loot.drops (f "items")
        expect "full56 strike/death RNG" (oldRng loot.random) (readRng (f "rngAfter"))
    match check with
    | .ok () => pure ()
    | .error e => throw <| IO.userError s!"{mode}/{n.npcType}/seed{seed}: {e}"
  IO.println s!"PASS {mode}: {rows.size} complete native methods, fields + full56 RNG"

def main (args : List String) : IO Unit := do
  for path in args do run path
