import Lean.Data.Json
import Lean4Terria.OriginalPlayerArrows
import Lean4Terria.OriginalProjectiles
import Lean4Terria.OriginalCombat.Loot

/-! Replays the native Mono capture (`ArrowProbe.cs`) against `OriginalPlayerArrows`.
Usage: `replay native.json [summary.json]`. Exit 0 only if every case matches. -/
open Lean Lean4Terria
open OriginalPlayerArrows
open OriginalCollision (Grid Vector)
open OriginalStarterMelee (Npc Rect)
open OriginalForestGuideArrow (DustPool)

private def field (value : Json) := value.getObjValD
private def int (value : Json) := value.getInt?.toOption.getD 0
private def nat (value : Json) := (int value).toNat
private def arr (value : Json) := value.getArr?.toOption.getD #[]
private def str (value : Json) := value.getStr?.toOption.getD ""
private def flag (value : Json) := value.getBool?.toOption.getD false
private def f32 (value : Json) := Float32.ofBits (nat value).toUInt32
private def vec (value : Json) : Vector := ⟨f32 (arr value)[0]!, f32 (arr value)[1]!⟩
private def bits (value : Vector) := #[value.x.toBits, value.y.toBits]
private def ints (value : Json) : Array Int := (arr value).map int

/-- Number of individual field comparisons that passed. -/
initialize checks : IO.Ref Nat ← IO.mkRef 0

private def check [BEq α] [Repr α] (tag : String) (actual expected : α) : IO Unit := do
  unless actual == expected do
    throw (IO.userError s!"{tag}: Lean {repr actual}, native {repr expected}")
  checks.modify (· + 1)

private def rngCheck (tag : String) (random : UnifiedRandom) (expected : Json) : IO Unit := do
  let (table, index) := random.state
  check (tag ++ " RNG cursor") index (nat (field expected "index"))
  check (tag ++ " RNG table") (table.map Int32.toInt) (ints (field expected "table"))

private def rawReplay (tag : String) (random : UnifiedRandom) (raw : Array Json) : IO UnifiedRandom := do
  let mut stream := random
  for (sample, i) in raw.zipIdx do
    let (value, next) := stream.nextInt
    check s!"{tag} raw sample {i}" value (int sample)
    stream := next
  return stream

private def grid (world : Json) : Grid :=
  let floor := nat (field world "floor")
  let walls := (arr (field world "walls")).map ints
  ⟨nat (field world "width"), nat (field world "height"), fun x y =>
      if y ≥ floor || walls.any (fun w => (x : Int) == w[0]! && (y : Int) ≥ w[1]! && (y : Int) < w[2]!) then
        { id := some 0 } else {},
    fun id => { solid := id == 0 }⟩

private def viewport (world : Json) : OriginalForestGuideArrow.Viewport :=
  let s := ints (field world "screen")
  ⟨⟨Float32.ofInt s[0]!, Float32.ofInt s[1]!⟩, s[2]!.toNat, s[3]!.toNat⟩

private def packColor (c : Array Int) : UInt32 :=
  c[0]!.toNat.toUInt32 ||| (c[1]!.toNat.toUInt32 <<< 8) ||| (c[2]!.toNat.toUInt32 <<< 16) ||| (c[3]!.toNat.toUInt32 <<< 24)

private def npcOf (n : Json) : Npc :=
  { active := flag (field n "active"), position := vec (field n "position"), velocity := vec (field n "velocity"), width := nat (field n "width"), height := nat (field n "height"), life := int (field n "life"), lifeMax := int (field n "lifeMax"), defense := int (field n "defense"), knockBackResist := f32 (field n "knockBackResist"), noGravity := flag (field n "noGravity"), noTileCollide := flag (field n "noTileCollide"), friendly := flag (field n "friendly"), dontTakeDamage := flag (field n "dontTakeDamage"), immortal := flag (field n "immortal"), takenDamageMultiplier := f32 (field n "takenDamageMultiplier"), immune := nat (field n "immune"), justHit := flag (field n "justHit") }

private def npcCheck (tag : String) (npc : Npc) (n : Json) : IO Unit := do
  check (tag ++ " active") npc.active (flag (field n "active"))
  check (tag ++ " position") (bits npc.position) (bits (vec (field n "position")))
  check (tag ++ " velocity") (bits npc.velocity) (bits (vec (field n "velocity")))
  check (tag ++ " life") npc.life (int (field n "life"))
  check (tag ++ " justHit") npc.justHit (flag (field n "justHit"))
  check (tag ++ " immune[owner]") npc.immune (nat (field n "immune"))

