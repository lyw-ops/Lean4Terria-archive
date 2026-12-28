import Lean.Data.Json
import Lean4Terria.OriginalDungeonMechanic
import Lean4Terria.OriginalForestGuide
import Lean4Terria.OriginalTileRules

/-! Continuous desktop original runs of the rescued Mechanic (124) and the Guide (22) next to
dungeon enemies (`HurtProbe.cs` `town`, `combat_capture.py town`).

Each scenario seeds `Main.rand` once and runs the whole NPC phase every tick (resident in slot 5,
enemies after it). The first update of a bound Mechanic is the rescue: `rescueAmong` runs from the
original state before the update and the scenario seed, and must reproduce the state after the
update and the random table at `UpdateCollision`.

The Mechanic's town AI (it throws wrenches, projectile 582) is not ported, so later updates are
replayed per stage: the original position, velocity and direction at the `CheckLifeRegen` entry
(after AI, `immune[]` countdown and gravity) and the random table there, but the combat counters
(life, `friendlyRegen`, `immune[255]`) carried by Lean from the previous update and checked
against the original before they are used. `OriginalTownCombat.lifeRegen` and `hurt` must then
reproduce the state and random table at the `UpdateCollision` entry, the hit dust, gores, drops,
the tombstone projectile and the panic `ai[0]`/`ai[1]`. A killed resident continues through
`OriginalForestGuide.finishUpdate` (collision and frame), compared with the state after the
update. Each tick starts with empty dust, gore, item and projectile pools (the probe clears them). -/

open Lean Lean4Terria
open OriginalCollision (Vector Grid single)
open OriginalForestGuideArrow (DustPool)

private def arr (j : Json) : Array Json := j.getArr?.toOption.getD #[]
private def int (j : Json) : Int := j.getInt?.toOption.getD 0
private def nat (j : Json) : Nat := (int j).toNat
private def flag (j : Json) : Bool := j.getBool?.toOption.getD false
private def str (j : Json) : String := j.getStr?.toOption.getD ""
private def f32 (j : Json) : Float32 := Float32.ofBits (nat j).toUInt32
private def field (j : Json) (k : String) : Json := j.getObjValD k

private def vec (j : Json) : Vector :=
  let a := arr j
  ⟨f32 a[0]!, f32 a[1]!⟩

private def bits (v : Vector) : UInt32 × UInt32 := (v.x.toBits, v.y.toBits)

private def check [BEq α] [Repr α] (label : String) (a b : α) : Except String Unit := do
  unless a == b do throw s!"{label}: Lean {repr a}, original {repr b}"

private def grid : Grid :=
  { width := 360, height := 600
    tileAt := fun _ y => if y ≥ 151 then { id := some 44, wall := 96 } else { wall := 96 }
    rules := OriginalTileRules.collision }

private def table (j : Json) : Array Int32 × Nat :=
  ((arr (field j "table")).map (Int32.ofInt ∘ int), nat (field j "index"))

private def random (j : Json) : UnifiedRandom :=
  let (t, i) := table j
  ⟨t, i⟩

private def readBound (j : Json) : OriginalDungeonMechanic.HurtBound :=
  let f := field j
  let r := arr (f "targetRect")
  let body : OriginalGreenSlime.Slime := {
    active := flag (f "active"), position := vec (f "position"), velocity := vec (f "velocity")
    oldPosition := vec (f "oldPosition"), oldVelocity := vec (f "oldVelocity")
    width := nat (f "width"), height := nat (f "height"), life := int (f "life"), lifeMax := int (f "lifeMax")
    damage := int (f "damage"), defense := int (f "defense"), knockBackResist := f32 (f "knockBackResist")
    direction := int (f "direction"), directionY := int (f "directionY"), spriteDirection := int (f "spriteDirection")
    target := int (f "target"), oldTarget := int (f "oldTarget"), oldDirection := int (f "oldDirection")
    oldDirectionY := int (f "oldDirectionY"), targetRect := (int r[0]!, int r[1]!, int r[2]!, int r[3]!)
    timeLeft := int (f "timeLeft"), collideX := flag (f "collideX"), collideY := flag (f "collideY")
    justHit := flag (f "justHit"), netUpdate := flag (f "netUpdate"), stairFall := flag (f "stairFall")
    gfxOffY := f32 (f "gfxOffY"), stepSpeed := f32 (f "stepSpeed")
    immune := ((Array.replicate 256 0).set! 0 (int (f "immune"))).set! 255 (int (f "immune255")) }
  { bound := ⟨body⟩, friendlyRegen := int (f "friendlyRegen") }

