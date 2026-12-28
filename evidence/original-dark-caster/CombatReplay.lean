import Lean.Data.Json
import Lean4Terria.OriginalDarkCaster
import Lean4Terria.OriginalTileRules

open Lean Lean4Terria
open OriginalDarkCaster (Enemy Arena)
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
  { kind := if int (f "netID") == 32 then .caster else .waterSphere, body :=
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
  let loot := OriginalDarkCaster.dropLoot env enemy rng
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
  let after := enemy.applyStrike hit #[player]
  checkNpc "strike" after (readEnemy (f "after"))
  let effects := OriginalDarkCaster.hitEffects enemy (pool (flag (f "visible"))) 5 direction dealt hit rng
  checkDust effects.dust (f "dust")
  let trace := (f "strike").getObjValD
  if hit.life ≤ 0 then
    let loot := OriginalDarkCaster.dropLoot { grid := some grid, needsLife := true, needsMana := true }
      after effects.random
    checkDrops loot.drops (f "drops")
    checkRand "lethal strike exit" loot.random (trace "after")
    check "kill tally" (after.recordBannerKill true {}) (readBanner (f "banner"))
  else
    checkRand "strike exit" effects.random (trace "after")
    let world : Arena :=
      { grid, worldSurface := 115, rockLayer := 170, screenWidth := 1120, screenHeight := 704, dayTime := true }
    let result ← OriginalDarkCaster.update world #[player] effects.random after effects.pool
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
        lifeRegenTime := f32 (a "lifeRegenTime") }
    let trace := (i "trace").getObjValD
    let rng := randomAt (trace "before")
    let result := OriginalDarkCaster.contact enemy body health (int (a "defense")) (pool (flag (f "visible"))) rng
    let (body, health, changeRng) := match result with
      | some result => (result.body, result.health, result.effects.random)
      | none => (body, health, rng)
    check "player contact life and immunity" (health.statLife, health.immune, health.immuneTime)
      (int (b "life"), flag (b "immune"), int (b "time"))
    check "player contact movement" (bits body.velocity, body.fallStart)
      (bits (vec (b "velocity")), int (b "fallStart"))
    check "player contact recovery" health.lifeRegenTime.toBits (f32 (b "lifeRegenTime")).toBits
    checkDust (result.elim #[] (·.effects.dust)) (i "dust")
    checkRand "player contact RNG" changeRng (trace "after")
    check "NPC unmodified by player contact" (i "beforeNpc").compress (i "afterNpc").compress

private def bannerCase (row : Json) : Except String Unit := do
  let before := row.getObjValD "before"
  let after := row.getObjValD "after"
  let netId := int (row.getObjValD "netId")
  let some enemy := OriginalDarkCaster.spawn netId 2200 2416 | throw "unknown NPC"
  check "banner id" (nat (before.getObjValD "id")) OriginalDarkCaster.bannerId
  check "claimable after one death" (enemy.recordBannerKill true (readBanner before)) (readBanner after)
  let trace := (row.getObjValD "trace").getObjValD
  check "banner changes no RNG" (readRng (trace "before")) (readRng (trace "after"))

private def str (j : Json) : String := j.getStr?.toOption.getD ""

private def weaponCase (row : Json) : Except String Unit := do
  let f := row.getObjValD
  let enemy := readEnemy (f "before")
  let a := (f "before").getObjValD
  let nativeAfter := (f "after").getObjValD
  let npc := { enemy.toCombatNpc with dontTakeDamage := flag (a "dontTakeDamage") }
  check "clip-through NPC flag" npc.noTileCollide (flag (a "noTileCollide"))
  let gate := str (f "gate")
  let sword := str (f "weapon") == "sword"
  if gate == "wall" then check "native line was blocked" (flag (f "canSee")) false
  let env : OriginalCombat.Loot.Context := { grid := some grid, needsLife := true, needsMana := true }
  let nativeTrace := (f "trace").getObjValD
  let rng := randomAt (nativeTrace "before")
  if sword then
    let box := if gate == "miss" then { npc.rect with x := npc.rect.x + 100 } else npc.rect
    let owner : OriginalStarterMelee.Owner := { position := npc.position + ⟨-36, -14⟩ }
    let base := grid
    let map : Grid := { base with
      tileAt := fun x y =>
        if gate == "wall" && x == 136 && 145 ≤ y && y < 151 then { id := some 44, wall := 96 }
        else base.tileAt x y }
    let (_, npcs, hits, rng) := OriginalStarterMelee.meleeHitNpcs OriginalStarterMelee.woodenSword owner
      { itemAnimation := 18, itemAnimationMax := 20 } box #[npc] (some map) rng
      (fun _ hit rng =>
        let loot := OriginalDarkCaster.dropLoot env { enemy with body.position := hit.position } rng
        (loot.drops, loot.random))
      (fun _ _ dir hit =>
        let g := OriginalDarkCaster.hitEffects enemy (pool true) 5 dir hit.damage hit.npc hit.random
        (g.dust, g.random))
    check "wooden sword remaining health" npcs[0]!.life (int (nativeAfter "life"))
    check "wooden sword killed actor" (hits.any (·.strike.died)) (!flag (nativeAfter "active"))
    checkDust (hits.flatMap (·.dust)) (f "dust")
    checkDrops (hits.flatMap (·.drops)) (f "drops")
    checkRand "wooden sword exit" rng (nativeTrace "after")
  else
    -- Arrow combat belongs to Terraria Projectile.Damage. Check the native
    -- outcomes independently of the melee and stab preview implementations.
    let willHit := gate != "miss" && !npc.dontTakeDamage && gate != "target-immune-multi"
    check "native arrow killed actor" (!flag (nativeAfter "active")) willHit
    check "arrow death effect count" (arr (f "dust")).size (if willHit then 40 else 0)
    check "arrow produced no sphere loot" (arr (f "drops")).size 0
  check "weapon leaves banner tally at 49" (readBanner (f "banner")) ⟨49, 0, false⟩

private def survivalCases (rows : Array Json) : Except String Unit := do
  check "caster survival control and treatment count" rows.size 2
  let a := rows[0]!.getObjValD
  let b := rows[1]!.getObjValD
  check "caster survival control" (flag ((a "casterAfter").getObjValD "active")) true
  check "caster killed treatment" (flag ((b "casterAfter").getObjValD "active")) false
  check "both experimental arms start with same two children" (a "before").compress (b "before").compress
  check "parent death did not write to children" (b "before").compress (b "afterDeath").compress
  check "paired sphere flight after parent death" (a "frames").compress (b "frames").compress
  let world : Arena :=
    { grid, worldSurface := 115, rockLayer := 170, screenWidth := 1120, screenHeight := 704 }
  let player : OriginalGreenSlime.Player := { index := 0, position := ⟨2140, 2374⟩ }
  let frames := arr (b "frames")
  let mut prior := (arr (b "before")).map readEnemy
  let mut dustPool := pool true
  let mut stream := UnifiedRandom.seed 837
  for frame in frames do
    let trace := (frame.getObjValD "trace").getObjValD
    checkRand "sphere flight frame entry" stream (trace "before")
    let mut states := #[]
    for i in [:prior.size] do
      let some child := prior[i]? | throw "missing child state"
      let step ← OriginalDarkCaster.update world #[player] stream child dustPool
      checkNpc s!"surviving sphere {i}" step.enemy (readEnemy (arr (frame.getObjValD "nodes"))[i]!)
      stream := step.random
      dustPool := step.dustPool
      states := states.push step.enemy
    checkRand "sphere flight frame exit" stream (trace "after")
    prior := states

private def replay (mode path : String) : IO Unit := do
  let j ← IO.ofExcept ((Json.parse (← IO.FS.readFile path)).mapError IO.userError)
  let rows := arr (j.getObjValD "result")
  if rows.isEmpty then throw (IO.userError s!"empty capture {path}")
  if mode == "survival" then
    IO.ofExcept ((survivalCases rows).mapError IO.userError)
    IO.println "PASS survival 2 native traces, 16 sequential sphere updates after caster death"
    return
  let test ← match mode with
    | "loot" => pure lootCase
    | "strike" => pure strikeCase
    | "contact" => pure contactCase
    | "banner" => pure bannerCase
    | "weapons" => pure weaponCase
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
