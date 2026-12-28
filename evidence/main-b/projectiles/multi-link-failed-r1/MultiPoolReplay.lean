import Lean.Data.Json
import Lean4Terria.OriginalPlayerArrows
import Lean4Terria.OriginalProjectiles
import Lean4Terria.OriginalCombat.Loot

/-! main B: replays the native MULTI-arrow capture (`harness/MultiArrowProbe.cs`) through `OriginalProjectiles`
(several live arrows, shared NPCs, CombatText, dust pool and UpdateProjectiles stream).
Original leaf replay header: Replays the native Mono capture (`ArrowProbe.cs`) against `OriginalPlayerArrows`.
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


private def replayMulti (c : Json) : IO (Nat × Nat × Nat) := do
  let label := str (field c "label")
  let world := field c "world"
  let g := grid world
  let player := field c "player"
  let shooter : Shooter := { rangedCrit := int (field player "rangedCrit"), luck := f32 (field player "luck") }
  let snaps := arr (field c "targets")
  let size := snaps.foldl (fun m s => max m (nat (field s "whoAmI") + 1)) 0
  let mut npcs : Array (Option Npc) := Array.replicate size none
  for s in snaps do npcs := npcs.set! (nat (field s "whoAmI")) (some (npcOf s))
  -- launches in one player phase: the pool allocates every slot and key itself
  let launches := arr (field c "launches")
  let mut pool : OriginalProjectiles.Pool Unit := {}
  let mut slots : Array Nat := #[]
  for (l, k) in launches.zipIdx do
    -- slotGenerations is game state carried from earlier cases: take the native value of the slot it will use
    pool := { pool with generations := pool.generations.set! (nat (field l "slot")) (nat (field l "generationBefore")) }
    let req : Launch := { center := vec (field l "center"), velocity := vec (field l "velocity"), damage := int (field l "damage"),
      knockback := f32 (field l "knockback"), owner := nat (field l "owner") }
    let (p, a) := pool.launchArrow 0 req
    pool := p
    check s!"{label} launch {k} slot" (a.slot : Int) (int (field l "slot"))
    check s!"{label} launch {k} generation" ((pool.generations.getD a.slot 0 : Nat) : Int) (int (field l "generationAfter"))
    arrowCheck s!"{label} launch {k}" a (field l "arrow")
    slots := slots.push a.slot
  let mut random := UnifiedRandom.seed (int (field c "projSeed"))
  let mut dustPool : DustPool := { viewport := some (viewport world) }
  let mut text : OriginalNpcCombatText.State := {}
  let mut hits := 0
  let ticks := arr (field c "ticks")
  for row in ticks do
    let tag := s!"{label} tick {nat (field row "tick")}"
    rngCheck (tag ++ " before") random (field row "rngBefore")
    for (slot, n) in slots.zip (arr (field row "before")) do
      match pool.slots.getD slot none with
      | some (.woodenArrow a) => arrowCheck s!"{tag} slot {slot} before" a n
      | _ => throw (IO.userError s!"{tag}: slot {slot} lost its arrow")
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
    -- targets are re-read from the world before every projectile (a hit by a lower slot is visible to the next)
    let w : OriginalProjectiles.World Unit (Array (Option Npc)) := {
      targets := fun ns => Id.run do
        let mut out := targets
        for (n, i) in ns.zipIdx do
          if let some npc := n then
            if let some (some t) := out[i]? then out := out.set! i (some { t with npc })
        return out
      applyHit := fun ns hit => ns.set! hit.slot (some hit.strike.npc)
      updateOther := fun _ _ _ st r d => (none, st, r, d) }
    let ph := pool.update { grid := g, shooter, onKill, text } w npcs random dustPool
    let raw := arr (field row "samples")
    let rawResult ← rawReplay tag random raw
    check (tag ++ " modeled RNG equals raw samples") ph.random.state rawResult.state
    rngCheck (tag ++ " after") ph.random (field row "rngAfter")
    pool := ph.pool; npcs := ph.world; random := ph.random; dustPool := ph.dustPool; text := ph.text
    for (slot, n) in slots.zip (arr (field row "after")) do
      match pool.slots.getD slot none with
      | some (.woodenArrow a) => arrowCheck s!"{tag} slot {slot} after" a n
      | _ => throw (IO.userError s!"{tag}: slot {slot} lost its arrow")
    for s in arr (field row "npcsAfter") do
      if let some npc := npcs[nat (field s "whoAmI")]! then npcCheck s!"{tag} npc {nat (field s "whoAmI")}" npc s
    -- CombatText, loot and dust, in projectile-slot order
    let hitList := ph.events.filterMap fun e => match e with
      | .arrow _ _ (some h) _ => some h
      | _ => none
    let texts := arr (field row "texts")
    check (tag ++ " text sequence") (hitList.map fun h => (toString h.strike.damage, h.strike.crit))
      (texts.map fun t => (str (field t "text"), flag (field t "crit")))
    let drops := hitList.foldl (fun acc h => acc ++ h.drops) #[]
    let items := arr (field row "items")
    check (tag ++ " item count") drops.size items.size
    for (d, i) in drops.zipIdx do
      let n := items[i]!
      check s!"{tag} item {i}" (d.stack.item.toNat, d.stack.count, bits d.position, bits d.velocity)
        (nat (field n "type"), nat (field n "stack"), bits (vec (field n "position")), bits (vec (field n "velocity")))
    let dust := ph.events.foldl (fun acc e => match e with | .arrow _ d _ _ => acc ++ d | _ => acc) #[]
    let some anyArrow := slots[0]?.bind (fun s => match pool.slots.getD s none with | some (.woodenArrow a) => some a | _ => none)
      | throw (IO.userError "no arrow")
    dustCheck tag { arrow := anyArrow, random, dustPool, dust } (arr (field row "dust"))
    check (tag ++ " no other projectile") (arr (field row "otherProjectiles")).size 0
    check (tag ++ " no unowned slots") (ph.events.any fun e => match e with | .unowned .. => true | _ => false) false
    hits := hits + hitList.size
  for slot in slots do
    match pool.slots.getD slot none with
    | some (.woodenArrow a) => check s!"{label} slot {slot} final inactive" a.active false
    | _ => pure ()
  IO.println s!"{label}: {slots.size} arrows, {ticks.size} ticks, {hits} hits"
  return (slots.size, ticks.size, hits)

def main (args : List String) : IO UInt32 := do
  let doc ← IO.ofExcept (Json.parse (← IO.FS.readFile (args.headD "native.json")))
  let mut arrows := 0; let mut ticks := 0; let mut hits := 0; let mut cases := 0
  for c in arr (field doc "cases") do
    let (a, t, h) ← replayMulti c
    arrows := arrows + a; ticks := ticks + t; hits := hits + h; cases := cases + 1
  IO.println s!"PASS {cases} multi-arrow cases, {arrows} arrows, {ticks} pool ticks, {hits} hits, {← checks.get} field checks"
  return 0
