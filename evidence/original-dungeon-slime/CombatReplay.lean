import Lean.Data.Json
import Lean4Terria.OriginalDungeonSlime
import Lean4Terria.OriginalTileRules

/-! Replays the desktop original combat captures for NPC 71 (`CombatProbe.cs`). -/

open Lean Lean4Terria
open OriginalGreenSlime (Slime)
open OriginalAngryBones (BannerProgress)
open OriginalCollision (Vector Grid single)
open OriginalForestGuideArrow (DustPool DustParticle)
open OriginalPlayerLiquidHealth (Health)

private def arr (j : Json) : Array Json := j.getArr?.toOption.getD #[]
private def int (j : Json) : Int := j.getInt?.toOption.getD 0
private def nat (j : Json) : Nat := (int j).toNat
private def flag (j : Json) : Bool := j.getBool?.toOption.getD false
private def str (j : Json) : String := j.getStr?.toOption.getD ""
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

private def rgba (j : Json) : OriginalGreenSlime.Color :=
  let a := arr j
  ⟨nat a[0]!, nat a[1]!, nat a[2]!, nat a[3]!⟩

private def readSlime (j : Json) : Slime :=
  let f := j.getObjValD
  let ai := (arr (f "ai")).map f32
  { active := flag (f "active"), position := vec (f "position"), velocity := vec (f "velocity")
    oldPosition := vec (f "oldPosition"), oldVelocity := vec (f "oldVelocity")
    width := nat (f "width"), height := nat (f "height")
    direction := int (f "direction"), directionY := int (f "directionY")
    oldDirection := int (f "oldDirection"), oldDirectionY := int (f "oldDirectionY")
    spriteDirection := int (f "spriteDirection"), target := int (f "target"), oldTarget := int (f "oldTarget")
    targetRect := rect (f "targetRect"), aiAction := int (f "aiAction")
    ai0 := ai[0]!, ai1 := ai[1]!, ai2 := ai[2]!, ai3 := ai[3]!
    life := int (f "life"), lifeMax := int (f "lifeMax"), damage := int (f "damage"), defense := int (f "defense")
    defDamage := int (f "defDamage"), defDefense := int (f "defDefense")
    collideX := flag (f "collideX"), collideY := flag (f "collideY"), wet := flag (f "wet")
    justHit := flag (f "justHit"), netUpdate := flag (f "netUpdate")
    gfxOffY := f32 (f "gfxOffY"), stepSpeed := f32 (f "stepSpeed"), rotation := f32 (f "rotation")
    knockBackResist := f32 (f "knockBackResist"), value := f32 (f "value"), scale := f32 (f "scale")
    npcSlots := f32 (f "npcSlots"), timeLeft := int (f "timeLeft"), soundDelay := int (f "soundDelay")
    despawnEncouraged := flag (f "despawnEncouraged"), stairFall := flag (f "stairFall")
    alpha := nat (f "alpha"), color := rgba (f "color")
    immune := (Array.replicate 256 0).set! 0 (int (f "immune"))
    -- The original pixel `frame.Y` (0 or 34), the same unit `FindFrame` keeps in production.
    playerInteraction := flag (f "playerInteraction"), frameY := (rect (f "frame")).2.1
    frameCounter := (f32 (f "frameCounter")).toFloat }

private def checkSlime (label : String) (a b : Slime) : Except String Unit := do
  check (label ++ " hp and flags") (a.life, a.active, a.justHit, a.netUpdate) (b.life, b.active, b.justHit, b.netUpdate)
  check (label ++ " position") (bits a.position) (bits b.position)
  check (label ++ " velocity") (bits a.velocity) (bits b.velocity)
  check (label ++ " old position/velocity") (bits a.oldPosition, bits a.oldVelocity) (bits b.oldPosition, bits b.oldVelocity)
  check (label ++ " AI") (a.ai0.toBits, a.ai1.toBits, a.ai2.toBits, a.ai3.toBits)
    (b.ai0.toBits, b.ai1.toBits, b.ai2.toBits, b.ai3.toBits)
  check (label ++ " tracking") (a.target, a.oldTarget, a.targetRect, a.direction, a.directionY,
    a.oldDirection, a.oldDirectionY, a.spriteDirection, a.aiAction)
    (b.target, b.oldTarget, b.targetRect, b.direction, b.directionY, b.oldDirection, b.oldDirectionY,
     b.spriteDirection, b.aiAction)
  check (label ++ " credit and immunity") (a.playerInteraction, a.immune[0]!) (b.playerInteraction, b.immune[0]!)
  check (label ++ " frame and activity") (a.frameY, a.frameCounter.toFloat32.toBits, a.timeLeft, a.despawnEncouraged)
    (b.frameY, b.frameCounter.toFloat32.toBits, b.timeLeft, b.despawnEncouraged)
  check (label ++ " terrain contacts") (a.collideX, a.collideY, a.stairFall, a.gfxOffY.toBits, a.stepSpeed.toBits)
    (b.collideX, b.collideY, b.stairFall, b.gfxOffY.toBits, b.stepSpeed.toBits)