private def readOther (j : Json) : OriginalTownCombat.Other :=
  let f := field j
  { slot := nat (f "slot"), typeId := int (f "netID"), active := flag (f "active"), friendly := flag (f "friendly")
    damage := int (f "damage"), position := vec (f "position"), width := nat (f "width"), height := nat (f "height") }

/-- The friendly NPC as `CheckLifeRegen` reads it, with the combat counters supplied by Lean. -/
private def readTarget (j : Json) (life friendlyRegen immune255 : Int) : OriginalTownCombat.Target :=
  let f := field j
  { typeId := int (f "type"), townNPC := flag (f "townNPC"), position := vec (f "position")
    velocity := vec (f "velocity"), width := nat (f "width"), height := nat (f "height"), life
    lifeMax := int (f "lifeMax"), damage := int (f "damage"), defense := int (f "defense")
    knockBackResist := f32 (f "knockBackResist"), direction := int (f "direction"), immune255, friendlyRegen }

private def compareDust (label : String) (lean : Array OriginalForestGuideArrow.DustParticle) (native : Json) :
    Except String Unit := do
  -- The dungeon enemies updated after the resident make their own dust (Dark Caster 172, ...);
  -- none of it is type 5 blood, which only the resident's HitEffect makes here.
  let native := (arr native).filter fun d => nat (field d "type") == 5
  check s!"{label} type 5 dust count" lean.size native.size
  for k in [:native.size] do
    let some p := lean[k]? | throw "missing dust"
    let n := native[k]!
    check s!"{label} dust {k}" (p.slot, p.request.typeId, bits p.position, bits p.velocity, p.scale.toBits, p.frame.x, p.frame.y)
      (nat (field n "slot"), nat (field n "type"), bits (vec (field n "position")), bits (vec (field n "velocity")),
       (f32 (field n "scale")).toBits, int (arr (field n "frame"))[0]!, int (arr (field n "frame"))[1]!)

private def tombstoneType (t : Nat) : Bool := t == 43 || (201 ≤ t && t ≤ 205) || (527 ≤ t && t ≤ 531)

/-- Every effect of a hit (or of no hit) against the original pools of the same tick. -/
private def compareEffects (label : String) (hit : Option OriginalTownCombat.Hit) (frame : Json) : Except String Unit := do
  let dust := (hit.map (·.dust)).getD #[]
  compareDust label dust (field frame "dust")
  let gores := arr (field frame "gores")
  let leanGores := (hit.map (·.gores)).getD #[]
  check s!"{label} gore count" leanGores.size gores.size
  for k in [:gores.size] do
    let some g := leanGores[k]? | throw "missing gore"
    let n := field gores[k]!
    check s!"{label} gore {k}" (g.typeId, bits g.position, bits g.velocity) (nat (n "type"), bits (vec (n "position")), bits (vec (n "velocity")))
  let drops := (hit.map (·.drops)).getD #[]
  let list := arr (field frame "drops")
  check s!"{label} drop count" drops.size list.size
  for k in [:list.size] do
    let some d := drops[k]? | throw "missing drop"
    let f := field list[k]!
    check s!"{label} drop {k}" (d.stack.item.toNat, d.stack.count, d.stack.prefixId.toNat, bits d.position, bits d.velocity)
      (nat (f "type"), nat (f "count"), nat (f "prefix"), bits (vec (f "position")), bits (vec (f "velocity")))
  let stones := (arr (field frame "projectiles")).filter fun p => tombstoneType (nat (field p "type"))
  match hit.bind (·.tombstone), stones[0]? with
  | none, none => pure ()
  | some t, some p =>
    check s!"{label} tombstones" stones.size 1
    let f := field p
    check s!"{label} tombstone" (t.typeId, bits t.position, bits t.velocity, int (f "owner"))
      (nat (f "type"), bits (vec (f "position") + ⟨single (nat (f "width")) / 2, single (nat (f "height")) / 2⟩), bits (vec (f "velocity")), 0)
    unless (str (f "text")).endsWith " was slain..." do throw s!"{label}: tombstone text {str (f "text")}"
  | t, p => throw s!"{label}: tombstone Lean {repr t}, original {p.map (·.compress)}"
  if hit.any (·.killed) then
    let rules := (arr (field frame "dropRules")).map fun r => (nat (field r "item"), nat (field r "denominator"))
    check s!"{label} NPCLoot rules reached" rules #[(4818, 8)]

