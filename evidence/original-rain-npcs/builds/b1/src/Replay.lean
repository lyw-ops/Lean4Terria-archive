import Lean.Data.Json
import Lean4Terria.OriginalRainNpcs
import Lean4Terria.OriginalForestSpawn

/-! Replay of the private Mono capture (`RainProbe.cs`) against `Lean4Terria.OriginalRainNpcs`. -/

open Lean Lean4Terria
open OriginalGreenSlime (Rng Slime)
open OriginalRainNpcs (Npc Kind)
open OriginalCollision (Vector Grid single)

private def arr (j : Json) : Array Json := j.getArr?.toOption.getD #[]
private def int (j : Json) : Int := j.getInt?.toOption.getD 0
private def nat (j : Json) : Nat := (int j).toNat
private def flag (j : Json) : Bool := j.getBool?.toOption.getD (int j != 0)
private def str (j : Json) : String := j.getStr?.toOption.getD ""
private def f32 (j : Json) : Float32 := Float32.ofBits (nat j).toUInt32
private def vec (j : Json) : Vector := let a := arr j; ⟨f32 a[0]!, f32 a[1]!⟩

private def readRng (j : Json) : Rng :=
  ⟨(arr (j.getObjValD "table")).map (Int32.ofInt ∘ int), nat (j.getObjValD "index")⟩

private def kindOf : Int → Kind
  | 224 => .flyingFish
  | 225 => .umbrellaSlime
  | _ => .rainZombie

def readNpc (j : Json) : Npc :=
  let f := j.getObjValD
  let ai := arr (f "ai")
  let frame := arr (f "frame")
  { kind := kindOf (int (f "type")), netId := int (f "netID"), noGravity := flag (f "noGravity")
    body :=
      { active := flag (f "active"), position := vec (f "position"), velocity := vec (f "velocity")
        oldPosition := vec (f "oldPosition"), oldVelocity := vec (f "oldVelocity")
        width := nat (f "width"), height := nat (f "height")
        direction := int (f "direction"), directionY := int (f "directionY")
        oldDirection := int (f "oldDirection"), oldDirectionY := int (f "oldDirectionY")
        spriteDirection := int (f "spriteDirection"), target := int (f "target"), oldTarget := int (f "oldTarget")
        ai0 := f32 ai[0]!, ai1 := f32 ai[1]!, ai2 := f32 ai[2]!, ai3 := f32 ai[3]!
        collideX := flag (f "collideX"), collideY := flag (f "collideY"), wet := flag (f "wet")
        life := int (f "life"), lifeMax := int (f "lifeMax"), damage := int (f "damage")
        defDamage := int (f "defDamage"), defense := int (f "defense"), defDefense := int (f "defDefense")
        color := let a := arr (f "color"); ⟨nat a[0]!, nat a[1]!, nat a[2]!, nat a[3]!⟩
        value := f32 (f "value"), knockBackResist := f32 (f "knockBackResist"), alpha := nat (f "alpha")
        npcSlots := f32 (f "npcSlots"), scale := f32 (f "scale"), netId := int (f "netID")
        playerInteraction := flag (f "playerInteraction0")
        immune := (Array.replicate 256 0).set! 0 (int (f "immune0"))
        timeLeft := int (f "timeLeft"), rotation := f32 (f "rotation"), gfxOffY := f32 (f "gfxOffY")
        stepSpeed := f32 (f "stepSpeed"), stairFall := flag (f "stairFall")
        soundDelay := int (f "soundDelay"), aiAction := int (f "aiAction")
        justHit := flag (f "justHit"), netUpdate := flag (f "netUpdate")
        despawnEncouraged := flag (f "despawnEncouraged")
        frameY := int frame[1]!, frameCounter := Float.ofBits (nat (f "frameCounter")).toUInt64 } }

private def expect [BEq α] [Repr α] (field : String) (actual expected : α) : Except String Unit := do
  unless actual == expected do throw s!"{field}: Lean {repr actual}; original {repr expected}"

private def bits (v : Vector) : UInt32 × UInt32 := (v.x.toBits, v.y.toBits)

