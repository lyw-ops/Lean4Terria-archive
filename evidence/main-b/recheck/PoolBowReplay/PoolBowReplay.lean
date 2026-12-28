import Lean.Data.Json
import Lean4Terria.OriginalBowUse
import Lean4Terria.OriginalPlayerActions

/-! Replays the native Mono capture (`BowProbe.cs`) against `OriginalBowUse`, and the end-to-end frames
against `OriginalBowUse` + `OriginalPlayerArrows`. Usage: `replay native.json [summary.json]`. -/
open Lean Lean4Terria
open OriginalBowUse
open OriginalCollision (Grid Vector single)
open OriginalStarterMelee (Npc)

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

private def inventoryOf (n : Json) : Array Slot :=
  (arr (field n "inventory")).map fun s => { type := nat (arr s)[0]!, stack := int (arr s)[1]! }

private def stateOf (n : Json) : State := {
  itemAnimation := int (field n "itemAnimation"), itemAnimationMax := int (field n "itemAnimationMax")
  itemTime := int (field n "itemTime"), itemTimeMax := int (field n "itemTimeMax"), reuseDelay := int (field n "reuseDelay")
  releaseUseItem := flag (field n "releaseUseItem"), pendingItemReuse := flag (field n "pendingItemReuse")
  channel := flag (field n "channel"), lastItemUseAttemptSuccess := flag (field n "lastItemUseAttemptSuccess")
  attackCD := int (field n "attackCD"), direction := int (field n "direction")
  itemRotation := f32 (field n "itemRotation"), revolverCritChanceBonus := int (field n "revolverCritChanceBonus")
  inventory := inventoryOf n }

private def stateCheck (tag : String) (s : State) (n : Json) : IO Unit := do
  check (tag ++ " item timing") (s.itemAnimation, s.itemAnimationMax, s.itemTime, s.itemTimeMax, s.reuseDelay)
    (int (field n "itemAnimation"), int (field n "itemAnimationMax"), int (field n "itemTime"), int (field n "itemTimeMax"),
      int (field n "reuseDelay"))
  check (tag ++ " use flags") (s.releaseUseItem, s.pendingItemReuse, s.channel, s.lastItemUseAttemptSuccess, s.attackCD)
    (flag (field n "releaseUseItem"), flag (field n "pendingItemReuse"), flag (field n "channel"),
      flag (field n "lastItemUseAttemptSuccess"), int (field n "attackCD"))
  check (tag ++ " direction") s.direction (int (field n "direction"))
  check (tag ++ " itemRotation") s.itemRotation.toBits (f32 (field n "itemRotation")).toBits
  check (tag ++ " revolverCritChanceBonus") s.revolverCritChanceBonus (int (field n "revolverCritChanceBonus"))
  check (tag ++ " inventory") (s.inventory.map fun x => (x.type, x.stack)) ((inventoryOf n).map fun x => (x.type, x.stack))

private def bowOf (n : Json) : IO Bow := do
  let some base := woodenBow | throw (IO.userError "Item.base 39 missing")
  check "Item.base 39 type/useAmmo/ranged" (base.stats.type.toNat, base.stats.useAmmo, base.stats.ranged) (nat (field n "type"), int (field n "useAmmo"), flag (field n "ranged"))
  -- main B: the prefixed bow comes from OriginalPlayerActions.bowFor (WeaponStats SetDefaults + Prefix), checked against
  -- every field the native item holds (the leaf replay copied these from native instead).
  let pre := int (field n "prefix")
  let some (bow, _) := OriginalPlayerActions.bowFor (nat (field n "type")).toUInt16 pre (UnifiedRandom.seed 0)
    | throw (IO.userError s!"bowFor {nat (field n "type")} prefix {pre}: none")
  check s!"bowFor prefix {pre} stats" (bow.stats.damage, bow.stats.useAnimation, bow.stats.useTime, bow.stats.reuseDelay,
      bow.stats.shootSpeed.toBits, bow.stats.knockBack.toBits, bow.stats.prefixId.toNat)
    (int (field n "damage"), int (field n "useAnimation"), int (field n "useTime"), int (field n "reuseDelay"),
      (f32 (field n "shootSpeed")).toBits, (f32 (field n "knockBack")).toBits, nat (field n "prefix"))
  check s!"bowFor shape" (bow.shoot, bow.useStyle, bow.autoReuse) (nat (field n "shoot"), nat (field n "useStyle"), flag (field n "autoReuse"))
  return bow

