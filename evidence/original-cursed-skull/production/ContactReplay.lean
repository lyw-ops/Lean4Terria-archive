import Lean.Data.Json
import Lean4Terria.OriginalCursedSkull
import Lean4Terria.OriginalDarkCasterEffects
import Lean4Terria.OriginalCombat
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
  check (label ++ " credit and immunity") (a.playerInteraction, a.immune[0]!)
    (b.playerInteraction, b.immune[0]!)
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
    check "dust gravity" n.noGravity (flag (f "noGravity"))
    check "dust light flag" (n.request.typeId != 5) (flag (f "noLight"))

private def pool (visible : Bool) : DustPool :=
  { capacity := 6000
    viewport := some ⟨if visible then ⟨1750, 1980⟩ else ⟨10, 40⟩, 1120, 704⟩ }

private def lootCase (row : Json) : Except String Unit := do
  let f := row.getObjValD
  let enemy := readEnemy (f "before")
  let env : OriginalCombat.Loot.Context :=
    { grid := some grid, needsLife := flag (f "lowLife"), needsMana := flag (f "lowMana") }
  let rng := UnifiedRandom.seed (int (f "seed"))
  let trace := (f "trace").getObjValD
  checkRand "loot entry" rng (trace "before")
  let loot := OriginalCursedSkull.dropLoot env enemy rng
  checkDrops loot.drops (f "drops")
  checkRand "loot exit" loot.random (trace "after")
  let banner := readBanner (f "beforeBanner")
  check "full death tally" (enemy.recordBannerKill (flag (f "fullDeath")) banner)
    (readBanner (f "afterBanner"))

private def strikeCase (row : Json) : Except String Unit := do
  let f := row.getObjValD
  let enemy := readEnemy (f "before")
  let rng := UnifiedRandom.seed (int (f "seed"))
  let direction := int (f "direction")
  let (hit, dealt, rng) := OriginalStarterMelee.strikeNpc enemy.toCombatNpc (int (f "damage"))
    (f32 (f "force")) direction (flag (f "crit")) rng
  check "StrikeNPC result" dealt (int (f "dealt"))
  let player : OriginalGreenSlime.Player := { index := 0, position := ⟨2188, 2374⟩ }
  let after := enemy.applyStrike hit
  checkNpc "strike" after (readEnemy (f "after"))
  let effects := OriginalCursedSkull.hitEffects (pool (flag (f "visible"))) dealt hit rng
  checkDust effects.dust (f "dust")
  let trace := (f "strike").getObjValD
  if hit.life ≤ 0 then
    let loot := OriginalCursedSkull.dropLoot { grid := some grid, needsLife := true, needsMana := true }
      after effects.random
    checkDrops loot.drops (f "drops")
    checkRand "lethal strike exit" loot.random (trace "after")
    check "kill tally" (after.recordBannerKill true {}) (readBanner (f "banner"))
  else
    checkRand "strike exit" effects.random (trace "after")
    let world : OriginalGreenSlime.World :=
      { grid, worldSurface := 115, rockLayer := 170, screenWidth := 1120, screenHeight := 704, dayTime := true, frameHeight := 30 }
    let result ← OriginalCursedSkull.update world #[player] effects.random after
    checkNpc "post-hit update" result.enemy (readEnemy (f "afterUpdate"))
    checkRand "post-hit update" result.random ((f "update").getObjValD "after")

private def randomAt (j : Json) : UnifiedRandom :=
  let (table, index) := readRng j
  ⟨table, index⟩