/-- Native `NPCLoot` for an ordinary slime killed by the local player: the slime rules of the
existing `OriginalCombat.Loot` (gel, money, hearts/stars) at the player's luck. Replay-only. -/
private def slimeLoot (g : Grid) (luck : Float32) (snap : Json) : OriginalStarterMelee.OnKill :=
  fun _slot npc random =>
    let netId := int (field snap "netID")
    let base : OriginalGreenSlime.Slime := match OriginalGreenSlime.variant? netId with
      | some v => { position := ⟨0, 0⟩, netId, lifeMax := v.lifeMax, damage := v.damage, defense := v.defense, knockBackResist := v.knockBackResist, value := v.value, scale := v.scale, alpha := v.alpha, color := v.color }
      | none => { position := ⟨0, 0⟩, netId }
    let slime := { base with position := npc.position, width := npc.width, height := npc.height, life := npc.life, lifeMax := npc.lifeMax, playerInteraction := true, ai1 := f32 (arr (field snap "ai"))[1]! }
    let env : OriginalCombat.Loot.Context := { grid := some g, luck }
    let result := OriginalCombat.Loot.roll env slime random
    (result.drops, result.random)

private def arrowCheck (tag : String) (a : Arrow) (n : Json) : IO Unit := do
  for (value, key) in #[(a.position, "position"), (a.velocity, "velocity"), (a.oldPosition, "oldPosition")] do
    check (tag ++ " " ++ key) (bits value) (bits (vec (field n key)))
  for (value, key) in #[(a.direction, "direction"), (a.oldDirection, "oldDirection"), ((a.owner : Int), "owner"),
      (a.damage, "damage"), ((a.timeLeft : Int), "timeLeft"), ((a.penetrate : Int), "penetrate"),
      ((a.slot : Int), "whoAmI"), ((width : Int), "width"), ((height : Int), "height"), ((typeId : Int), "type"),
      (1, "aiStyle"), (1, "spriteDirection"), (0, "frame"), (0, "alpha"), (a.bonusCritChance, "bonusCritChance"),
      (0, "armorPenetration")] do
    check (tag ++ " " ++ key) value (int (field n key))
  check (tag ++ " active") a.active (flag (field n "active"))
  check (tag ++ " rotation") a.rotation.toBits (f32 (field n "rotation")).toBits
  check (tag ++ " knockBack") a.knockback.toBits (f32 (field n "knockBack")).toBits
  check (tag ++ " ai") #[(OriginalCollision.single a.age).toBits, 0, a.features] ((arr (field n "ai")).map (fun v => (nat v).toUInt32))
  check (tag ++ " localAI") (ints (field n "localAI")) #[0, 0, 0]
  let k := field n "key"
  check (tag ++ " key") a.key ⟨nat (field k "spawner"), nat (field k "index"), nat (field k "generation")⟩
  let f := flags
  check (tag ++ " owner flags")
    (f.friendly, f.hostile, f.ranged, f.arrow, f.npcProj, f.noDropItem, f.tileCollide, f.maxPenetrate,
      f.usesLocalNPCImmunity, f.usesIDStaticNPCImmunity)
    (flag (field n "friendly"), flag (field n "hostile"), flag (field n "ranged"), flag (field n "arrow"),
      flag (field n "npcProj"), flag (field n "noDropItem"), flag (field n "tileCollide"), nat (field n "maxPenetrate"),
      flag (field n "usesLocalNPCImmunity"), flag (field n "usesIDStaticNPCImmunity"))
  check (tag ++ " dry") (flag (field n "wet"), flag (field n "honeyWet"), flag (field n "shimmerWet")) (false, false, false)

private def dustCheck (tag : String) (step : Step) (native : Array Json) : IO Unit := do
  check (tag ++ " dust count") step.dust.size native.size
  for (d, i) in step.dust.zipIdx do
    let n := native[i]!
    check s!"{tag} dust {i}"
      (d.slot, d.request.typeId, bits d.position, bits d.velocity, #[d.frame.x, d.frame.y, d.frame.w, d.frame.h],
        d.scale.toBits, d.request.alpha, d.request.color)
      (nat (field n "slot"), nat (field n "type"), bits (vec (field n "position")), bits (vec (field n "velocity")),
        ints (field n "frame"), (f32 (field n "scale")).toBits, int (field n "alpha"), packColor (ints (field n "color")))