/-- Every field the snapshot carries; `frame` width/height come from `frameSize`. -/
def compare (actual expected : Npc) (fields : Nat := 0) : Except String Nat := do
  let a := actual.body
  let b := expected.body
  expect "netID" actual.netId expected.netId
  expect "active" a.active b.active
  expect "position" (bits a.position) (bits b.position)
  expect "velocity" (bits a.velocity) (bits b.velocity)
  expect "oldPosition" (bits a.oldPosition) (bits b.oldPosition)
  expect "oldVelocity" (bits a.oldVelocity) (bits b.oldVelocity)
  expect "size" (a.width, a.height) (b.width, b.height)
  expect "directions" (a.direction, a.directionY, a.spriteDirection, a.oldDirection, a.oldDirectionY)
    (b.direction, b.directionY, b.spriteDirection, b.oldDirection, b.oldDirectionY)
  expect "target" (a.target, a.oldTarget) (b.target, b.oldTarget)
  expect "ai" (a.ai0.toBits, a.ai1.toBits, a.ai2.toBits, a.ai3.toBits) (b.ai0.toBits, b.ai1.toBits, b.ai2.toBits, b.ai3.toBits)
  expect "collide/stairFall/noGravity" (a.collideX, a.collideY, a.stairFall, actual.noGravity, a.wet)
    (b.collideX, b.collideY, b.stairFall, expected.noGravity, b.wet)
  expect "life" (a.life, a.lifeMax) (b.life, b.lifeMax)
  expect "stats" (a.damage, a.defDamage, a.defense, a.defDefense) (b.damage, b.defDamage, b.defense, b.defDefense)
  expect "defaults bits" (a.value.toBits, a.knockBackResist.toBits, a.npcSlots.toBits, a.scale.toBits, a.alpha)
    (b.value.toBits, b.knockBackResist.toBits, b.npcSlots.toBits, b.scale.toBits, b.alpha)
  expect "color" (a.color.r, a.color.g, a.color.b, a.color.a) (b.color.r, b.color.g, b.color.b, b.color.a)
  expect "immune0/playerInteraction" (a.immune[0]!, a.playerInteraction) (b.immune[0]!, b.playerInteraction)
  expect "timeLeft/despawn" (a.timeLeft, a.despawnEncouraged) (b.timeLeft, b.despawnEncouraged)
  expect "rotation/gfxOffY/stepSpeed" (a.rotation.toBits, a.gfxOffY.toBits, a.stepSpeed.toBits)
    (b.rotation.toBits, b.gfxOffY.toBits, b.stepSpeed.toBits)
  expect "frame" (a.frameY, a.frameCounter.toBits) (b.frameY, b.frameCounter.toBits)
  expect "flags" (a.soundDelay, a.aiAction, a.justHit, a.netUpdate) (b.soundDelay, b.aiAction, b.justHit, b.netUpdate)
  return fields + 40

/-- The probe's arena: 360×290 tiles, solid (type 0) from row `floor` down, plus wall columns `{x, top, bottom}`. -/
def arena (floor : Int) (walls : Array (Int × Int × Int)) : Grid :=
  { width := 360, height := 290
    tileAt := fun x y =>
      let solid := (y : Int) ≥ floor || walls.any fun (c, t, b) => (x : Int) == c && t ≤ (y : Int) && (y : Int) < b
      { id := if solid then some 0 else none }
    rules := fun id => { solid := id == 0 } }

def world (grid : Grid) (day : Bool) : OriginalGreenSlime.World :=
  { grid, dayTime := day, worldSurface := 150, rockLayer := 235 }

private def bump (l : List (Int × Nat)) (k : Int) : List (Int × Nat) :=
  if l.any (·.1 == k) then l.map fun (a, n) => if a == k then (a, n + 1) else (a, n) else l ++ [(k, 1)]

/-! ## Strikes, deaths, loot and contact -/

private def unified (r : Rng) : UnifiedRandom := ⟨r.table, r.inext⟩
private def back (r : UnifiedRandom) : Rng := let (table, inext) := r.state; { table, inext }
private def rect (j : Json) : Int × Int × Int × Int := let a := arr j; (int a[0]!, int a[1]!, int a[2]!, int a[3]!)

def screenPool : OriginalForestGuideArrow.DustPool :=
  { viewport := some { position := ⟨1750, 1820⟩, width := 1120, height := 704 } }

def checkDust (actual : Array OriginalForestGuideArrow.DustParticle) (j : Json) : Except String Nat := do
  let expected := arr j
  expect "dust count" actual.size expected.size
  for (a, e) in actual.zip expected do
    let b := e.getObjValD
    expect "dust slot" a.slot (nat (b "slot"))
    expect "dust position" (bits a.position) (bits (vec (b "position")))
    expect "dust velocity" (bits a.velocity) (bits (vec (b "velocity")))
    expect "dust attributes" (a.request.typeId, a.request.alpha, a.scale.toBits, a.noGravity)
      (nat (b "type"), int (b "alpha"), (f32 (b "scale")).toBits, flag (b "noGravity"))
    expect "dust frame" (a.frame.x, a.frame.y, a.frame.w, a.frame.h) (rect (b "frame"))
  return actual.size