private def contactCase (row : Json) : Except String Unit := do
  let f := row.getObjValD
  for impact in arr (f "impacts") do
    let i := impact.getObjValD
    let a := (i "before").getObjValD
    let b := (i "after").getObjValD
    let enemy := readEnemy (i "beforeNpc")
    let body : OriginalPlayerCollision.Body :=
      { position := vec (a "position"), velocity := vec (a "velocity"), fallStart := int (a "fallStart") }
    let health : Health :=
      { statLife := int (a "life"), immune := flag (a "immune"), immuneTime := int (a "time")
        lifeRegenTime := f32 (a "lifeRegenTime"), dead := flag (a "dead")
        buffType := (arr (a "buffType")).map nat, buffTime := (arr (a "buffTime")).map int }
    let trace := (i "trace").getObjValD
    let rng := randomAt (trace "before")
    let combat := ({ } : OriginalCombat.State).setActor 0 (.cursedSkull enemy)
    let view := some ({ position := if flag (f "visible") then ⟨1750,1980⟩ else ⟨10,40⟩, width := 1120, height := 704 } : OriginalForestGuideArrow.Viewport)
    let result := combat.contact body health rng (int (a "defense")) view (flag (f "immuneToCursed"))
    let (body, health, changeRng) := (result.body,result.health,result.random)
    check "player contact life and immunity" (health.statLife, health.immune, health.immuneTime)
      (int (b "life"), flag (b "immune"), int (b "time"))
    check "player contact movement" (bits body.velocity, body.fallStart)
      (bits (vec (b "velocity")), int (b "fallStart"))
    check "player contact recovery" health.lifeRegenTime.toBits (f32 (b "lifeRegenTime")).toBits
    check "player buff types" health.buffType ((arr (b "buffType")).map nat)
    check "player buff durations" health.buffTime ((arr (b "buffTime")).map int)
    checkDust result.dust (i "dust")
    checkRand "player contact RNG" changeRng (trace "after")
    check "NPC unmodified by player contact" (i "beforeNpc").compress (i "afterNpc").compress

private def bannerCase (row : Json) : Except String Unit := do
  let before := row.getObjValD "before"
  let after := row.getObjValD "after"
  let netId := int (row.getObjValD "netId")
  let some enemy := OriginalCursedSkull.spawn netId 2200 2416 | throw "unknown NPC"
  check "banner id" (nat (before.getObjValD "id")) OriginalCursedSkull.bannerId
  check "claimable after one death" (enemy.recordBannerKill true (readBanner before)) (readBanner after)
  let trace := (row.getObjValD "trace").getObjValD
  check "banner changes no RNG" (readRng (trace "before")) (readRng (trace "after"))

private def color (j : Json) : UInt32 :=
  let a := (arr j).map fun n => (nat n).toUInt32
  (a[0]! <<< 24) ||| (a[1]! <<< 16) ||| (a[2]! <<< 8) ||| a[3]!

private def drawCase (row : Json) : Except String Unit := do
  let f := row.getObjValD
  let enemy := readEnemy (f "before")
  let sprite := OriginalDarkCaster.npcSprite { kind := .caster, body := enemy.body }
    (vec (f "screen")) 28 30 0xffffffff
  let draws := arr (f "draws")
  check "native sprite count" draws.size 1
  let draw := draws[0]!.getObjValD
  check "sprite position" (bits sprite.position) (bits (vec (draw "position")))
  check "sprite origin" (bits sprite.origin) (bits (vec (draw "origin")))
  check "sprite source" (sprite.source.x, sprite.source.y, sprite.source.w, sprite.source.h) (rect (draw "source"))
  check "sprite color" sprite.rgba (color (draw "rgba"))
  check "sprite rotation and scale" (sprite.rotation.toBits, sprite.scale.toBits)
    ((f32 (draw "rotation")).toBits, (f32 (draw "scale")).toBits)
  check "sprite flip" sprite.flip (nat (draw "effects") == 1)
  check "four-tick frame progression" enemy.body.frameY ((int (f "frame") + 1) % 3)
  check "animation clock reset" enemy.body.frameCounter 0

private def replay (mode path : String) : IO Unit := do
  let j ← IO.ofExcept ((Json.parse (← IO.FS.readFile path)).mapError IO.userError)
  let rows := arr (j.getObjValD "result")
  if rows.isEmpty then throw (IO.userError s!"empty capture {path}")
  let test ← match mode with
    | "loot" => pure lootCase
    | "strike" => pure strikeCase
    | "contact" => pure contactCase
    | "banner" => pure bannerCase
    | "draw" => pure drawCase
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