/-- The combat fields at the `UpdateCollision` entry. -/
private def compareStage (label : String) (t : OriginalTownCombat.Target) (friendlyRegen : Int) (active : Bool)
    (hit : Option OriginalTownCombat.Hit) (j : Json) : Except String Unit := do
  let f := field j
  check s!"{label} life, friendlyRegen, immune[255], active" (t.life, friendlyRegen, t.immune255, active)
    (int (f "life"), int (f "friendlyRegen"), int (f "immune255"), flag (f "active"))
  check s!"{label} velocity" (bits t.velocity) (bits (vec (f "velocity")))
  check s!"{label} direction" t.direction (int (f "direction"))
  if let some hit := hit then
    let ai := arr (f "ai")
    let some panic := hit.panic | throw s!"{label}: town hit without the panic roll"
    check s!"{label} panic ai[0], ai[1]" ((1 : Float32).toBits, (single panic).toBits) ((f32 ai[0]!).toBits, (f32 ai[1]!).toBits)

private def residentKind (typeId : Int) : OriginalForestGuide.Kind := if typeId == 22 then .guide else .mechanic

/-- The killed resident entering `UpdateCollision`: the original state there, with the Lean
combat result (velocity, direction, inactive, panic walk). -/
private def killedResident (state : Json) (t : OriginalTownCombat.Target) (hit : OriginalTownCombat.Hit) (before : Json) :
    OriginalForestGuide.Resident :=
  let f := field state
  let kind := residentKind t.typeId
  let home := arr (f "homeTile")
  { kind, name := str (f "givenName"), position := t.position, homeTile := (int home[0]!, int home[1]!)
    homeless := flag (f "homeless"), active := false, velocity := t.velocity, oldVelocity := vec (f "oldVelocity")
    oldPosition := vec (f "oldPosition"), direction := t.direction, directionY := int (f "directionY")
    spriteDirection := int (f "spriteDirection")
    frameRow := nat (field before "frameY") / (if kind == .mechanic then 58 else 56)
    frameCounter := (f32 (field before "frameCounter")).toFloat, target := int (f "target")
    activity := .walking, timer := single ((hit.panic).getD 0), collideX := flag (f "collideX")
    collideY := flag (f "collideY"), stairFall := flag (f "stairFall"), gfxOffY := f32 (f "gfxOffY")
    stepSpeed := f32 (f "stepSpeed"), life := t.life, friendlyRegen := 0, hostileImmunity := t.immune255.toNat }

private def compareAfterDeath (label : String) (n : OriginalForestGuide.Resident) (j : Json) : Except String Unit := do
  let f := field j
  check s!"{label} after death: active, life" (n.active, n.life) (flag (f "active"), int (f "life"))
  check s!"{label} after death: position" (bits n.position) (bits (vec (f "position")))
  check s!"{label} after death: velocity" (bits n.velocity) (bits (vec (f "velocity")))
  check s!"{label} after death: old position/velocity" (bits n.oldPosition, bits n.oldVelocity)
    (bits (vec (f "oldPosition")), bits (vec (f "oldVelocity")))
  check s!"{label} after death: collision" (n.collideX, n.collideY) (flag (f "collideX"), flag (f "collideY"))
  check s!"{label} after death: frame, counter, sprite" (n.textureFrame.2.1, n.frameCounter.toFloat32.toBits, n.spriteDirection)
    (nat (f "frameY"), (f32 (f "frameCounter")).toBits, int (f "spriteDirection"))