private def readRng (j : Json) : Array Int32 × Nat :=
  ((arr (j.getObjValD "table")).map (Int32.ofInt ∘ int), nat (j.getObjValD "index"))

private def checkRand (label : String) (rng : UnifiedRandom) (j : Json) : Except String Unit := do
  let (table, cursor) := rng.state
  let (originalTable, originalCursor) := readRng j
  check (label ++ " RNG cursor") cursor originalCursor
  unless table == originalTable do throw (label ++ " RNG table differs")

/-- The probe's synthetic dungeon: pink brick (44) from row 151 down, walls 96, 360 x 600. -/
private def grid : Grid :=
  { width := 360, height := 600
    tileAt := fun _ y => if y ≥ 151 then { id := some 44, wall := 96 } else { wall := 96 }
    rules := OriginalTileRules.collision }

private def checkDrops (actual : Array OriginalItems.Drop) (expected : Json) : Except String Unit := do
  let list := arr expected
  check "number of drops" actual.size list.size
  for i in [:list.size] do
    let some d := actual[i]? | throw "expected drop"
    let f := list[i]!.getObjValD
    check s!"drop {i} item, count and prefix" (d.stack.item.toNat, d.stack.count, d.stack.prefixId.toNat)
      (nat (f "type"), nat (f "count"), nat (f "prefix"))
    check s!"drop {i} position" (bits d.position) (bits (vec (f "position")))
    check s!"drop {i} velocity" (bits d.velocity) (bits (vec (f "velocity")))

private def readBanner (j : Json) : BannerProgress :=
  let f := j.getObjValD
  ⟨nat (f "kills"), nat (f "claimable"), flag (f "fresh")⟩

private def checkDust (actual : Array DustParticle) (expected : Json) : Except String Unit := do
  let list := arr expected
  check "number of dust spawns" actual.size list.size
  for i in [:list.size] do
    let some n := actual[i]? | throw "expected dust"
    let f := list[i]!.getObjValD
    check s!"dust {i} slot, type, alpha and colour" (n.slot, n.request.typeId, n.request.alpha, n.request.color)
      (nat (f "slot"), nat (f "type"), int (f "alpha"), (rgba (f "color")).rgba)
    check s!"dust {i} position" (bits n.position) (bits (vec (f "position")))
    check s!"dust {i} velocity" (bits n.velocity) (bits (vec (f "velocity")))
    check s!"dust {i} scale and frame" (n.scale.toBits, n.frame.x, n.frame.y)
      ((f32 (f "scale")).toBits, int (arr (f "frame"))[0]!, int (arr (f "frame"))[1]!)

private def pool (visible : Bool) : DustPool :=
  { capacity := 6000, viewport := some ⟨if visible then ⟨1750, 1980⟩ else ⟨10, 40⟩, 1120, 704⟩ }

private def lootWorld (variant : String) : OriginalDungeonSlime.LootWorld :=
  { client := variant == "client"
    getGoodWorld := variant.startsWith "worthy"
    worldSurface := if variant == "lowSurfacePreSkeletron" then 40 else 115
    downedBoss3 := !(variant == "preSkeletron" || variant.endsWith "PreSkeletron") }