/-- The pool's `Projectile.Update` result for one slot, as the leaf's `Step` (main B). -/
private def slotStep (ph : OriginalProjectiles.PhaseResult Unit (Array (Option Npc))) (slot : Nat)
    (fallback : Arrow) : Step :=
  let arrow := match ph.pool.slots.getD slot none with
    | some (.woodenArrow a) => a
    | _ => fallback
  let base : Step := { arrow, random := ph.random, dustPool := ph.dustPool, text := ph.text }
  ph.events.foldl (fun st e => match e with
    | .arrow i dust hit ended => if i == slot then { st with dust, hit, ended } else st
    | _ => st) base

structure Totals where
  cases : Nat := 0
  launches : Nat := 0
  ticks : Nat := 0
  samples : Nat := 0
  hits : Nat := 0
  drops : Nat := 0
  dust : Nat := 0
  ends : List (String × String) := []

private def replayCase (c : Json) (t : Totals) : IO Totals := do
  let label := str (field c "label")
  let launch := field c "launch"
  -- slot allocation and key
  let fills := match (field c "prefillAll").getArr? with
    | .ok all => all
    | .error _ => arr (field c "prefill")
  let mut slots : Array SlotInfo := Array.replicate 1001 {}
  for f in fills do
    let (slot, timeLeft, netImportant) := match f with
      | .arr a => (nat a[0]!, int a[1]!, int a[2]! != 0)
      | _ => (nat (field f "slot"), int (field f "timeLeft"), flag (field f "netImportant"))
    slots := slots.set! slot { active := true, timeLeft, netImportant }
  -- main B: the pool owns NewProjectileSetup + ProjectileKey; prefilled slots are kinds owned elsewhere.
  -- Only the chosen slot's slotGenerations entry is read, so every entry starts at the native value.
  let gen0 := nat (field launch "generationBefore")
  let pool0 : OriginalProjectiles.Pool Unit := {
    slots := (Array.range OriginalProjectiles.physicalSlots).map fun i =>
      let info := slots.getD i {}
      if info.active then some (.other info ()) else none
    generations := Array.replicate OriginalProjectiles.physicalSlots gen0 }
  check (label ++ " launch draws nothing") (arr (field launch "samples")).size 0
  check (label ++ " launch stream unchanged") (field launch "rngBefore").compress (field launch "rngAfter").compress
  let req : Launch := { center := vec (field launch "center"), velocity := vec (field launch "velocity"), damage := int (field launch "damage"), knockback := f32 (field launch "knockback"), owner := nat (field launch "owner") }
  let (pool1, spawned) := pool0.launchArrow 0 req
  let slot := spawned.slot
  check (label ++ " NewProjectileSetup slot") (slot : Int) (int (field launch "slot"))
  check (label ++ " slotGenerations") ((pool1.generations.getD slot 0 : Nat) : Int) (int (field launch "generationAfter"))
  check (label ++ " key") (spawned.key.spawner, spawned.key.index, spawned.key.generation) (0, slot, (nat (field launch "generationAfter")) % 16384)
  let mut arrow := spawned
  -- natively no other projectile is live during the ticks (checked per tick below)
  let mut projPool : OriginalProjectiles.Pool Unit :=
    { pool1 with slots := pool1.slots.mapIdx fun i e => if i == slot then e else none }
  arrowCheck (label ++ " NewProjectile") arrow (field launch "arrow")
  let mut t := { t with cases := t.cases + 1, launches := t.launches + 1 }
  let ticks := arr (field c "ticks")
  if ticks.isEmpty then return t
  let override := nat (field c "timeLeftOverride")
  if override > 0 then arrow := { arrow with timeLeft := override }
  let world := field c "world"
  let g := grid world
  let player := field c "player"
  let shooter : Shooter := { rangedCrit := int (field player "rangedCrit"), luck := f32 (field player "luck") }
  let mut random := UnifiedRandom.seed (int (field c "projSeed"))
  let mut pool : DustPool := { viewport := some (viewport world) }
  let snaps := arr (field c "targets")
  let size := snaps.foldl (fun m s => max m (nat (field s "whoAmI") + 1)) 0
  let mut npcs : Array (Option Npc) := Array.replicate size none
  for s in snaps do npcs := npcs.set! (nat (field s "whoAmI")) (some (npcOf s))
  let mut ended := none
  for row in ticks do
    let tag := s!"{label} tick {nat (field row "tick")}"
    arrowCheck (tag ++ " before") arrow (field row "before")
    rngCheck (tag ++ " before") random (field row "rngBefore")
    let targets : Array (Option Target) := Id.run do
      let mut out := Array.replicate size none
      for s in snaps do
        let i := nat (field s "whoAmI")
        if let some npc := npcs[i]! then
          out := out.set! i (some { npc := npc, slime := true, dustAlpha := int (field s "alpha"), dustColor := packColor (ints (field s "color")) })
      return out
    let onKill : OriginalStarterMelee.OnKill := fun slot npc random =>
      match snaps.find? (fun s => nat (field s "whoAmI") == slot) with
      | some snap => slimeLoot g shooter.luck snap slot npc random
      | none => (#[], random)
    projPool := { projPool with slots := projPool.slots.set! arrow.slot (some (.woodenArrow arrow)) }
    let w : OriginalProjectiles.World Unit (Array (Option Npc)) := {
      targets := fun _ => targets, applyHit := fun ns hit => ns.set! hit.slot (some hit.strike.npc)
      updateOther := fun _ _ _ st r d => (none, st, r, d) }
    let ph := projPool.update { grid := g, shooter, onKill } w npcs random pool
    projPool := ph.pool
    let result := slotStep ph arrow.slot arrow
    let raw := arr (field row "samples")
    let rawResult ← rawReplay tag random raw
    check (tag ++ " modeled RNG equals raw samples") result.random.state rawResult.state
    rngCheck (tag ++ " after") result.random (field row "rngAfter")
    -- strike, text, NPC body
    let texts := arr (field row "texts")
    match result.hit with
    | some hit =>
      check (tag ++ " text count") texts.size 1
      let txt := texts[0]!
      check (tag ++ " text amount/crit") (toString hit.strike.damage, hit.strike.crit) (str (field txt "text"), flag (field txt "crit"))
      -- StrikeNPC(from = owner) marks playerInteraction[owner]; the 255 sentinel would not.
      let struck := (arr (field row "npcsAfter")).find? (fun n => nat (field n "whoAmI") == hit.slot)
      check (tag ++ " fromPlayer vs native playerInteraction[0]") (hit.fromPlayer == 0)
        ((struck.map (fun n => flag (field n "playerInteraction"))).getD false)
      npcs := npcs.set! hit.slot (some hit.strike.npc)
      t := { t with hits := t.hits + 1 }
    | none => check (tag ++ " text count") texts.size 0
    let after := arr (field row "npcsAfter")
    for s in after do
      if let some npc := npcs[nat (field s "whoAmI")]! then npcCheck s!"{tag} npc {nat (field s "whoAmI")}" npc s
    -- drops (NPC loot) and arrow recovery requests (none)
    let drops := (result.hit.map (·.drops)).getD #[]
    let items := arr (field row "items")
    check (tag ++ " item count (loot + recovery)") (drops.size + (recoveryRequests result).size) items.size
    for (d, i) in drops.zipIdx do
      let n := items[i]!
      check s!"{tag} item {i}" (d.stack.item.toNat, d.stack.count, bits d.position, bits d.velocity)
        (nat (field n "type"), nat (field n "stack"), bits (vec (field n "position")), bits (vec (field n "velocity")))
    dustCheck tag result (arr (field row "dust"))
    check (tag ++ " no other projectile") (arr (field row "otherProjectiles")).size 0
    arrowCheck (tag ++ " after") result.arrow (field row "after")
    arrow := result.arrow
    random := result.random
    pool := result.dustPool
    t := { t with ticks := t.ticks + 1, samples := t.samples + raw.size, drops := t.drops + drops.size, dust := t.dust + result.dust.size }
    if result.ended.isSome then ended := result.ended
  check (label ++ " final inactive") arrow.active false
  check (label ++ " native final inactive") (flag (field c "endedActive")) false
  let reason := match ended with
    | some .tile => "tile" | some .enemy => "enemy" | some .expired => "expired"
    | some .outsideWorld => "outsideWorld" | none => "none"
  IO.println s!"{label}: {ticks.size} ticks, {reason}"
  return { t with ends := t.ends ++ [(label, reason)] }

def main (args : List String) : IO UInt32 := do
  let path := args.headD "native.json"
  let doc ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let mut t : Totals := {}
  for c in arr (field doc "cases") do
    t ← replayCase c t
  let n ← checks.get
  let summary := s!"PASS {t.cases} cases, {t.launches} launches, {t.ticks} projectile ticks, {t.hits} NPC hits, {t.drops} loot items, {t.dust} dust, {t.samples} raw samples, {n} field checks"
  IO.println summary
  if let some (out : String) := args[1]? then
    IO.FS.writeFile out (Json.compress (Json.mkObj [
      ("cases", t.cases), ("launches", t.launches), ("ticks", t.ticks), ("hits", t.hits), ("loot", t.drops),
      ("dust", t.dust), ("samples", t.samples), ("checks", n),
      ("ends", Json.mkObj (t.ends.map fun (l, r) => (l, Json.str r)))]))
  return 0