structure Counts where
  updates : Nat := 0
  regens : Nat := 0
  hits : Nat := 0
  deaths : Nat := 0
  rescueDeaths : Nat := 0
  tombstones : Nat := 0
  dust : Nat := 0
  gores : Nat := 0
  drops : Nat := 0
  immuneBlocked : Nat := 0
  immuneExpiryHits : Nat := 0
  guideBoundaries : Nat := 0
  liveGoreDeaths : Nat := 0
  attackers : Array Int := #[]
  -- Negative controls (number of original updates each one gets wrong / number tried).
  plusSix : Nat × Nat := (0, 0)
  guideAs124 : Nat × Nat := (0, 0)
  stayAtDeath : Nat × Nat := (0, 0)
  noTombstone : Nat × Nat := (0, 0)
  oldRescue : Nat × Nat := (0, 0)

private def bump (p : Nat × Nat) (miss : Bool) : Nat × Nat := (p.1 + (if miss then 1 else 0), p.2 + 1)

def main (args : List String) : IO Unit := do
  let [path, namesPath] := args | throw (IO.userError "expected the town capture and the Mechanic name list")
  let data := field (← IO.ofExcept (Json.parse (← IO.FS.readFile path))) "result"
  let names := (arr (← IO.ofExcept (Json.parse (← IO.FS.readFile namesPath)))).map str
  let rule := (arr (field data "rules124"))[0]!
  unless str (field rule "name") == "CommonDrop" && nat (field (field rule "fields") "itemId") == 4818 &&
      nat (field (field rule "fields") "chanceDenominator") == 8 && (arr (field data "rules124")).size == 1 do
    throw (IO.userError s!"unexpected type 124 drop rules {(field data "rules124").compress}")
  let slimeWorld : OriginalGreenSlime.World :=
    { grid, worldSurface := 115, rockLayer := 170, screenWidth := 1120, screenHeight := 704 }
  let townWorld : OriginalForestGuide.World := { grid, dungeon := (0, 0), players := #[], dayTime := true }
  let mut c : Counts := {}
  for s in arr (field data "scenarios") do
    let sid := nat (field s "id")
    let resident := int (field s "resident")
    let hardcore := flag (field s "hardcore")
    let loot : OriginalCombat.Loot.Context :=
      { grid := some grid, needsLife := int (field s "playerLife") < 100, needsMana := int (field s "playerMana") < 20 }
    let effects (pool : DustPool) : OriginalTownCombat.Effects := { dustPool := pool, loot, allHardcore := hardcore }
    -- Lean's combat counters after the previous update: life, friendlyRegen, immune[255].
    let mut carry : Option (Int × Int × Int) := none
    for frame in arr (field s "frames") do
      let tick := nat (field frame "tick")
      let label := s!"scenario {sid} ({str (field s "name")}) tick {tick}"
      -- NPCs in lower slots update first (a Dark Caster's water sphere can take slot 0), so their
      -- dust of this tick already holds the first pool slots: those before the first blood dust.
      let earlier := ((arr (field frame "dust")).find? (fun d => nat (field d "type") == 5)).map (fun d => nat (field d "slot"))
      let pool : DustPool := { capacity := 6000, viewport := some ⟨⟨1750, 1980⟩, 1120, 704⟩
                               occupied := Array.replicate (earlier.getD 0) true }
      let regen := field frame "regenEntry"
      let entry := field regen "state"
      let collision := field frame "collisionEntry"
      let others := (arr (field regen "others")).map readOther |>.filter (·.slot != 5)
      let after := field frame "after"
      c := { c with updates := c.updates + 1 }
      if tick == 1 && resident == 123 then
        -- The rescue update, from the scenario seed (slot 5 is the first NPC updated).
        let h := readBound (field frame "before")
        let (t, i) := (UnifiedRandom.seed (int (field s "seed"))).state
        let player : OriginalGreenSlime.Player :=
          { index := 0, position := vec (field (field frame "player") "position") }
        let step := OriginalDungeonMechanic.rescueAmong slimeWorld player 5 others names ⟨t, i⟩ h pool loot hardcore
        if let some why := step.unsupported then throw (IO.userError s!"{label}: {why}")
        let r := step.resident
        let f := field after
        IO.ofExcept ((do
          check s!"{label} rescue name, life, friendlyRegen, immune[255], active" (r.name, r.life, r.friendlyRegen, r.hostileImmunity, r.active)
            (str (f "givenName"), int (f "life"), nat (f "friendlyRegen"), nat (f "immune255"), flag (f "active"))
          check s!"{label} rescue position/velocity" (bits r.position, bits r.velocity) (bits (vec (f "position")), bits (vec (f "velocity")))
          check s!"{label} rescue direction/target/home" (r.direction, r.target, r.homeTile)
            (int (f "direction"), int (f "target"), (int (arr (f "homeTile"))[0]!, int (arr (f "homeTile"))[1]!))
          check s!"{label} rescue random table at UpdateCollision" (step.rng.table, step.rng.inext) (table (field collision "rng"))
          compareEffects label step.hit frame).mapError IO.userError)
        if let some hit := step.hit then
          c := { c with hits := c.hits + 1, dust := c.dust + hit.dust.size, gores := c.gores + hit.gores.size
                        drops := c.drops + hit.drops.size
                        attackers := c.attackers.push (((others.find? (·.slot == hit.attacker)).map (·.typeId)).getD 0) }
          if hit.killed then
            c := { c with deaths := c.deaths + 1, rescueDeaths := c.rescueDeaths + 1
                          tombstones := c.tombstones + (if hit.tombstone.isSome then 1 else 0) }
            let live := OriginalDungeonMechanic.rescueAmong slimeWorld player 5 others names ⟨t, i⟩ h pool loot hardcore
              (goreContext := some (grid, {}))
            IO.ofExcept ((do
              check s!"{label} live gore pool random table" (live.rng.table, live.rng.inext) (table (field collision "rng"))
              compareEffects s!"{label} (live gore pool)" live.hit frame).mapError IO.userError)
            c := { c with liveGoreDeaths := c.liveGoreDeaths + 1 }
            if hardcore then
              let control := OriginalDungeonMechanic.rescueAmong slimeWorld player 5 others names ⟨t, i⟩ h pool loot false
              c := { c with noTombstone := bump c.noTombstone ((control.rng.table, control.rng.inext) != table (field collision "rng")) }
        -- The previous rescue (no counters, no regeneration, no hit).
        let (old, oldRng) := OriginalDungeonMechanic.rescue slimeWorld player h.bound names ⟨t, i⟩
        c := { c with oldRescue := bump c.oldRescue ((old.life, old.active, old.friendlyRegen, old.hostileImmunity) !=
            (int (f "life"), flag (f "active"), nat (f "friendlyRegen"), nat (f "immune255")) ||
            (oldRng.table, oldRng.inext) != table (field collision "rng")) }
        carry := some (r.life, r.friendlyRegen, r.hostileImmunity)
        unless r.active do break
        continue
      -- Stage replay: the counters come from Lean, checked against the original first.
      let (life, friendlyRegen, immune255) := match carry with
        | some (life, regen, immune) => (life, regen, max 0 (immune - 1))
        | none => (int (field entry "life"), int (field entry "friendlyRegen"), int (field entry "immune255"))
      IO.ofExcept ((check s!"{label} counters carried into CheckLifeRegen" (life, friendlyRegen, immune255)
        (int (field entry "life"), int (field entry "friendlyRegen"), int (field entry "immune255"))).mapError IO.userError)
      let target := readTarget entry life friendlyRegen immune255
      let regenerated := OriginalTownCombat.lifeRegen target
      if regenerated.life > target.life then c := { c with regens := c.regens + 1 }
      let rng := random (field regen "rng")
      -- Negative control: every resident regenerating like the Guide (+6), or like type 124 (+1).
      -- `regenerated` is checked against the original below (friendlyRegen directly, life after the hit).
      let wrong := OriginalTownCombat.lifeRegen { target with typeId := if target.typeId == 22 then 124 else 22 }
      let regenMiss := (wrong.life, wrong.friendlyRegen) != (regenerated.life, regenerated.friendlyRegen)
      if target.typeId == 22 then
        if target.life < target.lifeMax then c := { c with guideAs124 := bump c.guideAs124 regenMiss }
      else if target.life < target.lifeMax then c := { c with plusSix := bump c.plusSix regenMiss }
      match OriginalTownCombat.hurt 5 others (effects pool) pool rng regenerated with
      | .error why =>
        -- The Guide's death (NPCLuck, Guide drops) is a reported boundary.
        unless target.typeId == 22 && int (field after "life") ≤ 0 && !flag (field after "active") do
          throw (IO.userError s!"{label}: {why}")
        c := { c with guideBoundaries := c.guideBoundaries + 1 }
        break
      | .ok (struck, hit, _, rng') =>
        let active := !hit.any (·.killed)
        IO.ofExcept ((do
          compareStage label struck regenerated.friendlyRegen active hit (field collision "state")
          check s!"{label} random table at UpdateCollision" rng'.state (table (field collision "rng"))
          compareEffects label hit frame).mapError IO.userError)
        -- Immunity: the same update without `immune[255]` would have been hit (a wrong extra hit).
        if immune255 != 0 then
          if let .ok (_, some _, _, _) := OriginalTownCombat.hurt 5 others (effects pool) pool rng { regenerated with immune255 := 0 } then
            c := { c with immuneBlocked := c.immuneBlocked + 1 }
        let expiring := carry.any fun (_, _, immune) => immune == 1
        carry := some (struck.life, regenerated.friendlyRegen, struck.immune255)
        let some hit := hit | continue
        let attacker := ((others.find? (·.slot == hit.attacker)).map (·.typeId)).getD 0
        c := { c with hits := c.hits + 1, dust := c.dust + hit.dust.size, gores := c.gores + hit.gores.size
                      drops := c.drops + hit.drops.size, attackers := c.attackers.push attacker
                      immuneExpiryHits := c.immuneExpiryHits + (if expiring then 1 else 0) }
        unless hit.killed do continue
        c := { c with deaths := c.deaths + 1, tombstones := c.tombstones + (if hit.tombstone.isSome then 1 else 0) }
        -- The same death through the live gore pool the main path now keeps (`goreContext`).
        match OriginalTownCombat.hurt 5 others { effects pool with goreContext := some (grid, {}) } pool rng regenerated with
        | .ok (_, some live, _, liveRng) =>
          IO.ofExcept ((do
            check s!"{label} live gore pool random table" liveRng.state (table (field collision "rng"))
            compareEffects s!"{label} (live gore pool)" (some live) frame
            let some gorePool := live.gorePool | throw s!"{label}: no gore pool returned"
            check s!"{label} live gore slots" ((gorePool.particles.toList.take 5).map (fun (p : OriginalGore.Particle) => p.active)) [true, true, true, true, true]).mapError IO.userError)
          c := { c with liveGoreDeaths := c.liveGoreDeaths + 1 }
        | _ => throw (IO.userError s!"{label}: the live gore pool path lost the death")
        let n := OriginalForestGuide.finishUpdate townWorld (killedResident (field collision "state") struck hit (field frame "before"))
        IO.ofExcept ((compareAfterDeath label n after).mapError IO.userError)
        c := { c with stayAtDeath := bump c.stayAtDeath (bits struck.position != bits (vec (field after "position"))) }
        if hardcore then
          match OriginalTownCombat.hurt 5 others { effects pool with allHardcore := false } pool rng regenerated with
          | .ok (_, _, _, control) => c := { c with noTombstone := bump c.noTombstone (control.state != table (field collision "rng")) }
          | .error _ => c := { c with noTombstone := bump c.noTombstone true }
        break
  IO.println s!"PASS {c.updates} original resident updates in {(arr (field data "scenarios")).size} scenarios: \
    {c.hits} hostile hits (attacker types {c.attackers}), {c.regens} regeneration ticks, {c.deaths} deaths \
    ({c.rescueDeaths} in the rescue update, {c.tombstones} tombstone projectiles), {c.dust} type 5 dust, {c.gores} gores, \
    {c.drops} drops, {c.immuneBlocked} contacts blocked by immune[255] and {c.immuneExpiryHits} hits in the update it expires, {c.guideBoundaries} Guide death boundary; \
    {c.liveGoreDeaths} deaths also through the live gore pool; \
    random table at every UpdateCollision entry"
  IO.println s!"  negative controls (misses/tried): Mechanic +6 regen {c.plusSix}, Guide as type 124 (+1) {c.guideAs124}, \
    ignoring immune[255] adds {c.immuneBlocked} hits, staying at the death spot {c.stayAtDeath}, no tombstone on a Hardcore death \
    {c.noTombstone}, previous rescue {c.oldRescue}"