/-- Hardmode adds souls, biome-key and coin-value rules outside the Classic port. -/
private def lootCase (row : Json) : Except String Unit := do
  let f := row.getObjValD
  let variant := str (f "variant")
  if variant == "hardmode" then
    check "Hardmode still drops the key" ((arr (f "drops")).any fun d => nat (d.getObjValD "type") == 327) true
    return
  let n := readSlime (f "before")
  let env : OriginalCombat.Loot.Context :=
    { grid := some grid, needsLife := flag (f "lowLife"), needsMana := flag (f "lowMana") }
  let rng := UnifiedRandom.seed (int (f "seed"))
  let trace := (f "trace").getObjValD
  checkRand "loot entry" rng (trace "before")
  let loot := OriginalDungeonSlime.dropLoot env n rng (lootWorld variant)
  checkDrops loot.drops (f "drops")
  checkRand "loot exit" loot.random (trace "after")
  let credited := variant == "kill"
  check "kill tally" (OriginalDungeonSlime.recordBannerKill credited (readBanner (f "beforeBanner")))
    (readBanner (f "afterBanner"))

private def strikeCase (row : Json) : Except String Unit := do
  let f := row.getObjValD
  let n := readSlime (f "before")
  let rng := UnifiedRandom.seed (int (f "seed"))
  let direction := int (f "direction")
  let (hit, dealt, rng) := OriginalStarterMelee.strikeNpc (OriginalDungeonSlime.toCombatNpc n) (int (f "damage"))
    (f32 (f "force")) direction (flag (f "crit")) rng
  check "StrikeNPC result" dealt (int (f "dealt"))
  let after := OriginalDungeonSlime.applyHit n hit 0 true
  checkSlime "strike" after (readSlime (f "after"))
  let effects := OriginalDungeonSlime.hitEffects n (pool (flag (f "visible"))) direction dealt hit rng
  checkDust effects.dust (f "dust")
  let trace := (f "strike").getObjValD
  if hit.life ≤ 0 then
    let loot := OriginalDungeonSlime.dropLoot { grid := some grid, needsLife := true, needsMana := true }
      after effects.random
    checkDrops loot.drops (f "drops")
    checkRand "lethal strike exit" loot.random (trace "after")
  else
    checkRand "strike exit" effects.random (trace "after")
    let world : OriginalGreenSlime.World :=
      { OriginalDungeonSlime.desktopWorld grid 115 170 with screenWidth := 1120, screenHeight := 704 }
    let player : OriginalGreenSlime.Player := { index := 0, position := ⟨2188, 2374⟩ }
    let (table, index) := effects.random.state
    let step := OriginalDungeonSlime.update world #[player] ⟨table, index⟩ after
    if let some why := step.unsupported then throw why
    checkSlime "post-hit update" step.slime (readSlime (f "afterUpdate"))
    let (t, i) := readRng ((f "update").getObjValD "after")
    check "post-hit update RNG" (step.rng.table, step.rng.inext) (t, i)

private def contactCase (row : Json) : Except String Unit := do
  let f := row.getObjValD
  let a := (f "before").getObjValD
  let b := (f "after").getObjValD
  let n := readSlime (f "beforeNpc")
  let body : OriginalPlayerCollision.Body :=
    { position := vec (a "position"), velocity := vec (a "velocity"), fallStart := int (a "fallStart") }
  let health : Health :=
    { statLife := int (a "life"), immune := flag (a "immune"), immuneTime := int (a "time")
      lifeRegenTime := f32 (a "lifeRegenTime") }
  let trace := (f "trace").getObjValD
  let (table, index) := readRng (trace "before")
  let rng : UnifiedRandom := ⟨table, index⟩
  let result := OriginalDungeonSlime.contact n body health (int (a "defense")) (pool (flag (f "visible"))) rng
  let (body, health, rng) := match result with
    | some r => (r.body, r.health, r.effects.random)
    | none => (body, health, rng)
  check "contact life and immunity" (health.statLife, health.immune, health.immuneTime)
    (int (b "life"), flag (b "immune"), int (b "time"))
  check "contact knockback and fall start" (bits body.velocity, body.fallStart)
    (bits (vec (b "velocity")), int (b "fallStart"))
  check "contact regeneration timer" health.lifeRegenTime.toBits (f32 (b "lifeRegenTime")).toBits
  let dust := result.elim #[] (·.effects.dust)
  check "contact blood dust count" dust.size (arr (f "dust")).size
  checkRand "contact RNG" rng (trace "after")
  check "slime unchanged by contact" (f "beforeNpc").compress (f "afterNpc").compress