def checkGore (actual : Array OriginalNightEnemies.Gore) (j : Json) : Except String Nat := do
  let expected := arr j
  expect "gore count" actual.size expected.size
  for (a, e) in actual.zip expected do
    let b := e.getObjValD
    expect "gore slot/type" (a.slot, a.typeId) (nat (b "slot"), nat (b "type"))
    expect "gore position" (bits a.position) (bits (vec (b "position")))
    expect "gore velocity" (bits a.velocity) (bits (vec (b "velocity")))
    expect "gore scale/rotation/timeLeft" (a.scale.toBits, a.rotation.toBits, a.timeLeft)
      ((f32 (b "scale")).toBits, (f32 (b "rotation")).toBits, int (b "timeLeft"))
  return actual.size

def checkItems (actual : Array OriginalItems.Drop) (j : Json) : Except String Nat := do
  let expected := arr j
  expect "drop count" actual.size expected.size
  for (a, e) in actual.zip expected do
    let b := e.getObjValD
    expect "drop stack" (a.stack.item.toNat, a.stack.count, a.stack.prefixId.toNat) (nat (b "type"), nat (b "stack"), nat (b "prefix"))
    expect "drop position" (bits a.position) (bits (vec (b "position")))
    expect "drop velocity" (bits a.velocity) (bits (vec (b "velocity")))
  return actual.size

structure CombatTotals where
  strikes : Nat := 0
  deaths : Nat := 0
  dust : Nat := 0
  gore : Nat := 0
  items : Nat := 0
  samples : Nat := 0
  contacts : Nat := 0
  byItem : List (Int × Nat) := []

/-- One real `NPC.StrikeNPC(damage, 4f, -1, false, false, 0)` on the `UpdatePlayers` stream: strike, `HitEffect`,
and for a lethal hit `NPCLoot`; returns the NPC after the call, the pool and the dust/gore/item counts. -/
def strike (grid : Grid) (npc : Npc) (damage : Int) (phase : Json) (pool : OriginalForestGuideArrow.DustPool)
    (goreOccupied : Array Bool) (t : CombatTotals) :
    Except String (Npc × OriginalForestGuideArrow.DustPool × Array Bool × CombatTotals) := do
  let ph := phase.getObjValD
  let rng := unified (readRng (ph "rngBefore"))
  let (hit, dealt, random) := OriginalStarterMelee.strikeNpc npc.toCombatNpc damage 4 (-1) false rng
  let npc := npc.applyHit hit
  let fx := OriginalRainNpcs.hitEffects grid pool goreOccupied npc (-1) (Float.ofInt dealt) random
  let dead := npc.body.life ≤ 0
  let env : OriginalCombat.Loot.Context := { grid := some grid }
  let loot ← if dead then OriginalRainNpcs.dropLoot env npc fx.random else pure { random := fx.random }
  let npc := if dead then { npc with body := { npc.body with active := false } } else npc
  let dust ← (checkDust fx.dust (ph "dust")).mapError ("strike " ++ ·)
  let gore ← (checkGore fx.gore (ph "gore")).mapError ("strike " ++ ·)
  let items ← (checkItems loot.drops (ph "items")).mapError ("loot " ++ ·)
  expect "combat texts" 1 (arr (ph "texts")).size
  expect "strike/death RNG (UpdatePlayers)" (back loot.random) (readRng (ph "rngAfter"))
  let byItem := loot.drops.foldl (fun l d => bump l d.stack.item.toNat) t.byItem
  return (npc, fx.pool, fx.goreOccupied,
    { t with strikes := t.strikes + 1, deaths := t.deaths + (if dead then 1 else 0), dust := t.dust + dust, gore := t.gore + gore
             items := t.items + items, samples := t.samples + (arr (ph "samples")).size, byItem })

