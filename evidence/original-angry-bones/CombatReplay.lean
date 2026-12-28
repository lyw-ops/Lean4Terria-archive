import Lean.Data.Json
import Lean4Terria.OriginalAngryBones
import Lean4Terria.OriginalTileRules

open Lean Lean4Terria
open OriginalAngryBones (Enemy BannerProgress)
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
  { netId := int (f "netID"), lastInteraction := int (f "lastInteraction"), body :=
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
      playerInteraction := flag (f "playerInteraction"), frameY := int (f "frameRow")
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
  check (label ++ " credit and immunity") (a.playerInteraction, actual.lastInteraction, a.immune[0]!)
    (b.playerInteraction, expected.lastInteraction, b.immune[0]!)
  check (label ++ " current frame and activity")
    (a.frameY, a.frameCounter.toFloat32.toBits, a.timeLeft, a.despawnEncouraged)
    (b.frameY, b.frameCounter.toFloat32.toBits, b.timeLeft, b.despawnEncouraged)
  check (label ++ " terrain contacts")
    (a.collideX, a.collideY, a.stairFall, a.gfxOffY.toBits, a.stepSpeed.toBits)
    (b.collideX, b.collideY, b.stairFall, b.gfxOffY.toBits, b.stepSpeed.toBits)

private def readRng (j : Json) : Array Int32 × Nat :=
  ((arr (j.getObjValD "table")).map (Int32.ofInt ∘ int), nat (j.getObjValD "index"))

private def checkRand (label : String) (rng : UnifiedRandom) (j : Json) : Except String Unit := do
  let (table, cursor) := rng.state
  let (originalTable, originalCursor) := readRng j
  check (label ++ " RNG cursor") cursor originalCursor
  unless table == originalTable do
    throw (label ++ " RNG seed table differs")

private def grid : Grid :=
  { width := 360, height := 600
    tileAt := fun _ y => if y ≥ 151 then { id := some 44, wall := 96 } else { wall := 96 }
    rules := OriginalTileRules.collision }

private def checkDrop (actual : OriginalItems.Drop) (j : Json) : Except String Unit := do
  let f := j.getObjValD
  check "drop item, count and prefix"
    (actual.stack.item.toNat, actual.stack.count, actual.stack.prefixId.toNat)
    (nat (f "type"), nat (f "count"), nat (f "prefix"))
  check "drop position" (bits actual.position) (bits (vec (f "position")))
  check "drop velocity" (bits actual.velocity) (bits (vec (f "velocity")))

private def checkDrops (actual : Array OriginalItems.Drop) (expected : Json) : Except String Unit := do
  let list := arr expected
  check "number of drops" actual.size list.size
  for i in [:list.size] do
    let some drop := actual[i]? | throw "expected drop"
    checkDrop drop list[i]!

private def readBanner (j : Json) : BannerProgress :=
  let f := j.getObjValD
  ⟨nat (f "kills"), nat (f "claimable"), flag (f "fresh")⟩

private def checkDust (actual : Array DustParticle) (expected : Json) : Except String Unit := do
  let list := arr expected
  check "number of dust spawns" actual.size list.size
  for i in [:list.size] do
    let some n := actual[i]? | throw "expected dust"
    let f := list[i]!.getObjValD
    check "dust type and alpha" (n.request.typeId, n.request.alpha) (nat (f "type"), int (f "alpha"))
    check "dust positions" (bits n.position) (bits (vec (f "position")))
    check "dust velocities" (bits n.velocity) (bits (vec (f "velocity")))
    check "dust scale" n.scale.toBits (f32 (f "scale")).toBits

private def pool (visible : Bool) : DustPool :=
  { capacity := 6000
    viewport := some ⟨if visible then ⟨1750, 1980⟩ else ⟨10, 40⟩, 1120, 704⟩ }

private def lootCase (row : Json) : Except String Unit := do
  let f := row.getObjValD
  let n := readEnemy (f "before")
  let env : OriginalCombat.Loot.Context :=
    { grid := some grid, needsLife := flag (f "lowLife"), needsMana := flag (f "lowMana") }
  let rng := UnifiedRandom.seed (int (f "seed"))
  let loot := OriginalAngryBones.dropLoot env n rng
  let trace := (f "trace").getObjValD
  checkRand "loot entry" rng (trace "before")
  checkDrops loot.drops (f "drops")
  checkRand "loot exit" loot.random (trace "after")
  let banner := readBanner (f "beforeBanner")
  check "full death tally" (if flag (f "fullDeath") then banner.recordKill else banner)
    (readBanner (f "afterBanner"))

private def strikeCase (row : Json) : Except String Unit := do
  let f := row.getObjValD
  let enemy := readEnemy (f "before")
  let rng := UnifiedRandom.seed (int (f "seed"))
  let direction := int (f "direction")
  let (hit, dealt, rng) := OriginalStarterMelee.strikeNpc enemy.toCombatNpc (int (f "damage")) (f32 (f "force"))
    direction (flag (f "crit")) rng
  check "StrikeNPC result" dealt (int (f "dealt"))
  let enemy := enemy.applyHit hit
  checkNpc "strike" enemy (readEnemy (f "after"))
  let effects := OriginalAngryBones.hitEffects (pool (flag (f "visible"))) 5 direction dealt hit rng
  checkDust effects.dust (f "dust")
  let trace := (f "strike").getObjValD
  if hit.life ≤ 0 then
    let loot := OriginalAngryBones.dropLoot { grid := some grid, needsLife := true, needsMana := true }
      enemy effects.random
    checkDrops loot.drops (f "drops")
    checkRand "lethal strike exit" loot.random (trace "after")
    check "kill tally" (({} : BannerProgress).recordKill) (readBanner (f "banner"))
  else
    checkRand "strike exit" effects.random (trace "after")
    let world : OriginalGreenSlime.World :=
      { grid, worldSurface := 115, rockLayer := 170, screenWidth := 1120, screenHeight := 704, dayTime := true }
    let player : OriginalGreenSlime.Player := { index := 0, position := ⟨2188, 2374⟩ }
    let (table, cursor) := effects.random.state
    let result ← OriginalAngryBones.update world #[player] ⟨table, cursor⟩ enemy
    checkNpc "post-hit update" result.enemy (readEnemy (f "afterUpdate"))
    let updateTrace := (f "update").getObjValD
    let (nativeTable, nativeCursor) := readRng (updateTrace "after")
    check "post-hit UpdateNPC RNG cursor" result.rng.inext nativeCursor
    unless result.rng.table == nativeTable do throw "post-hit UpdateNPC RNG seed table differs"

private def contactCase (row : Json) : Except String Unit := do
  let f := row.getObjValD
  let a := (f "before").getObjValD
  let b := (f "after").getObjValD
  let enemy := readEnemy (f "npc")
  let body : OriginalPlayerCollision.Body :=
    { position := vec (a "position"), velocity := vec (a "velocity"), fallStart := int (a "fallStart") }
  let health : Health :=
    { statLife := int (a "life"), immune := flag (a "immune"), immuneTime := int (a "time")
      lifeRegenTime := f32 (a "lifeRegenTime") }
  let rng := UnifiedRandom.seed (int (f "seed"))
  let trace := (f "trace").getObjValD
  let result := OriginalAngryBones.contact enemy body health (int (a "defense")) (pool (flag (f "visible"))) rng
  let (body, health, changeRng) := match result with
    | some result => (result.body, result.health, result.effects.random)
    | none => (body, health, rng)
  check "player contact life and immunity" (health.statLife, health.immune, health.immuneTime)
    (int (b "life"), flag (b "immune"), int (b "time"))
  check "player contact movement" (bits body.velocity, body.fallStart)
    (bits (vec (b "velocity")), int (b "fallStart"))
  check "player contact recovery" health.lifeRegenTime.toBits (f32 (b "lifeRegenTime")).toBits
  checkDust (result.elim #[] (·.effects.dust)) (f "dust")
  checkRand "player contact RNG" changeRng (trace "after")

private def bannerCase (row : Json) : Except String Unit := do
  let before := row.getObjValD "before"
  let after := row.getObjValD "after"
  check "shared banner" (nat (before.getObjValD "id")) OriginalAngryBones.bannerId
  check "claimable after one death" (readBanner before).recordKill (readBanner after)
  let trace := (row.getObjValD "trace").getObjValD
  check "banner changes no RNG" (readRng (trace "before")) (readRng (trace "after"))

private def replay (mode path : String) : IO Unit := do
  let j ← IO.ofExcept ((Json.parse (← IO.FS.readFile path)).mapError IO.userError)
  let rows := arr (j.getObjValD "result")
  if rows.isEmpty then throw (IO.userError s!"empty capture {path}")
  let test ← match mode with
    | "loot" => pure lootCase
    | "strike" => pure strikeCase
    | "contact" => pure contactCase
    | "banner" => pure bannerCase
    | _ => throw (IO.userError s!"unknown capture mode {mode}")
  for i in [:rows.size] do
    let r := rows[i]!
    if let .error reason := test r then
      throw (IO.userError s!"{mode} case {i}, netID {int (r.getObjValD "netId")}, seed {int (r.getObjValD "seed")}: {reason}")
  IO.println s!"PASS {mode} {rows.size} native cases"

def main (args : List String) : IO Unit := do
  let mut remaining := args
  while let mode :: path :: rest := remaining do
    replay mode path
    remaining := rest
  unless remaining.isEmpty do throw (IO.userError "expected mode/file pairs")