private def bannerCase (row : Json) : Except String Unit := do
  let before := row.getObjValD "before"
  check "banner id" (nat (before.getObjValD "id")) OriginalDungeonSlime.bannerId
  -- `CountKillForBannersAndDropThem` itself counts every call; `NPCLoot` calls it only after
  -- `GetWereThereAnyInteractions()` (checked by the loot cases).
  check "kill tally" (OriginalDungeonSlime.recordBannerKill true (readBanner before))
    (readBanner (row.getObjValD "after"))
  let trace := (row.getObjValD "trace").getObjValD
  check "banner tally draws nothing" (readRng (trace "before")) (readRng (trace "after"))

private def drawCase (row : Json) : Except String Unit := do
  let f := row.getObjValD
  let n := readSlime (f "before")
  let draws := arr (f "draws")
  let some key := draws.find? (fun d => (arr (d.getObjValD "texture")).map int == #[14, 24])
    | throw "no Item_327 draw"
  check "key drawn before the body" (arr ((draws[0]!).getObjValD "texture") |>.map int) #[14, 24]
  let k := key.getObjValD
  let s := OriginalDungeonSlime.keySprite n (vec (f "screen"))
  check "key position" (bits s.position) (bits (vec (k "position")))
  check "key source" s.source (rect (k "source"))
  check "key origin, rotation and scale" (bits s.origin, s.rotation.toBits, s.scale.toBits)
    (bits (vec (k "origin")), (f32 (k "rotation")).toBits, (f32 (k "scale")).toBits)
  check "key uses the lit colour" (rgba (k "rgba")).rgba (rgba (f "light")).rgba
  let body := (draws[1]!).getObjValD
  let b := OriginalDungeonSlime.bodySprite n (vec (f "screen")) (rgba (f "light"))
  check "body source" b.source (rect (body "source"))
  check "body position" (bits b.position) (bits (vec (body "position")))
  check "body origin, rotation, scale and flip" (bits b.origin, b.rotation.toBits, b.scale.toBits, b.flip)
    (bits (vec (body "origin")), (f32 (body "rotation")).toBits, (f32 (body "scale")).toBits, nat (body "effects") == 1)
  check "body colour (NPC.GetAlpha)" b.color.rgba (rgba (body "rgba")).rgba

/-- Real desktop `UpdateNPC` → `FindFrame` → `DrawNPCDirect` for 160 ticks on the probe floor.
Lean starts from `spawn` and carries its own state; frame.Y is compared in pixels and the body
source rectangle must come straight from it. The old row×34 formula is kept as a negative control
and must disagree with the original on every 34-pixel frame. -/
private def animateCase (row : Json) : Except String Unit := do
  let f := row.getObjValD
  let world : OriginalGreenSlime.World :=
    { OriginalDungeonSlime.desktopWorld grid 115 170 with screenWidth := 1120, screenHeight := 704 }
  let player : OriginalGreenSlime.Player := { index := 0, position := ⟨2120, single (151 * 16 - 42)⟩ }
  let mut n := OriginalDungeonSlime.spawn 2199 (151 * 16)
  checkSlime "animation start" n { readSlime (f "start") with playerInteraction := false }
  let mut rng := OriginalGreenSlime.Rng.seed 4242
  let mut seen : Array Int := #[]
  let mut controlMisses := 0
  for frame in arr (f "frames") do
    let g := frame.getObjValD
    let tick := int (g "tick")
    check s!"tick {tick} draws no Main.rand" (arr (g "samples")).size 0
    let step := OriginalDungeonSlime.update world #[player] rng n
    if let some why := step.unsupported then throw why
    n := step.slime
    rng := step.rng
    checkSlime s!"tick {tick}" n (readSlime (g "after"))
    unless seen.contains n.frameY do seen := seen.push n.frameY
    let draws := arr (g "draws")
    check s!"tick {tick} draw count" draws.size 2
    let key := (draws[0]!).getObjValD
    let body := (draws[1]!).getObjValD
    let k := OriginalDungeonSlime.keySprite n (vec (f "screen"))
    check s!"tick {tick} key position, rotation" (bits k.position, k.rotation.toBits)
      (bits (vec (key "position")), (f32 (key "rotation")).toBits)
    let b := OriginalDungeonSlime.bodySprite n (vec (f "screen")) (rgba (f "light"))
    check s!"tick {tick} body source" b.source (rect (body "source"))
    check s!"tick {tick} body position" (bits b.position) (bits (vec (body "position")))
    check s!"tick {tick} body colour and flip" (b.color.rgba, b.flip) ((rgba (body "rgba")).rgba, nat (body "effects") == 1)
    let oldSource := (0, n.frameY * 34, 44, 34)
    if n.frameY == 34 then
      if oldSource == rect (body "source") then throw s!"tick {tick}: old row×34 control unexpectedly matched"
      controlMisses := controlMisses + 1
  check "animation used both frames" (seen.qsort (· < ·)) #[0, 34]
  if controlMisses == 0 then throw "negative control never exercised"

private def rulesCase (row : Json) : Except String Unit := do
  let f := row.getObjValD
  let d := (f "defaults").getObjValD
  let n := OriginalDungeonSlime.spawn 2199 (151 * 16)
  check "defaults size, life, damage, defense" (n.width, n.height, n.life, n.lifeMax, n.damage, n.defense,
    n.defDamage, n.defDefense, n.alpha, n.timeLeft)
    (nat (d "width"), nat (d "height"), int (d "life"), int (d "lifeMax"), int (d "damage"), int (d "defense"),
     int (d "defDamage"), int (d "defDefense"), nat (d "alpha"), int (d "timeLeft"))
  check "defaults floats" (n.value.toBits, n.knockBackResist.toBits, n.scale.toBits, n.npcSlots.toBits)
    ((f32 (d "value")).toBits, (f32 (d "knockBackResist")).toBits, (f32 (d "scale")).toBits, (f32 (d "npcSlots")).toBits)
  check "defaults colour, position" (n.color.rgba, bits n.position) ((rgba (d "color")).rgba, bits (vec (d "position")))
  check "type 71 sets" (flag (f "slimeCanContainItems"), flag (f "noEarlymodeLootWhenSpawnedFromStatue"),
    nat (f "statueSpawnedDropRarity"), flag (f "excludedFromDeathTally"), nat (f "frameCount"))
    (false, false, 0xBF800000, false, OriginalDungeonSlime.frameCount.toNat)
  check "banner" (nat (f "id"), nat (f "item"), nat (f "threshold"))
    (OriginalDungeonSlime.bannerId, OriginalDungeonSlime.bannerItem.toNat, OriginalAngryBones.killsPerBanner)
  let specific := arr (f "specific")
  check "type rule is CommonDrop(327, 1/1)" (specific.map fun r =>
      let g := (r.getObjValD "fields").getObjValD
      (str (r.getObjValD "name"), nat (g "itemId"), nat (g "chanceDenominator"), nat (g "chanceNumerator"),
       nat (g "amountDroppedMinimum"), nat (g "amountDroppedMaximum")))
    #[("CommonDrop", 327, 1, 1, 1, 1)]

private def replay (mode path : String) : IO Unit := do
  let j ← IO.ofExcept ((Json.parse (← IO.FS.readFile path)).mapError IO.userError)
  let rows := arr (j.getObjValD "result")
  if rows.isEmpty then throw (IO.userError s!"empty capture {path}")
  let test ← match mode with
    | "rules" => pure rulesCase
    | "loot" => pure lootCase
    | "strike" => pure strikeCase
    | "contact" => pure contactCase
    | "banner" => pure bannerCase
    | "draw" => pure drawCase
    | "animate" => pure animateCase
    | _ => throw (IO.userError s!"unknown capture mode {mode}")
  for i in [:rows.size] do
    if let .error reason := test rows[i]! then
      throw (IO.userError s!"{mode} case {i}: {reason}")
  IO.println s!"PASS {mode} {rows.size} native cases"

def main (args : List String) : IO Unit := do
  let mut remaining := args
  while let mode :: path :: rest := remaining do
    replay mode path
    remaining := rest
  unless remaining.isEmpty do throw (IO.userError "expected mode/file pairs")