private def flagsOf (names : Array String) : AmmoFlags := {
  magicQuiver := names.contains "magicQuiver", ammoBox := names.contains "ammoBox", ammoPotion := names.contains "ammoPotion"
  huntressAmmoCost90 := names.contains "huntressAmmoCost90", chloroAmmoCost80 := names.contains "chloroAmmoCost80"
  ammoCost80 := names.contains "ammoCost80", ammoCost75 := names.contains "ammoCost75", archery := names.contains "archery" }

private def npcOf (n : Json) : Npc :=
  { active := flag (field n "active"), position := vec (field n "position"), velocity := vec (field n "velocity"), width := nat (field n "width"), height := nat (field n "height"), life := int (field n "life"), lifeMax := int (field n "lifeMax"), defense := int (field n "defense"), knockBackResist := f32 (field n "knockBackResist"), noGravity := flag (field n "noGravity"), noTileCollide := flag (field n "noTileCollide"), friendly := flag (field n "friendly"), dontTakeDamage := flag (field n "dontTakeDamage"), immortal := flag (field n "immortal"), takenDamageMultiplier := f32 (field n "takenDamageMultiplier"), immune := nat (field n "immune"), justHit := flag (field n "justHit") }

private def packColor (c : Array Int) : UInt32 :=
  c[0]!.toNat.toUInt32 ||| (c[1]!.toNat.toUInt32 <<< 8) ||| (c[2]!.toNat.toUInt32 <<< 16) ||| (c[3]!.toNat.toUInt32 <<< 24)

private def arena : Grid :=
  ⟨360, 290, fun _ y => if y ≥ 150 then { id := some 0 } else {}, fun id => { solid := id == 0 }⟩

private def arrowCheck (tag : String) (a : OriginalPlayerArrows.Arrow) (n : Json) : IO Unit := do
  check (tag ++ " arrow position/velocity") (bits a.position, bits a.velocity) (bits (vec (field n "position")), bits (vec (field n "velocity")))
  check (tag ++ " arrow fields") (a.damage, a.knockback.toBits, (a.owner : Int), (a.timeLeft : Int), (a.penetrate : Int), a.active, a.direction, a.rotation.toBits)
    (int (field n "damage"), (f32 (field n "knockBack")).toBits, int (field n "owner"), int (field n "timeLeft"),
      int (field n "penetrate"), flag (field n "active"), int (field n "direction"), (f32 (field n "rotation")).toBits)

/-- main B: `Projectile.slotGenerations` persists across cases (the game never resets it). -/
initialize generationsRef : IO.Ref (Array Nat) ← IO.mkRef (Array.replicate OriginalProjectiles.physicalSlots 0)

/-- The pool's `Projectile.Update` result for one slot, as the leaf's `Step`. -/
private def slotStep (ph : OriginalProjectiles.PhaseResult Unit (Option Npc)) (slot : Nat)
    (fallback : OriginalPlayerArrows.Arrow) : OriginalPlayerArrows.Step :=
  let arrow := match ph.pool.slots.getD slot none with
    | some (.woodenArrow a) => a
    | _ => fallback
  let base : OriginalPlayerArrows.Step := { arrow, random := ph.random, dustPool := ph.dustPool, text := ph.text }
  ph.events.foldl (fun st e => match e with
    | .arrow i dust hit ended => if i == slot then { st with dust, hit, ended } else st
    | _ => st) base

structure Totals where
  cases : Nat := 0
  frames : Nat := 0
  shots : Nat := 0
  blocked : Nat := 0
  samples : Nat := 0
  projectileTicks : Nat := 0