def replayKills (doc : Json) (t : CombatTotals) (fields : Nat) : Except String (CombatTotals × Nat) := do
  let netId := int (doc.getObjValD "netId")
  let grid := arena 150 #[]
  let mut t := t
  let mut fields := fields
  for k in arr (doc.getObjValD "kills") do
    let f := k.getObjValD
    let tag := s!"kill {netId} seed {int (f "seed")}"
    let some n := OriginalRainNpcs.birth grid netId 2400 2400 | throw s!"{tag}: birth"
    fields ← (compare n (readNpc (f "before")) fields).mapError (s!"{tag} birth: " ++ ·)
    let (n, _, _, t') ← (strike grid n 500 (f "kill") screenPool (Array.replicate 600 false) t).mapError (s!"{tag}: " ++ ·)
    fields ← (compare n (readNpc (f "after")) fields).mapError (s!"{tag} after: " ++ ·)
    t := t'
  return (t, fields)

def replayContact (doc : Json) (t : CombatTotals) : Except String CombatTotals := do
  let f := doc.getObjValD
  let netId := int (f "netId")
  let tag := s!"contact {netId} dx {int (f "dx")}"
  let grid := arena 150 #[]
  let some n := OriginalRainNpcs.birth grid netId (2202 + int (f "dx")) 2400 | throw s!"{tag}: birth"
  discard <| (compare n (readNpc (f "born"))).mapError (s!"{tag} birth: " ++ ·)
  let pb := (f "playerBefore").getObjValD
  let pa := (f "playerAfter").getObjValD
  let ph := (f "phase").getObjValD
  let body : OriginalPlayerCollision.Body := { position := vec (pb "position"), velocity := vec (pb "velocity") }
  let health : OriginalPlayerLiquidHealth.Health := { statLife := int (pb "statLife") }
  let rng := unified (readRng (ph "rngBefore"))
  let some hit := OriginalRainNpcs.contact n body health (int ((f "playerFields").getObjValD "statDefense")) screenPool rng
    | throw s!"{tag}: Lean found no contact"
  expect s!"{tag} player life/immune" (hit.health.statLife, hit.health.immune, hit.health.immuneTime, hit.health.dead)
    (int (pa "statLife"), flag (pa "immune"), int (pa "immuneTime"), flag (pa "dead"))
  expect s!"{tag} player knockback" (bits hit.body.velocity) (bits (vec (pa "velocity")))
  let dust ← (checkDust hit.effects.dust (ph "dust")).mapError (s!"{tag} " ++ ·)
  expect s!"{tag} contact RNG (UpdatePlayers)" (back hit.effects.random) (readRng (ph "rngAfter"))
  return { t with contacts := t.contacts + 1, dust := t.dust + dust, samples := t.samples + (arr (ph "samples")).size }


structure Totals where
  runs : Nat := 0
  frames : Nat := 0
  samples : Nat := 0
  fields : Nat := 0
  strikes : Nat := 0
  combat : CombatTotals := {}

def replayRun (r : Json) (t : Totals) : Except String Totals := do
  let f := r.getObjValD
  let label := str (f "label")
  let walls := (arr (f "walls")).map fun w => let a := arr w; (int a[0]!, int a[1]!, int a[2]!)
  let grid := arena (int (f "floor")) walls
  let day := flag (f "day")
  let anchor := arr (f "anchor")
  let (ax, ay) := (int anchor[0]!, int anchor[1]!)
  let p := (f "player").getObjValD
  let players : Array OriginalGreenSlime.Player := #[{ index := 0, position := vec (p "position") }]
  let some n1 := OriginalRainNpcs.birth grid (int (f "netId")) ax ay | throw s!"{label}: birth refused"
  let mut fields ← (compare n1 (readNpc (f "born")) t.fields).mapError (s!"{label} birth: " ++ ·)
  let mut npcs := #[n1]
  if int (f "slot2") ≥ 0 then
    let some n2 := OriginalRainNpcs.birth grid (int ((f "born2").getObjValD "netID")) (ax + 20) (ay - 6) | throw "birth2"
    fields ← (compare n2 (readNpc (f "born2")) fields).mapError (s!"{label} birth2: " ++ ·)
    npcs := npcs.push n2
  let birth := (f "birthPhase").getObjValD
  expect s!"{label} birth samples" (arr (birth "samples")).size 0
  let mut rng := Rng.seed (int (f "seed"))
  let mut frames := 0
  let mut samples := 0
  let mut strikes := t.strikes
  let mut playersRng := Rng.seed (int (f "seed") + 2000)
  let mut pool := screenPool
  let mut goreOccupied := Array.replicate 600 false
  let mut ct := t.combat
  for row in arr (f "frames") do
    let g := row.getObjValD
    let frame := nat (g "frame")
    let u := (g "update").getObjValD
    expect s!"{label} f{frame} rng before" rng (readRng (u "rngBefore"))
    let fish := npcs.filterMap fun n => if n.kind == .flyingFish && n.body.active then some n.body.position else none
    let mut next := #[]
    for n in npcs do
      let s ← (OriginalRainNpcs.update (world grid day) players rng n #[] fish).mapError (s!"{label} f{frame}: " ++ ·)
      rng := s.rng
      next := next.push s.npc
    let after := arr (g "after")
    expect s!"{label} f{frame} npc count" next.size after.size
    for (n, a) in next.zip after do
      fields ← (compare n (readNpc a) fields).mapError (s!"{label} f{frame} {n.netId}: " ++ ·)
    expect s!"{label} f{frame} rng after" rng (readRng (u "rngAfter"))
    samples := samples + (arr (u "samples")).size
    npcs := next
    if (g "strike") != Json.null then
      let some n0 := npcs[0]? | throw "no npc"
      fields ← (compare n0 (readNpc (g "strikeBefore")) fields).mapError (s!"{label} f{frame} strikeBefore: " ++ ·)
      let ph := (g "strike").getObjValD
      expect s!"{label} f{frame} players stream" playersRng (readRng (ph "rngBefore"))
      let (n1, pool', gores', ct') ← (strike grid n0 12 (g "strike") pool goreOccupied ct).mapError (s!"{label} f{frame}: " ++ ·)
      fields ← (compare n1 (readNpc (g "strikeAfter")) fields).mapError (s!"{label} f{frame} strikeAfter: " ++ ·)
      playersRng := readRng (ph "rngAfter")
      pool := pool'; goreOccupied := gores'; ct := ct'
      npcs := #[n1] ++ npcs.extract 1 npcs.size
      strikes := strikes + 1
    frames := frames + 1
  return { t with runs := t.runs + 1, frames := t.frames + frames, samples := t.samples + samples, fields, strikes, combat := ct }


/-! ## Natural births (`Main.UpdateWorld_SpawnNPCs`) through the released `OriginalForestSpawn.attempt` -/

/-- The probe's natural world: 1400×600, grass (type 2) on row 150, dirt (type 0) below. -/
def naturalGrid : Grid :=
  { width := 1400, height := 600
    tileAt := fun _ y => if y ≥ 150 then { id := some (if y == 150 then 2 else 0) } else {}
    rules := fun id => { solid := id == 0 || id == 2 } }

private def flagsOf (j : Json) : Array Bool :=
  let ids := (arr j).map nat
  (Array.range (ids.foldl max 0 + 2)).map ids.contains

private def f64bits (j : Json) : Float := Float.ofBits (nat j).toUInt64

def spawnWorld (st : String → Json) (day : Bool) : OriginalForestSpawn.World :=
  { tile := fun x y =>
      if 0 ≤ x && x < 1400 && 0 ≤ y && y < 600 then
        some (if y ≥ 150 then { type := if y == 150 then 2 else 0, active := true } else {})
      else none
    maxTilesX := 1400, maxTilesY := 600, worldSurface := 200, rockLayer := 300, underworldLayer := 400
    spawnTileX := int (st "Terraria.Main.spawnTileX"), sWidth := 1920, sHeight := 1200, dayTime := day
    time := f64bits (st "Terraria.Main.time"), windSpeedTarget := f32 (st "Terraria.Main.windSpeedTarget")
    defaultSpawnRate := int (st "Terraria.NPC.defaultSpawnRate"), defaultMaxSpawns := int (st "Terraria.NPC.defaultMaxSpawns")
    oceanDistance := 250, beachDistance := 380
    stinkBugChance := nat (st "Terraria.NPC.stinkBugChance"), butterflyChance := nat (st "Terraria.NPC.butterflyChance")
    goldCritterChance := nat (st "Terraria.NPC.goldCritterChance")
    fireFlyFriendly := nat (st "Terraria.NPC.fireFlyFriendly"), fireFlyMultiple := nat (st "Terraria.NPC.fireFlyMultiple")
    fairyLog := false, savedAngler := flag (st "Terraria.NPC.savedAngler"), readyToFindBartender := false
    isThereAWorldSurface := true, expertMode := flag (st "Terraria.Main.expertMode")
    tileSolid := flagsOf (st "tileSolid"), tileSolidTop := flagsOf (st "tileSolidTop"), wallHouse := flagsOf (st "wallHouse")
    inheritTypeOfTileBelow := #[], desertWalls := #[]
    offFlags := [("raining", flag (st "Terraria.Main.raining"))]
    night := some { moonPhase := int (st "Terraria.Main.moonPhase"), fireFlyChance := int (st "Terraria.NPC.fireFlyChance")
                    halloween := flag (st "Terraria.Main.halloween"), xMas := flag (st "Terraria.Main.xMas"), playerStatLifeMax := 100 } }


/-- The released `OriginalForestSpawn.surfaceNightBranch` hands the world's `raining` flag to the released
`OriginalSurfaceNightSpawn` as an off-flag as well as `Context.raining`, so a rainy night stops there with
`Spawner::SpawnAnNPC: raining is set` after every draw up to and including `GetZombieSettings`. This driver
resumes from that stop the way the branch does, with `raining` only in `Context.raining`: same stream, same ops,
same `Spawner.SpawnNPC` (`spawnOne`) per birth. (Reported to Root as an integration gap; OriginalForest* is not ours.) -/
def resumeRainyNight (w : OriginalForestSpawn.World) (p : OriginalForestSpawn.Player) (trace : OriginalForestSpawn.Trace) :
    Except String (OriginalForestSpawn.Outcome × OriginalForestSpawn.Trace) := do
  let some (x, y, _) := trace.chosen | throw "no chosen tile"
  let some tileType := trace.tileType | throw "no tile type"
  let some wallType := trace.wallType | throw "no wall type"
  let some waterTile := trace.waterTile | throw "no waterTile"
  let some last := trace.draws.back? | throw "no draws"
  unless last.site == "Spawner::GetZombieSettings IL_0016" do throw s!"stopped after {last.site}"
  let some n := w.night | throw "no night inputs"
  let c : OriginalSurfaceNightSpawn.Context := {
    x, y, tileType, wallType, wallAtTile := 0
    worldSurface := w.worldSurface, rockLayer := w.rockLayer, maxTilesY := w.maxTilesY, dayTime := w.dayTime
    waterTile, livingTree := false, raining := true
    fairyLog := w.fairyLog, moonPhase := n.moonPhase, halloween := n.halloween, xMas := n.xMas
    expertMode := w.expertMode, tooWindyForButterflies := !(w.windSpeedTarget.abs < (0.4000000059604645 : Float).toFloat32)
    fireFlyChance := n.fireFlyChance, fireFlyMultiple := Int.ofNat w.fireFlyMultiple
    icesSnow := [147, 161, 163, 164, 200].contains tileType
    zoneCorrupt := false, zoneCrimson := false
    settings := OriginalSurfaceNightSpawn.zombieSettings last.result (!(n.playerStatLifeMax > 100)) 1
    offFlags := [] }
  let ops : OriginalSurfaceNightSpawn.Ops (StateT (Array OriginalSurfaceNightSpawn.Birth) OriginalForestSpawn.M) := {
    next := fun site max => (OriginalForestSpawn.nextN site max : OriginalForestSpawn.M Int)
    nextRange := fun site lo hi => (OriginalForestSpawn.nextR site lo hi : OriginalForestSpawn.M Int)
    rollLuck := fun site range => (OriginalForestSpawn.rollLuck site p.luck range : OriginalForestSpawn.M Int)
    rollOnlyBadLuck := fun site range => (OriginalForestSpawn.rollOnlyBadLuck site p.luck range : OriginalForestSpawn.M Int)
    countNPCs := fun t => do
      let born ← get
      return OriginalForestSpawn.countNPC w t + Int.ofNat (born.filter (·.typeId == t)).size
    anyHelpfulFairies := (OriginalForestSpawn.unsupported "NPC.AnyHelpfulFairies" : OriginalForestSpawn.M Bool)
    spawn := fun _ birth => modify (·.push birth) }
  let prog : OriginalForestSpawn.M OriginalForestSpawn.Outcome := do
    let (result, _) ← (OriginalSurfaceNightSpawn.surfaceNight ops c).run #[]
    match result with
    | .error (.boundary site why) => OriginalForestSpawn.unsupported s!"{site}: {why}"
    | .ok (.nothing site) => return .nothing site
    | .ok (.spawned births) =>
      if births.any (fun b => b.ai2 != 0 || b.targetClosest) then OriginalForestSpawn.unsupported "ai2 / TargetClosest birth"
      let mut out := []
      for b in births do out := out ++ [← OriginalForestSpawn.spawnOne b.x b.y b.typeId p.luck]
      return .spawned out
  let (r, t) := prog.run.run trace
  match r with
  | .ok o => return (o, t)
  | .error e => throw s!"rainy night: {repr e}"

structure NaturalTotals where
  frames : Nat := 0
  resumedNights : Nat := 0
  attempts : Nat := 0
  births : Nat := 0
  targets : Nat := 0
  follow : Nat := 0
  samples : Nat := 0
  fields : Nat := 0
  byType : List (Int × Nat) := []

private def toSpawnRng (r : Rng) : OriginalForestSpawn.Rng := ⟨r.table, r.inext⟩

def replayNatural (doc : Json) (t : NaturalTotals) : Except String NaturalTotals := do
  let f := doc.getObjValD
  let day := flag (f "day")
  let seed := int (f "seed")
  let st := (f "statics").getObjValD
  let w := spawnWorld st day
  let pj := (f "player").getObjValD
  let ppos := vec (pj "position")
  let player : OriginalForestSpawn.Player := { whoAmI := 0, active := true, dead := false, position := (ppos.x, ppos.y) }
  let players : Array OriginalGreenSlime.Player := #[{ index := 0, position := ppos }]
  let tag := if day then "natural-day" else "natural-night"
  let mut spawnRng := Rng.seed (seed + 4000)
  let mut updateRng := Rng.seed seed
  let mut t := t
  for row in arr (f "frames") do
    let g := row.getObjValD
    let frame := nat (g "frame")
    let native := (arr (g "samples")).map int
    expect s!"{tag} f{frame} outer SpawnNPCs samples" (arr (g "outerSamples")).size 0
    if (g "rngBefore") != Json.null then expect s!"{tag} f{frame} rng before" spawnRng (readRng (g "rngBefore"))
    let (res, trace) := OriginalForestSpawn.attempt w player (toSpawnRng spawnRng)
    let resumed := match res with
      | .error (.unsupported "Spawner::SpawnAnNPC: raining is set") => true
      | _ => false
    let (res, trace) ← if resumed then do
        let (o, tr) ← resumeRainyNight w player trace
        pure (Except.ok o, tr)
      else pure (res, trace)
    if resumed then t := { t with resumedNights := t.resumedNights + 1 }
    -- the original's raw samples, stepped from the same state, must land on the Lean trace's state
    let mut walk := spawnRng
    let mut raw := #[]
    for _ in native do
      let (v, r) := walk.internalSample
      raw := raw.push v.toInt
      walk := r
    expect s!"{tag} f{frame} raw samples" raw native
    unless toSpawnRng walk == trace.rng do
      let outcome := match res with | .ok o => reprStr o | .error e => reprStr e
      throw s!"{tag} f{frame}: SpawnNPC stream: Lean drew {trace.draws.size} calls (last {repr (trace.draws.toList.drop (trace.draws.size - 3) |>.map (·.site))}) → {outcome}; original {native.size} samples"
    spawnRng := walk
    let outcome ← match res with
      | .ok o => pure o
      | .error e => throw s!"{tag} f{frame}: ForestSpawn stop {repr e}"
    let births := arr (g "births")
    let leanBirths := match outcome with | .spawned l => l | _ => []
    expect s!"{tag} f{frame} births" (leanBirths.map (·.1)) ((births.map fun b => int (b.getObjValD "netID")).toList)
    if native.size > 1 then t := { t with attempts := t.attempts + 1 }
    for ((netId, x, y), b) in leanBirths.zip births.toList do
      t := { t with births := t.births + 1, byType := bump t.byType netId }
      let nb := readNpc b
      match OriginalRainNpcs.birth naturalGrid netId x y with
      | some n => t := { t with fields := ← (compare n nb t.fields).mapError (s!"{tag} f{frame} birth {netId}: " ++ ·) }
      | none =>
        -- another family: the anchor alone (`Bottom = (x, y)`)
        expect s!"{tag} f{frame} {netId} anchor" (nb.body.position.y + single nb.body.height).toBits (single y).toBits
    if (g "follow") != Json.null then
      t := { t with targets := t.targets + 1 }
      let some (netId, x, y) := leanBirths.find? fun (k, _, _) => k == 223 || k == -54 || k == -55 || k == 224 || k == 225
        | throw s!"{tag} f{frame}: followed birth not a rain NPC"
      let some n0 := OriginalRainNpcs.birth naturalGrid netId x y | throw "birth"
      let mut npc := n0
      for (fr, k) in (arr (g "follow")).zipIdx do
        let h := fr.getObjValD
        let u := (h "update").getObjValD
        expect s!"{tag} f{frame}+{k + 1} rng before" updateRng (readRng (u "rngBefore"))
        let s ← (OriginalRainNpcs.update (world naturalGrid day) players updateRng npc #[] #[]).mapError
          (s!"{tag} f{frame}+{k + 1}: " ++ ·)
        updateRng := s.rng
        npc := s.npc
        t := { t with fields := ← (compare npc (readNpc (h "after")) t.fields).mapError (s!"{tag} f{frame}+{k + 1} {netId}: " ++ ·) }
        expect s!"{tag} f{frame}+{k + 1} rng after" updateRng (readRng (u "rngAfter"))
        t := { t with follow := t.follow + 1 }
    t := { t with frames := t.frames + 1, samples := t.samples + native.size }
  return t

/-- Lines of a corpus file; a `.gz` corpus is streamed through `/usr/bin/gzip -dc` (a failed decompression is an error). -/
def corpusLines (path : String) : IO (Array String) := do
  unless path.endsWith ".gz" do return (← IO.FS.lines path)
  let child ← IO.Process.spawn { cmd := "/usr/bin/gzip", args := #["-dc", "--", path], stdin := .null, stdout := .piped }
  let mut out : Array String := #[]
  repeat
    let l ← child.stdout.getLine
    if l.isEmpty then break
    out := out.push ((l.replace "\n" "").replace "\r" "")
  let rc ← child.wait
  unless rc == 0 do throw (IO.userError s!"gzip -dc {path} exited {rc}")
  return out

/-- leafkit corpus (`corpus.ndjson[.gz]`, one record per document piece) → the document the legacy probe wrote. -/
def corpusDoc (path : String) : IO Json := do
  let mut head : Json := Json.mkObj []
  let mut runs : Array Json := #[]
  let mut extras : Array (String × Array Json) := #[]
  for line in (← corpusLines path) do
    if line.all Char.isWhitespace then continue
    let r ← IO.ofExcept (Json.parse line)
    let out := r.getObjValD "out"
    if out.isNull then
      throw <| IO.userError s!"FIRST MISMATCH record {int (r.getObjValD "i")}: native threw {(r.getObjValD "throws").compress}"
    let sec := str ((r.getObjValD "in").getObjValD "sec")
    if sec == "head" then head := out
    else if sec == "runs" then runs := runs.push out
    else
      let k := sec.replace "extras." ""
      match extras.findIdx? (·.1 == k) with
      | some ix => extras := extras.modify ix fun (n, a) => (n, a.push out)
      | none => extras := extras.push (k, #[out])
  return Json.mkObj ((head.getObj?.toOption.map (·.toList.map fun (k, v) => (k, v))).getD [] ++
    [("runs", Json.arr runs), ("extras", Json.mkObj (extras.toList.map fun (k, a) => (k, Json.arr a)))])

/-- One corpus; `PASS …` (counts only) on stdout, everything else on stderr, first failure as `FIRST MISMATCH`. -/
def replayDoc (j : Json) : IO (Option String) := do
  let mut t : Totals := {}
  let mut fails := 0
  let mut firstErr : Option String := none
  for r in arr (j.getObjValD "runs") do
    match replayRun r t with
    | .ok t' => IO.eprintln s!"PASS {str (r.getObjValD "label")}: {t'.frames - t.frames} frames"; t := t'
    | .error e => fails := fails + 1; firstErr := firstErr <|> some e; IO.eprintln s!"FAIL {e}"
  IO.eprintln s!"runs {t.runs}, frames {t.frames}, samples {t.samples}, field checks {t.fields}, strikes {t.strikes}"
  let ex := j.getObjValD "extras"
  let mut ct := t.combat
  let mut kf := 0
  for doc in arr (ex.getObjValD "kills") do
    match replayKills doc ct kf with
    | .ok (c, f) => ct := c; kf := f
    | .error e => fails := fails + 1; firstErr := firstErr <|> some e; IO.eprintln s!"FAIL {e}"
  for doc in arr (ex.getObjValD "contact") do
    match replayContact doc ct with
    | .ok c => ct := c
    | .error e => fails := fails + 1; firstErr := firstErr <|> some e; IO.eprintln s!"FAIL {e}"
  IO.eprintln s!"combat: {ct.strikes} strikes ({ct.deaths} deaths), {ct.dust} dust, {ct.gore} gore, {ct.items} drops {repr ct.byItem}, {ct.contacts} contacts, {ct.samples} samples, kill field checks {kf}"
  let mut n : NaturalTotals := {}
  for doc in arr ((j.getObjValD "extras").getObjValD "natural") do
    match replayNatural doc n with
    | .ok n' => IO.eprintln s!"PASS natural day={flag (doc.getObjValD "day")}: {n'.frames - n.frames} spawn frames, {n'.targets - n.targets} rain births followed"; n := n'
    | .error e => fails := fails + 1; firstErr := firstErr <|> some e; IO.eprintln s!"FAIL {e}"
  IO.eprintln s!"natural: {n.frames} spawn frames ({n.resumedNights} rainy-night selections resumed), {n.attempts} tile searches, {n.births} births {repr n.byType}, {n.targets} followed for {n.follow} updates, {n.samples} SpawnNPC samples, field checks {n.fields}"
  let summary := s!"\{\"runs\": {t.runs}, \"frames\": {t.frames}, \"updateSamples\": {t.samples}, \"fieldChecks\": {t.fields}, \"runStrikes\": {t.strikes}, \"strikes\": {ct.strikes}, \"deaths\": {ct.deaths}, \"dust\": {ct.dust}, \"gore\": {ct.gore}, \"drops\": {ct.items}, \"contacts\": {ct.contacts}, \"combatSamples\": {ct.samples}, \"killFieldChecks\": {kf}, \"spawnFrames\": {n.frames}, \"rainyNightsResumed\": {n.resumedNights}, \"tileSearches\": {n.attempts}, \"births\": {n.births}, \"followedBirths\": {n.targets}, \"followUpdates\": {n.follow}, \"spawnSamples\": {n.samples}, \"naturalFieldChecks\": {n.fields}, \"failures\": {fails}}"
  if fails > 0 then
    IO.eprintln s!"FAIL {fails} section(s)"
    return some (firstErr.getD "section failed")
  IO.println s!"PASS all: {summary}"
  return none

def main (args : List String) : IO UInt32 := do
  for path in args do
    let j ← corpusDoc path
    if let some e ← replayDoc j then
      IO.eprintln s!"FIRST MISMATCH record 0: {e}"
      return 1
  return 0