private def replayCase (c : Json) (t : Totals) : IO Totals := do
  let label := str (field c "label")
  let bow ← bowOf (field (field c "items") "bow")
  check (label ++ " AmmoSlotOrder_Default") (ammoOrder.map (Int.ofNat ·)) (ints (field c "ammoOrder"))
  let names := (arr (field c "flags")).map str
  let flags := flagsOf names
  let screen := ints (field c "screen")
  let frames := arr (field c "frames")
  let mut state := stateOf (field frames[0]! "before")
  let mut random := UnifiedRandom.seed (int (field c "seed"))
  let mut projRandom := UnifiedRandom.seed (int (field c "projSeed"))
  let mut arrow : Option OriginalPlayerArrows.Arrow := none
  let mut pool : OriginalForestGuideArrow.DustPool := { viewport := some ⟨⟨1750, 1820⟩, 1120, 704⟩ }
  -- the NPC as it stood before the first projectile phase (the case-level "target" is its final state)
  let firstPhase := field frames[0]! "projectilePhase"
  let mut npc : Option Npc := (field firstPhase "npcBefore").getObj?.toOption.map (fun _ => npcOf (field firstPhase "npcBefore"))
  let mut t := { t with cases := t.cases + 1 }
  let mut projPool : OriginalProjectiles.Pool Unit := { generations := ← generationsRef.get }
  for row in frames do
    let tag := s!"{label} frame {nat (field row "frame")}"
    let before := field row "before"
    stateCheck (tag ++ " before") state before
    check (tag ++ " player multipliers are the ResetEffects defaults")
      ((f32 (field before "rangedDamage")).toBits, (f32 (field before "arrowDamage")).toBits) ((1 : Float32).toBits, (1 : Float32).toBits)
    rngCheck (tag ++ " before") random (field row "rngBefore")
    let mouse := ints (field row "mouse")
    let frame : Frame := {
      controlUseItem := flag (field row "use"), ccd := names.contains "frozen", mouseX := mouse[0]!, mouseY := mouse[1]!
      screenPosition := ⟨Float32.ofInt screen[0]!, Float32.ofInt screen[1]!⟩, screenHeight := screen[3]!
      position := vec (field before "position"), width := nat (field before "width"), height := nat (field before "height")
      gfxOffY := f32 (field before "gfxOffY"), gravDir := f32 (field before "gravDir"), flags }
    let r := OriginalPlayerActions.useBow bow frame state random projPool 0
    let out := r.output
    projPool := r.pool
    -- the pool owns wooden arrows only: any other projectile type must come back as unsupportedSpawn
    check (tag ++ " unsupportedSpawn exactly for non-type-1 spawns")
      ((r.unsupportedSpawn.map (·.projectileType)), (r.launched.map (·.slot)).isSome)
      (match out.spawn with
        | some sp => if sp.projectileType == OriginalPlayerArrows.typeId then (none, true) else (some sp.projectileType, false)
        | none => (none, false))
    let raw := arr (field row "samples")
    let rawResult ← rawReplay tag random raw
    check (tag ++ " modeled RNG equals raw samples") out.random.state rawResult.state
    rngCheck (tag ++ " after") out.random (field row "rngAfter")
    stateCheck (tag ++ " after") out.state (field row "after")
    let spawned := arr (field row "spawned")
    match out.spawn with
    | some s =>
      check (tag ++ " projectile count") spawned.size 1
      let n := spawned[0]!
      check (tag ++ " projectile type") (s.projectileType : Int) (int (field n "type"))
      if s.projectileType == OriginalPlayerArrows.typeId then
        let k := field n "key"
        let some a := r.launched | throw (IO.userError s!"{tag}: useBow launched nothing")
        check (tag ++ " pool slot (NewProjectileSetup)") (a.slot : Int) (int (field n "whoAmI"))
        check (tag ++ " pool ProjectileKey") (a.key.spawner, a.key.index, a.key.generation)
          (nat (field k "spawner"), nat (field k "index"), nat (field k "generation"))
        arrowCheck (tag ++ " spawn") a n
        arrow := some a
      else
        let w := single (nat (field n "width") : Nat)
        let h := single (nat (field n "height") : Nat)
        check (tag ++ " spawn request") (bits ⟨s.launch.center.x - w * 0.5, s.launch.center.y - h * 0.5⟩, bits s.launch.velocity,
            s.launch.damage, s.launch.knockback.toBits)
          (bits (vec (field n "position")), bits (vec (field n "velocity")), int (field n "damage"), (f32 (field n "knockBack")).toBits)
      t := { t with shots := t.shots + 1 }
    | none => check (tag ++ " projectile count") spawned.size 0
    if out.startAttempt == some false then t := { t with blocked := t.blocked + 1 }
    state := out.state
    random := out.random
    t := { t with frames := t.frames + 1, samples := t.samples + raw.size }
    -- end-to-end: the same frame's projectile phase on the arrow BowUse launched
    if let some phase := (field row "projectilePhase").getObj?.toOption.map (fun _ => field row "projectilePhase") then
      rngCheck (tag ++ " projectile phase before") projRandom (field phase "rngBefore")
      let after := arr (field phase "arrowsAfter")
      match arrow with
      | some a =>
        if a.active then
          let targets : Array (Option OriginalPlayerArrows.Target) := match npc with
            | some n => #[none, none, some { npc := n, slime := true, dustAlpha := int (field (field c "target") "alpha"), dustColor := packColor (ints (field (field c "target") "color")) }]
            | none => #[]
          let ctx : OriginalPlayerArrows.Context := { grid := arena, shooter := { rangedCrit := int (field before "rangedCrit") } }
          let w : OriginalProjectiles.World Unit (Option Npc) := {
            targets := fun _ => targets, applyHit := fun _ hit => some hit.strike.npc
            updateOther := fun _ _ _ st r d => (none, st, r, d) }
          let ph := projPool.update ctx w npc projRandom pool
          projPool := ph.pool
          let step := slotStep ph a.slot a
          let raw := arr (field phase "samples")
          let r2 ← rawReplay (tag ++ " projectile") projRandom raw
          check (tag ++ " projectile RNG equals raw samples") step.random.state r2.state
          rngCheck (tag ++ " projectile phase after") step.random (field phase "rngAfter")
          check (tag ++ " projectile phase dust count") step.dust.size (arr (field phase "dust")).size
          arrowCheck (tag ++ " projectile phase") step.arrow after[0]!
          if let some hit := step.hit then
            npc := some hit.strike.npc
            check (tag ++ " npc life after hit") hit.strike.npc.life (int (field (field phase "npcAfter") "life"))
          arrow := some step.arrow
          projRandom := step.random
          pool := step.dustPool
          t := { t with projectileTicks := t.projectileTicks + 1 }
        else
          check (tag ++ " no live arrow") after.size 0
      | none =>
        check (tag ++ " no arrow yet") (arr (field phase "arrowsBefore")).size 0
        rngCheck (tag ++ " idle projectile phase") projRandom (field phase "rngAfter")
  generationsRef.set projPool.generations
  IO.println s!"{label}: {frames.size} frames"
  return t

def main (args : List String) : IO UInt32 := do
  let doc ← IO.ofExcept (Json.parse (← IO.FS.readFile (args.headD "native.json")))
  let mut t : Totals := {}
  for c in arr (field doc "cases") do
    t ← replayCase c t
  let n ← checks.get
  IO.println s!"PASS {t.cases} cases, {t.frames} ItemCheck frames, {t.shots} shots, {t.blocked} blocked starts, {t.samples} raw samples, {t.projectileTicks} end-to-end projectile ticks, {n} field checks"
  if let some (out : String) := args[1]? then
    IO.FS.writeFile out (Json.compress (Json.mkObj [("cases", t.cases), ("frames", t.frames), ("shots", t.shots),
      ("blocked", t.blocked), ("samples", t.samples), ("projectileTicks", t.projectileTicks), ("checks", n)]))
  return 0
