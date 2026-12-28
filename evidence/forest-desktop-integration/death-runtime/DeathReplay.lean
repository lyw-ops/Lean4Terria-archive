import Lean.Data.Json
import Lean4Terria.OriginalSession
import Lean4Terria.OriginalFraming

/-! Strict replay linked from the current production application's response file.
Only declared world/inventory/input/camera fixtures initialize the model. Every
subsequent player, item, NPC, lighting and RNG observation is an assertion; no
recorded per-tick original state is fed into the production session. -/

open Lean Lean4Terria
open OriginalCollision (Vector)

private def arr (j : Json) : Array Json := j.getArr?.toOption.getD #[]
private def int (j : Json) : Int := j.getInt?.toOption.getD 0
private def nat (j : Json) : Nat := (int j).toNat
private def flag (j : Json) : Bool := j.getBool?.toOption.getD (int j != 0)
private def f32 (j : Json) : Float32 := Float32.ofBits (nat j).toUInt32
private def field (j : Json) (name : String) : Json := j.getObjValD name
private def str (j : Json) : String := j.getStr?.toOption.getD ""

private def vec (j : Json) : Vector :=
  let a := arr j
  ⟨f32 a[0]!, f32 a[1]!⟩

private def bits (v : Vector) : UInt32 × UInt32 := (v.x.toBits, v.y.toBits)

private def check [BEq α] [Repr α] (label : String) (actual expected : α) : IO Unit := do
  unless actual == expected do
    throw (IO.userError s!"MISMATCH {label}: Lean {repr actual}, original {repr expected}")

private def table (j : Json) : Array Int := (arr (field j "table")).map int

/-- Known-difference classes that `--tolerate` lets the replay record and continue past.
Each one is reported with its first tick and its count; nothing else is ever skipped. -/
structure Tolerance where
  classes : List String := []
  seen : Array (String × String × Nat) := #[]

private def soft [BEq α] [Repr α] (log : IO.Ref Tolerance) (kind label : String) (actual expected : α) : IO Unit := do
  unless actual == expected do
    let message := s!"MISMATCH {label}: Lean {repr actual}, original {repr expected}"
    let state ← log.get
    unless state.classes.contains kind do throw (IO.userError (message ++ s!" [class {kind}]"))
    match state.seen.findIdx? (·.1 == kind) with
    | some index => log.set { state with seen := state.seen.modify index fun (k, first, n) => (k, first, n + 1) }
    | none => log.set { state with seen := state.seen.push (kind, message, 1) }

private def netId : OriginalCombat.Actor → Int
  | .angryBones enemy => enemy.netId
  | .greenSlime slime => slime.netId
  | actor => actor.typeId

private def positionOf : OriginalCombat.Actor → Option Vector
  | .angryBones e => some e.body.position
  | .darkCaster e => some e.body.position
  | .cursedSkull e => some e.body.position
  | .dungeonSlime s => some s.position
  | .greenSlime s => some s.position
  | .boundMechanic m _ => some m.body.position
  | .oldShakingChest m => some m.body.position
  | .dungeonSpikeBall m => some m.body.position
  | .townResident r _ => some r.position
  | .skeletronPart p => some p.position
  | .nightEnemy e => some e.body.position
  | _ => none

private def stackOf (item count : Nat) : Option OriginalItems.Stack :=
  if item == 0 || count == 0 then none else some (OriginalItems.Stack.ofItem item.toUInt16 count)

private def setSlot (state : OriginalSession.State) (slot item count : Nat) : OriginalSession.State :=
  -- slots 50..57 are the coin and ammo slots of the same `Player.inventory`
  if slot < state.inventory.size then { state with inventory := state.inventory.set! slot (stackOf item count) }
  else { state with coinAndAmmo :=
    (if state.coinAndAmmo.size < 8 then Array.replicate 8 none else state.coinAndAmmo).set! (slot - state.inventory.size) (stackOf item count) }

private def slotPair (slot : Option OriginalItems.Stack) : Nat × Nat :=
  match slot with
  | some stack => (stack.item.toNat, stack.count)
  | none => (0, 0)

private def has (j : Json) (name : String) : Bool := field j name != Json.null

private def compareTexts (tag : String) (state : OriginalCombatText.State) (expected : Json) : IO Unit := do
  let rows := arr expected
  check (tag ++ " shared text capacity") rows.size OriginalCombatText.capacity
  for i in [:OriginalCombatText.capacity] do
    let actual := state.slots.getD i {}
    let row := rows[i]!
    let label := tag ++ s!" text slot {i}"
    check (label ++ " retained fields")
      (actual.active,actual.text,actual.lifeTime,actual.alphaDir,actual.crit,actual.dot)
      (flag (field row "active"),str (field row "text"),int (field row "lifeTime"),
        int (field row "alphaDir"),flag (field row "crit"),flag (field row "dot"))
    check (label ++ " Float32 bits")
      #[actual.position.x.toBits,actual.position.y.toBits,actual.velocity.x.toBits,actual.velocity.y.toBits,
        actual.alpha.toBits,actual.scale.toBits,actual.rotation.toBits]
      #[(f32 (arr (field row "position"))[0]!).toBits,(f32 (arr (field row "position"))[1]!).toBits,
        (f32 (arr (field row "velocity"))[0]!).toBits,(f32 (arr (field row "velocity"))[1]!).toBits,
        (f32 (field row "alpha")).toBits,(f32 (field row "scale")).toBits,(f32 (field row "rotation")).toBits]
    let c := actual.color
    let packed : UInt32 := c.r.toUInt32 ||| (c.g.toUInt32 <<< 8) ||| (c.b.toUInt32 <<< 16) ||| (c.a.toUInt32 <<< 24)
    check (label ++ " color") packed (nat (field row "color")).toUInt32

/-- All active modeled slots, irrespective of their lifecycle owner. -/
private def activeDust (state : OriginalSession.State) : Array OriginalForestGuideArrow.DustParticle :=
  (state.combat.guideDust ++ state.combat.manaDust.map (·.allocation) ++
    (state.combat.manaRefillDust.filterMap fun p => if p.active then some p.allocation else none)).qsort
      (fun a b => a.slot < b.slot)

/-- outer-weather supplement: the water dust cohort (rain splashes), every recorded field. -/
private def compareWaterDust (tag : String) (state : OriginalSession.State) (rows : Array Json) : IO Unit := do
  let water := state.combat.waterDust.filter (·.dust.active)
  check (tag ++ " active water dust slots") (water.map (·.slot)) (rows.map fun p => nat (field p "slot"))
  for (o, n) in water.zip rows do
    let d := o.dust
    let label := tag ++ s!" water dust slot {o.slot}"
    check (label ++ " type, position, velocity, scale, rotation, alpha, flags, fadeIn, color, frame, GetAlpha White")
      (d.typeId, bits d.position, bits d.velocity, d.scale.toBits, d.rotation.toBits, d.alpha,
        (d.noGravity, d.noLight, d.firstFrame, d.customDataNull, d.shaderNull), d.fadeIn.toBits, d.color,
        #[d.frame.x, d.frame.y, d.frame.w, d.frame.h], OriginalWaterDust.getAlpha d 0xFFFFFFFF)
      (nat (field n "type"), bits (vec (field n "position")), bits (vec (field n "velocity")),
        (f32 (field n "scale")).toBits, (f32 (field n "rotation")).toBits, int (field n "alpha"),
        (flag (field n "noGravity"), flag (field n "noLight"), flag (field n "firstFrame"),
          flag (field n "customDataNull"), flag (field n "shaderNull")),
        (f32 (field n "fadeIn")).toBits, (nat (field n "color")).toUInt32, (arr (field n "frame")).map int,
        (nat (field n "getAlphaWhite")).toUInt32)

private def compareDust (tag : String) (state : OriginalSession.State) (expected : Json) : IO Unit := do
  let actual := activeDust state
  let waterSlots := (state.combat.waterDust.filter (·.dust.active)).map (·.slot)
  let all := arr (field expected "dust")
  compareWaterDust tag state (all.filter fun p => waterSlots.contains (nat (field p "slot")))
  let rows := all.filter fun p => !waterSlots.contains (nat (field p "slot"))
  check (tag ++ " active dust slots") (actual.map (·.slot)) (rows.map fun p => nat (field p "slot"))
  for index in [:rows.size] do
    let some d := actual[index]? | throw (IO.userError s!"{tag}: missing modeled dust index {index}")
    let n := rows[index]!
    let label := tag ++ s!" dust slot {d.slot}"
    check (label ++ " type/active") (d.request.typeId, true) (nat (field n "type"), flag (field n "active"))
    check (label ++ " position") (bits d.position) (bits (vec (field n "position")))
    check (label ++ " velocity") (bits d.velocity) (bits (vec (field n "velocity")))
    check (label ++ " scale/rotation") (d.scale.toBits,d.rotation.toBits)
      ((f32 (field n "scale")).toBits,(f32 (field n "rotation")).toBits)
    check (label ++ " frame") #[d.frame.x,d.frame.y,d.frame.w,d.frame.h] ((arr (field n "frame")).map int)
    let mana := state.combat.manaDust.find? (·.slot == d.slot)
    check (label ++ " alpha/noGravity") ((mana.map (·.alpha)).getD d.request.alpha,d.noGravity)
      (int (field n "alpha"),flag (field n "noGravity"))
    if let some p := mana then
      let c := p.color
      let packed : UInt32 := c.r.toUInt32 ||| (c.g.toUInt32 <<< 8) ||| (c.b.toUInt32 <<< 16) ||| (c.a.toUInt32 <<< 24)
      check (label ++ " live mana fields")
        (p.noLight,p.firstFrame,p.fadeIn.toBits,packed,!p.customPlayer,true)
        (flag (field n "noLight"),flag (field n "firstFrame"),(f32 (field n "fadeIn")).toBits,
          (nat (field n "color")).toUInt32,flag (field n "customDataNull"),flag (field n "shaderNull"))
      let c := p.getAlpha
      let packed : UInt32 := c.r.toUInt32 ||| (c.g.toUInt32 <<< 8) ||| (c.b.toUInt32 <<< 16) ||| (c.a.toUInt32 <<< 24)
      check (label ++ " mana GetAlpha White") packed (nat (field n "getAlphaWhite")).toUInt32
    -- These are the closed birth contracts of the supported ordinary29/242/45
    -- variants, rather than fields the common allocation structure can mutate.
    if d.request.typeId == 29 || d.request.typeId == 242 || d.request.typeId == 45 ||
        OriginalForestGuideArrow.supportsBasicGround d.request.typeId ||
        OriginalSnowIceDust.supports d.request.typeId then
      check (label ++ " closed birth fields")
        (d.request.typeId == 45,0,0,true,true)
        (flag (field n "noLight"),nat (field n "fadeIn"),nat (field n "color"),
          flag (field n "customDataNull"),flag (field n "shaderNull"))
      let alpha := if d.request.typeId == 45 then
          OriginalManaRefillEffects.Particle.getAlpha {dust := d} 0xffffffff
        else if OriginalHeldItemLight.handlesDust d.request.typeId then
          OriginalHeldItemLight.dustAlpha d 0xffffffff
        else (d.drawColors 0xffffffff).1
      -- Dust helpers use RGBA; the original Color.PackedValue is ABGR.
      let mask : UInt32 := 255
      let packed : UInt32 := ((alpha >>> 24) &&& mask) ||| (((alpha >>> 16) &&& mask) <<< 8) |||
        (((alpha >>> 8) &&& mask) <<< 16) ||| ((alpha &&& mask) <<< 24)
      check (label ++ " GetAlpha White") packed (nat (field n "getAlphaWhite")).toUInt32

private def compareItemPhysics (tag : String) (state : OriginalSession.State) (snapshot : Json) : IO Unit := do
  if !has snapshot "items" then return
  let rows := arr (field snapshot "items")
  let actualSlots := state.worldItems.zipIdx.filterMap fun (drop,slot) => if drop.isSome then some slot else none
  check (tag ++ " physical item slots") actualSlots (rows.map fun p => nat (field p "slot"))
  for row in rows do
    let slot := nat (field row "slot")
    let some drop := (state.worldItems[slot]?).join | throw (IO.userError s!"{tag}: missing item slot {slot}")
    let label := tag ++ s!" physical item {slot}"
    check (label ++ " type/stack") (drop.stack.item.toNat,drop.stack.count)
      (nat (field row "type"),nat (field row "stack"))
    check (label ++ " position") (bits drop.position) (bits (vec (field row "position")))
    check (label ++ " velocity") (bits drop.velocity) (bits (vec (field row "velocity")))
    check (label ++ " width/height") (16,16) (nat (field row "width"),nat (field row "height"))
    check (label ++ " age/delays/grab")
      (drop.age,drop.delays.grabDelay,drop.delays.enemyGrabDelay,drop.beingGrabbed)
      (nat (field row "timeSinceItemSpawned"),nat (field row "grabDelayTime"),
        nat (field row "enemyGrabDelayTime"),flag (field row "beingGrabbed"))
    check (label ++ " wet flags/count")
      (drop.liquid.wet,drop.liquid.lavaWet,drop.liquid.honeyWet,drop.liquid.shimmerWet,drop.liquid.wetCount)
      (flag (field row "wet"),flag (field row "lavaWet"),flag (field row "honeyWet"),
        flag (field row "shimmerWet"),nat (field row "wetCount"))

private def compareItemSounds (tag : String) (state : OriginalSession.State) (events : Array Json) : IO Unit := do
  let selected := events.filter fun e =>
    str (field e "phase") == "beforePlayer" &&
      (str (field e "kind") == "soundRequest" || str (field e "kind") == "soundReturn")
  let mut pending : List Json := []
  let mut requests : Array Json := #[]
  let mut played : Array Json := #[]
  for event in selected do
    if str (field event "kind") == "soundRequest" then pending := event :: pending else
      let request := pending.headD Json.null
      pending := pending.drop 1
      let type := nat (field request "type")
      if type == 0 || type == 7 || type == 21 || type == 38 ||
          (type == 2 && #[1,48,49,50].contains (nat (field request "style"))) then
        requests := requests.push request
        if flag (field event "played") then played := played.push event
  let model := state.tileHitEffects
  let actualRequests := state.pickupSoundRequests ++ (model.map (·.soundRequests)).getD #[]
  check (tag ++ " ordered item/tile sound requests")
    (actualRequests.map fun s => (s.typeId,s.x,s.y,s.style,s.volumeScale.toBits,s.pitchOffset.toBits))
    (requests.map fun s => (nat (field s "type"),int (field s "x"),int (field s "y"),nat (field s "style"),
      (f32 (field s "volume")).toBits,(f32 (field s "pitch")).toBits))
  let actualSounds := state.pickupSounds ++ (model.map (·.resolvedSounds)).getD #[]
  let asset := fun (s : OriginalTileHitEffects.PlayedSound) =>
    if s.request.typeId == 0 then s!"SoundDig:{s.variation}"
    else if s.request.typeId == 7 then "SoundGrab"
    else if s.request.typeId == 21 then s!"SoundTink:{s.variation}"
    else if s.request.typeId == 38 then s!"SoundCoin:{s.variation}"
    else if s.request.style == 1 then
      s!"SoundItem:{if s.variation == 0 then 1 else if s.variation == 1 then 18 else 19}"
    else s!"SoundItem:{s.variation}"
  check (tag ++ " resolved item/tile sound assets/volume/pan/pitch")
    (actualSounds.map fun s => (asset s,s.volume.toBits,s.pan.toBits,s.pitch.toBits))
    (played.map fun s => (str (field s "asset"),(f32 (field s "volume")).toBits,
      (f32 (field s "pan")).toBits,(f32 (field s "pitch")).toBits))

/-- hurt supplement: every `Player.Hurt` sound of this update. The original's canonical request is
compared with the session's record field by field, together with the local player's `statLife` at
the moment of the request (signed: negative for a lethal hit) and the resolved instance.
Coverage supplement (Root, 2026-11-19), each from the production record of the very call:
`Main.rand` (56 entries and cursor) at the engine entry and at its return; `SoundStyle._random`
(56 entries and cursor) at the entry, which is after `GetRandomPitch`; and the ordered device
operations with instance identities. `bound` is ONE injective map from the session's instance
references to the original's instance ids for the whole run: a reference is bound at its creation
(or declared by the fixture) and never rebound, so a Stop of the wrong instance, a missing Stop
or a lost slot cannot be hidden by renaming. -/
private def compareHurts (tag : String) (state : OriginalSession.State) (events : Array Json)
    (bound : IO.Ref (Array (Nat × Nat))) : IO Nat := do
  let selected := events.filter fun e =>
    str (field e "phase") == "beforePlayer" &&
      (str (field e "kind") == "soundRequest" || str (field e "kind") == "soundReturn")
  let mut pending : List Json := []
  let mut requests : Array Json := #[]
  let mut returns : Array Json := #[]
  for event in selected do
    if str (field event "kind") == "soundRequest" then pending := event :: pending else
      let request := pending.headD Json.null
      pending := pending.drop 1
      let type := nat (field request "type")
      if type == 1 || type == 20 || (type == 42 && nat (field request "style") == 317) then
        requests := requests.push request
        returns := returns.push event
  let called := state.hurts.filterMap fun h => h.request.map fun s => (h,s)
  -- Captures made before the recorder logged the local player's life compare the request alone.
  let withLife := requests.all (has · "localLife")
  check (tag ++ " Hurt sound requests (type, x, y, style, volumeScale bits, pitchOffset bits, statLife at the request)")
    (called.map fun (h,s) =>
      (s.typeId,s.x,s.y,s.style,s.volumeScale.toBits,s.pitchOffset.toBits,if withLife then h.lifeAtSound else 0))
    (requests.map fun s => (nat (field s "type"),int (field s "x"),int (field s "y"),nat (field s "style"),
      (f32 (field s "volume")).toBits,(f32 (field s "pitch")).toBits,if withLife then int (field s "localLife") else 0))
  let asset := fun (start : OriginalPlayerHurtEffects.Start) =>
    let s := start.sound
    if s.request.typeId == 1 then s!"SoundPlayerHit:{s.variation}"
    else if s.request.typeId == 20 then s!"SoundFemaleHit:{s.variation}"
    -- the recorder names an instance's asset by the LegacySoundPlayer array that holds it
    else if start.slotKey == "trackable:317" then "TrackableSounds:317"
    else start.asset
  check (tag ++ " Hurt sounds heard (asset, volume, pan, pitch bits)")
    (called.map fun (h,_) => h.played.map fun start =>
      (asset start,start.sound.volume.toBits,start.sound.pan.toBits,start.sound.pitch.toBits))
    (returns.map fun r => if flag (field r "played") then
        some (str (field r "asset"),(f32 (field r "volume")).toBits,(f32 (field r "pan")).toBits,(f32 (field r "pitch")).toBits)
      else none)
  let stream := fun (r : Option UnifiedRandom) => r.map fun r => (r.state.2,r.state.1.map Int32.toInt)
  let native := fun (j : Json) => if j == Json.null then none else some (nat (field j "index"),table j)
  let hasOps := events.any fun e => str (field e "kind") == "audioOp"
  for ((h,_),i) in called.zipIdx do
    let request := requests[i]!
    let answer := returns[i]!
    check (tag ++ s!" Hurt {i}: Main.rand cursor and 56 entries at the sound engine entry")
      (stream h.randomBefore) (native (field request "random"))
    check (tag ++ s!" Hurt {i}: Main.rand cursor and 56 entries at the sound engine return")
      (stream h.randomAfter) (native (field answer "random"))
    if has request "styleRandom" then
      check (tag ++ s!" Hurt {i}: SoundStyle._random cursor and 56 entries at the engine entry (after GetRandomPitch)")
        (stream h.styleAfter) (native (field request "styleRandom"))
      check (tag ++ s!" Hurt {i}: SoundStyle._random cursor and 56 entries at the engine return")
        (stream h.styleAfter) (native (field answer "styleRandom"))
    if hasOps || has answer "instance" then
      -- Ordered device operations of this engine call, with instance identities.
      let sequence := nat (field request "soundSequence")
      let ops := (events.filter fun e => str (field e "kind") == "audioOp" && nat (field e "soundSequence") == sequence &&
        str (field e "phase") == "beforePlayer").map fun e => (str (field e "op"),nat (field e "instance"))
      let mut map ← bound.get
      let mut expected : Array (String × Nat) := #[]
      if let some start := h.played then
        if let some old := start.stoppedRef then
          let some (_,id) := map.find? (·.1 == old)
            | throw (IO.userError s!"MISMATCH {tag} Hurt {i}: the session stops instance reference {old}, which no original instance was bound to")
          expected := expected.push ("stop",id)
        let created := (ops.find? (·.1 == "create")).map (·.2)
        let some id := created
          | throw (IO.userError s!"MISMATCH {tag} Hurt {i}: the session created an instance, the original made no create: {ops}")
        if map.any (fun (ref,other) => ref == start.instanceRef || other == id) then
          throw (IO.userError s!"MISMATCH {tag} Hurt {i}: instance reference {start.instanceRef} or original instance {id} is already bound: {map}")
        map := map.push (start.instanceRef,id)
        bound.set map
        expected := expected ++ #[("create",id),("play",id)]
        check (tag ++ s!" Hurt {i}: the returned instance is the created one") (int (field answer "instance")) (id : Int)
        check (tag ++ s!" Hurt {i}: the slot holds the new instance afterwards")
          ((h.slotsAfter.find? (·.1 == start.slotKey)).map (·.2)) (some start.instanceRef)
      check (tag ++ s!" Hurt {i}: ordered device operations (stop of the slot's old instance, create, play) by instance identity")
        expected ops
  -- A Hurt that reached its sound point has blinked; a lethal one made no blood call.
  for h in state.hurts do
    check (tag ++ " Hurt record: lethal exactly when the life at the sound is not positive, then no blood")
      (h.lethal,h.lethal && h.bloodCalls != 0) (decide (h.lifeAtSound ≤ 0),false)
  return requests.size

/-- death supplement: KillMe's sounds in the player phase and the projectile phase's sounds.
`Player.PlayDeathSound` (type 5): the canonical request and the instance; the chat message's
MenuTick (type 12 asked for by `Main.NewTextMultiline`); a gravestone's placement Dig in the
projectile phase with its request and instance. -/
private def compareDeathSounds (tag : String) (state : OriginalSession.State) (events : Array Json) : IO Nat := do
  let pair := fun (phase : String) (keep : Json → Bool) => Id.run do
    let selected := events.filter fun e => str (field e "phase") == phase &&
      (str (field e "kind") == "soundRequest" || str (field e "kind") == "soundReturn")
    let mut pending : List Json := []
    let mut out : Array (Json × Json) := #[]
    for event in selected do
      if str (field event "kind") == "soundRequest" then pending := event :: pending else
        let request := pending.headD Json.null
        pending := pending.drop 1
        if keep request then out := out.push (request,event)
    return out
  let deaths := pair "beforePlayer" fun r => nat (field r "type") == 5
  check (tag ++ " PlayDeathSound requests (type, x, y, style)")
    (state.deathSoundRequest.toArray.map fun s => (s.typeId,s.x,s.y,s.style))
    (deaths.map fun (r,_) => (nat (field r "type"),int (field r "x"),int (field r "y"),nat (field r "style")))
  check (tag ++ " PlayDeathSound instances (volume, pan, pitch bits)")
    (state.deathSound.toArray.map fun s => (s.volume.toBits,s.pan.toBits,s.pitch.toBits))
    ((deaths.filter fun (_,a) => flag (field a "played")).map fun (_,a) =>
      ((f32 (field a "volume")).toBits,(f32 (field a "pan")).toBits,(f32 (field a "pitch")).toBits))
  let ticks := pair "beforePlayer" fun r => nat (field r "type") == 12 &&
    ((str (field r "stack")).splitOn "NewTextMultiline").length > 1
  check (tag ++ " death message MenuTick (Main.NewTextMultiline)") state.deathMessageTick (decide (ticks.size > 0))
  let placed := pair "projectile" fun r => nat (field r "type") == 0
  check (tag ++ " projectile-phase Dig requests (x, y, style)")
    (state.projectileSoundRequests.map fun s => (s.x,s.y,s.style))
    (placed.map fun (r,_) => (int (field r "x"),int (field r "y"),nat (field r "style")))
  check (tag ++ " projectile-phase Dig instances (asset, volume, pan, pitch bits)")
    (state.projectileSounds.map fun s => (s!"SoundDig:{s.variation}",s.volume.toBits,s.pan.toBits,s.pitch.toBits))
    ((placed.filter fun (_,a) => flag (field a "played")).map fun (_,a) =>
      (str (field a "asset"),(f32 (field a "volume")).toBits,(f32 (field a "pan")).toBits,(f32 (field a "pitch")).toBits))
  -- strikes by the player: melee in the player phase, the stab in the projectile phase
  let struck := (pair "beforePlayer" fun r => nat (field r "type") == 3 || nat (field r "type") == 4) ++
    (pair "projectile" fun r => nat (field r "type") == 3 || nat (field r "type") == 4)
  check (tag ++ " HitSound / DeathSound instances of the player's strikes (type, style, volume, pan, pitch bits)")
    (state.combat.strikeSounds.map fun s => (s.typeId,s.style,s.volume.toBits,s.pan.toBits,s.pitch.toBits))
    ((struck.filter fun (_,a) => flag (field a "played")).map fun (r,a) =>
      (nat (field r "type"),nat (field r "style"),(f32 (field a "volume")).toBits,(f32 (field a "pan")).toBits,(f32 (field a "pitch")).toBits))
  return deaths.size

/-- NPC-phase NPCHit / NPCDeath instances the original played this update against the session's,
in order: type, style, volume, pan and pitch bits. -/
private def compareNpcSounds (tag : String) (state : OriginalSession.State) (events : Array Json) : IO Nat := do
  let selected := events.filter fun e =>
    str (field e "phase") == "npc" &&
      (str (field e "kind") == "soundRequest" || str (field e "kind") == "soundReturn")
  let mut pending : List Json := []
  let mut played : Array (Nat × Nat × String × UInt32 × UInt32 × UInt32) := #[]
  for event in selected do
    if str (field event "kind") == "soundRequest" then pending := event :: pending else
      let request := pending.headD Json.null
      pending := pending.drop 1
      let type := nat (field request "type")
      -- the ambient groan (type 14) and the door knock Dig (type 0) are compared with their asset
      -- variation; an Angry Bones door also plays DoorOpen (type 8)
      if (type == 3 || type == 4 || type == 14 || type == 0 || type == 8) && flag (field event "played") then
        played := played.push (type,nat (field request "style"),
          (if type == 14 || type == 0 then str (field event "asset") else ""),(f32 (field event "volume")).toBits,
          (f32 (field event "pan")).toBits,(f32 (field event "pitch")).toBits)
  check (tag ++ " NPC-phase NPCHit/NPCDeath instances (type, style, volume, pan, pitch bits)")
    (state.combat.npcSounds.map fun s => (s.typeId,s.style,
      (if s.typeId == 14 then s!"SoundZombie:{s.variation}" else if s.typeId == 0 then s!"SoundDig:{s.variation}" else ""),
      s.volume.toBits,s.pan.toBits,s.pitch.toBits)) played
  return played.size

/-- The declared fixture cell. A typed cell is a fresh tile (SETTILE); `type: null` only clears
`active` on the tile the world holds there. -/
private def tileOf (base : OriginalWorld.Tile) (j : Json) : OriginalWorld.Tile := Id.run do
  let mut tile := base
  if (j.getObjVal? "type").isOk then
    let cleared := OriginalMining.clearGround base
    -- SETTILE replaces the cell by a fresh Tile (no wall, liquid, wire or paint) before writing these fields.
    tile := if field j "type" == Json.null then cleared else
      { (default : OriginalWorld.Tile) with
        id := some (nat (field j "type")).toUInt16
        frame := if has j "frameX" then some (int (field j "frameX"), int (field j "frameY")) else none
        shape := if flag (field j "half") then .halfBlock
          else if nat (field j "slope") != 0 then .slope (nat (field j "slope")).toUInt8 else .full
        actuated := flag (field j "inActive") }
  if has j "wall" then tile := { tile with wall := (nat (field j "wall")).toUInt16 }
  -- hurt supplement: a declared liquid cell (amount, then liquidType 0 water / 1 lava / 2 honey / 3 shimmer)
  if has j "liquid" then
    let kind : OriginalWorld.LiquidKind := match nat (field j "liquidType") with
      | 1 => .lava | 2 => .honey | 3 => .shimmer | _ => .water
    tile := { tile with liquid := if nat (field j "liquid") == 0 then none
                                  else some { kind, amount := (nat (field j "liquid")).toUInt8 } }
  return tile

private def applyFixture (terrain : OriginalWorld.Terrain) (edits : Array Json) : OriginalWorld.Terrain :=
  edits.foldl (init := terrain) fun terrain j =>
    let x := nat (field j "x")
    let y := nat (field j "y")
    match terrain.tile? x y with
    | some base => (terrain.replaceTile x y (tileOf base j)).getD terrain
    | none => terrain

/-- One dumped cell `[x, y, type, active, half, slope, inActive, frameX, frameY, wall, liquid, liquidType]`
against the session terrain. Frames are compared wherever the Lean tile carries one. -/
private def compareCell (tag : String) (terrain : OriginalWorld.Terrain) (cell : Array Int) : IO Unit := do
  let x := cell[0]!.toNat
  let y := cell[1]!.toNat
  let tile := (terrain.tile? x y).getD default
  let label := tag ++ s!" tile ({x}, {y})"
  check (label ++ " active") tile.id.isSome (cell[3]! != 0)
  if let some id := tile.id then
    check (label ++ " type") id.toNat cell[2]!.toNat
    let shape : Nat × Nat := match tile.shape with
      | .full => (0, 0) | .halfBlock => (1, 0) | .slope s => (0, s.toNat)
    check (label ++ " half/slope/actuated") (shape.1, shape.2, tile.actuated) (cell[4]!.toNat, cell[5]!.toNat, cell[6]! != 0)
    if let some frame := tile.frame then
      check (label ++ " frame") frame (cell[7]!, cell[8]!)
  check (label ++ " wall") tile.wall.toNat cell[9]!.toNat
  check (label ++ " liquid") ((tile.liquid.map (·.amount.toNat)).getD 0) cell[10]!.toNat

private def opt (value : Option Nat) : Int :=
  match value with
  | some slot => slot
  | none => -1

/-- The native name of `LightingEngine._state` (the runtime's engine state is the only phase counter). -/
private def phaseName (state : Int32) : String :=
  match state.toInt with
  | 0 => "MinimapUpdate"
  | 1 => "ExportMetrics"
  | 2 => "Scan"
  | 3 => "Blur"
  | other => s!"invalid _state {other}"

-- BEGIN B-ZONE lighting-replay (S01)
/-- Declared renderer statics for the replay's `drawLighting` calls (S01). The captures record the lighting
phase counters (`_state`, `Main.renderCount`, `Main.mapDelay`, `Main.renderNow`) and the scene metrics, never
light values, and no phase counter or scene-metrics input depends on these values: a white noon sky's tile
colour, `.cctor` mouse/disco values, `GlobalTimeWrappedHourly` 0, water fully faded in, water style 0. The
framing of tiles the world file does not store is the desktop renderer's fallback (`terrainFrame`, else the
variant frame) without a frame patch. -/
private def replayLightingDraw (state : OriginalSession.State) : OriginalSession.LightingDraw :=
  { tileColor := OriginalLightingRuntime.tileColorOfSkies 255 255 255
    mouseTextColor := 255, discoR := 255, discoG := 0, discoB := 0
    globalTimeWrappedHourly := 0
    liquidAlpha := #[1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    waterStyle := 0
    frameOf := fun x y tile =>
      let number := state.tileFrameNumbers.get? (x, y)
      let (fx, fy) := (OriginalFraming.terrainFrame state.terrain x y tile number).getD
        (18 + 18 * number.getD ((x * 17 + y * 31) % 3), 18)
      some ((fx : Int), (fy : Int)) }

/-- `drawLighting` with the declared renderer statics; a lighting fault stops the replay (fatal natively). -/
private def drawLit (state : OriginalSession.State) (camera : OriginalSession.SceneCamera) (tag : String) :
    IO OriginalSession.State := do
  let state := state.drawLighting camera (replayLightingDraw state)
  if let some fault := state.lightingFault then throw (IO.userError s!"{tag}: lighting fault: {fault}")
  return state
-- END B-ZONE lighting-replay

/-- `Scene.selectEvents` of the desktop caller: `changeItem`, the highest held number key, then a
nonzero hotbar scroll from the remembered slot while the inventory is closed. -/
private def selectEvents (state : OriginalSession.State) (changeItem : Option Nat) (keys : Array String)
    (wheel : Int) (inventoryOpen : Bool) : Array Nat := Id.run do
  let mut events : Array Nat := #[]
  let mut hotbar := state.selection.hotbar
  if let some slot := changeItem then
    events := events.push slot
    hotbar := slot
  let key := (List.range 10).foldl (init := none) fun found index =>
    if keys.contains s!"Hotbar{index + 1}" then some index else found
  if let some slot := key then
    events := events.push slot
    hotbar := slot
  if wheel != 0 && !inventoryOpen then
    let offset := ((hotbar : Int) + wheel) % 10
    events := events.push (if offset < 0 then offset + 10 else offset).toNat
  return events

private def compareLight (tag : String) (state : OriginalSession.State) (j : Json) : IO Unit := do
  check (tag ++ " LightingEngine _state") (phaseName state.lighting.lighting.engine.state) (str (field j "engineState"))
  check (tag ++ " Main.renderCount") state.lighting.statics.renderCount.toInt (int (field j "renderCount"))
  check (tag ++ " Main.mapDelay") state.lighting.statics.mapDelay.toInt (int (field j "mapDelay"))
  check (tag ++ " Main.renderNow") state.renderNow (flag (field j "renderNow"))
  let some metrics := state.sceneMetrics | throw (IO.userError s!"{tag}: no scene metrics")
  check (tag ++ " SceneMetrics.LastScanTime") metrics.lastScanTime (nat (field j "lastScanTime"))
  let center := arr (field j "center")
  check (tag ++ " SceneMetrics.Center") (metrics.center.1.toBits, metrics.center.2.toBits)
    ((nat center[0]!).toUInt32, (nat center[1]!).toUInt32)
  check (tag ++ " SceneMetrics candle zones (water, peace, shadow)")
    (metrics.candleZones.water, metrics.candleZones.peace, metrics.candleZones.shadow)
    (flag (field j "ZoneWaterCandle"), flag (field j "ZonePeaceCandle"), flag (field j "ZoneShadowCandle"))
  check (tag ++ " SceneMetrics.DungeonTileCount") metrics.dungeonTileCount (int (field j "DungeonTileCount"))

private def comparePlayer (log : IO.Ref Tolerance) (tag : String) (state : OriginalSession.State) (p : Json) (afterUpdate : Bool) : IO Unit := do
  let sel := field p "selection"
  check (tag ++ " SelectedItemState (selected, hotbar, buffered, overridden)")
    ((state.selection.selected : Int), (state.selection.hotbar : Int), opt state.selection.buffered, opt state.selection.overridden)
    (int (field sel "selected"), int (field sel "hotbar"), int (field sel "buffered"), int (field sel "overridden"))
  check (tag ++ " itemAnimation/itemAnimationMax")
    (state.itemUse.itemAnimation, state.itemUse.itemAnimationMax) (nat (field p "itemAnimation"), nat (field p "itemAnimationMax"))
  check (tag ++ " itemTime/itemTimeMax")
    (state.itemUse.itemTime, state.itemUse.itemTimeMax) (nat (field p "itemTime"), nat (field p "itemTimeMax"))
  check (tag ++ " Main.blockMouse") state.blockMouse (flag (field p "blockMouse"))
  check (tag ++ " delayUseItem") state.throwDelayUse (flag (field p "delayUseItem"))
  if afterUpdate then
    check (tag ++ " releaseUseItem") state.combat.use.releaseUseItem (flag (field p "releaseUseItem"))
    soft log "last-use-attempt" (tag ++ " lastItemUseAttemptSuccess") state.lastItemUseAttemptSuccess (flag (field p "lastItemUseAttemptSuccess"))
    check (tag ++ " releaseThrow/noThrow") (state.throwRelease, state.throwNoThrow) (flag (field p "releaseThrow"), nat (field p "noThrow"))
  let mouse := arr (field p "mouseItem")
  check (tag ++ " Main.mouseItem (type, stack)") (slotPair state.mouseItem) (nat mouse[0]!, nat mouse[1]!)
  let inventory := arr (field p "inventory")
  let carried := state.carriedItems
  for slot in [:58] do
    let cell := arr inventory[slot]!
    check (tag ++ s!" inventory[{slot}] (type, stack)") (slotPair carried[slot]?.join) (nat cell[0]!, nat cell[1]!)
  -- inventory[58] is the cursor mirror; its type is only compared while it is the effective selection.
  check (tag ++ " HeldItem.type") (slotPair (state.equipped state.selection.selected)).1 (nat (field p "heldType"))
  check (tag ++ " Buff types") state.health.buffType ((arr (field p "buffType")).map nat)
  check (tag ++ " Buff times") state.health.buffTime ((arr (field p "buffTime")).map int)
  let some forest := state.forest | throw (IO.userError s!"{tag}: forest absent")
  check (tag ++ " Player candle zones after UpdateBiomes (water, peace, shadow)")
    (forest.candleZones.water, forest.candleZones.peace, forest.candleZones.shadow)
    (flag (field p "ZoneWaterCandle"), flag (field p "ZonePeaceCandle"), flag (field p "ZoneShadowCandle"))
  check (tag ++ " ZoneDungeon") ((forest.playerFlags.lookup "ZoneDungeon").getD false) (flag (field p "ZoneDungeon"))
  soft log "afk" (tag ++ " afkCounter") forest.afkCounter (nat (field p "afkCounter"))
  check (tag ++ " player position") (bits state.player.body.position) (bits (vec (field p "position")))
  check (tag ++ " player velocity") (bits state.player.body.velocity) (bits (vec (field p "velocity")))
  check (tag ++ " player direction") state.player.direction (int (field p "direction"))
  check (tag ++ " immunity and life") (state.health.immune, state.health.immuneTime, state.health.statLife)
    (flag (field p "immune"), int (field p "immuneTime"), int (field p "statLife"))
  check (tag ++ " mana") (state.health.statMana, state.health.manaRegenCount) (int (field p "statMana"), int (field p "manaRegenCount"))
  check (tag ++ " dead") state.health.dead (flag (field p "dead"))
  -- equipment supplement: the stat fields a whole Player.Update leaves (present in equipment captures)
  if afterUpdate && has p "statDefense" && !state.health.dead then
    let some e := state.equipmentEffects | throw (IO.userError s!"{tag}: no equipment effects after an update")
    check (tag ++ " statDefense") state.statDefense (int (field p "statDefense"))
    check (tag ++ " statLifeMax/statLifeMax2") (state.health.statLifeMax,state.health.statLifeMax2)
      (int (field p "statLifeMax"),int (field p "statLifeMax2"))
    check (tag ++ " statManaMax/statManaMax2") (state.health.statManaMax,state.statManaMax2)
      (int (field p "statManaMax"),int (field p "statManaMax2"))
    check (tag ++ " lifeRegen/lifeRegenCount/lifeRegenTime bits")
      (state.health.lifeRegen,state.health.lifeRegenCount,state.health.lifeRegenTime.toBits.toNat)
      (int (field p "lifeRegen"),int (field p "lifeRegenCount"),nat (field p "lifeRegenTime"))
    check (tag ++ " manaRegen") state.health.manaRegen (int (field p "manaRegen"))
    check (tag ++ " moveSpeed bits") e.moveSpeed.toBits.toNat (nat (field p "moveSpeed"))
    check (tag ++ " maxRunSpeed/accRunSpeed/runAcceleration/runSlowdown bits")
      (state.player.maxRunSpeed.toBits.toNat,state.player.accRunSpeed.toBits.toNat,
        state.player.runAcceleration.toBits.toNat,state.player.runSlowdown.toBits.toNat)
      (nat (field p "maxRunSpeed"),nat (field p "accRunSpeed"),nat (field p "runAcceleration"),nat (field p "runSlowdown"))
    check (tag ++ " jump counter") state.player.body.jump (int (field p "jump"))
    check (tag ++ " equipment flags (noKnockback, noFallDmg, jumpBoost) and extraAccessorySlots")
      (e.noKnockback,e.noFallDmg,e.jumpBoost,(e.extraAccessorySlots : Int))
      (flag (field p "noKnockback"),flag (field p "noFallDmg"),flag (field p "jumpBoost"),int (field p "extraAccessorySlots"))
  if field p "respawnTimer" != Json.null then
    check (tag ++ " respawnTimer") state.health.respawnTimer (int (field p "respawnTimer"))
  -- hurt supplement
  if has p "lavaTime" then
    check (tag ++ " lavaWet/lavaTime/breath/wet")
      (state.playerLiquid.lavaWet,state.health.lavaTime,state.health.breath,state.playerLiquid.wet)
      (flag (field p "lavaWet"),int (field p "lavaTime"),int (field p "breath"),flag (field p "wet"))
  if has p "fallStart" then
    check (tag ++ " fallStart") state.player.body.fallStart (int (field p "fallStart"))
  -- luck supplement: Player.luck and the torch-luck counters as this update's UpdateLuck left them
  if afterUpdate && has p "luck" && !state.health.dead then
    check (tag ++ " luck, torchLuck, equipmentBasedLuckBonus bits, luckyTorchCounter, nearbyTorches")
      (state.luck.toBits.toNat,state.torchLuck.torchLuck.toBits.toNat,
        ((state.equipmentEffects.map fun (e : OriginalPlayerEquipment.Effects) => e.equipmentBasedLuckBonus).getD 0).toBits.toNat,
        state.torchLuck.luckyTorchCounter,state.torchLuck.nearbyTorches)
      (nat (field p "luck"),nat (field p "torchLuck"),nat (field p "equipmentBasedLuckBonus"),
        int (field p "luckyTorchCounter"),int (field p "nearbyTorches"))

def main (args : List String) : IO Unit := do
  let (worldPath, tracePath, rest) ← match args with
    | w :: t :: rest => pure (w, t, rest)
    | _ => throw (IO.userError "expected: world file, native.json [--entry-map-delay N] [--tolerate class,class]")
  let rec options : List String → Option Int → List String → Except String (Option Int × List String)
    | [], delay, classes => .ok (delay, classes)
    | "--entry-map-delay" :: n :: more, _, classes => options more (some n.toInt!) classes
    | "--tolerate" :: list :: more, delay, _ => options more delay (list.splitOn ",")
    | other :: _, _, _ => .error s!"unknown option {other}"
  let (mapDelay, classes) ← IO.ofExcept ((options rest none []).mapError IO.userError)
  let log ← IO.mkRef ({ classes } : Tolerance)
  let archive ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile worldPath)).mapError IO.userError)
  let trace ← IO.ofExcept (Json.parse (← IO.FS.readFile tracePath))
  -- Declared tile fixture, written into the terrain the session starts from.
  let archive := { archive with terrain := applyFixture archive.terrain (arr (field trace "tiles")) }
  let mut state ← IO.ofExcept ((OriginalSession.startArchive archive (UnifiedRandom.seed (int (field trace "loadSeed"))) .declared).mapError IO.userError)
  -- Declared fixture: tile, immunity, inventory, one PerspectivePlayer-less scan.
  let tile := field trace "playerTile"
  if tile != Json.null then
    let t := arr tile
    let position : Vector := ⟨OriginalCollision.single (int t[0]! * 16 - 2), OriginalCollision.single (int t[1]! * 16 - 42)⟩
    let body := { state.player.body with position := position, velocity := ⟨0, 0⟩, fallStart := OriginalCollision.tileIndex position.y }
    state := { state with player := { state.player with body := body } }
  let health := { state.health with immune := true, immuneTime := int (field trace "immuneTime") }
  -- Root addition: a declared dead local player (KillMe's lasting fields only).
  let death := field trace "death"
  let health := if death == Json.null then health else
    { health with dead := true, statLife := 0, respawnTimer := int (field death "respawnTimer") }
  state := { state with health := health, inventory := Array.replicate 50 none }
  let textFixture := field trace "textFixture"
  -- The original scans the scene (`scan(s, "fixture")`: UpdateSceneMetrics, then UpdateBiomes) with the
  -- world's own NPCs, BEFORE the text fixture replaces them; its scan after the fixture is at the same
  -- update and centre and returns early (`SceneMetrics.Scan`), so the town count of the first update still
  -- includes NPCs the fixture removed. The session's scan below uses the actors as loaded.
  let actorsBeforeFixture := state.combat.actors
  if textFixture != Json.null then
    let normal := OriginalForestChatLayout.Font.parse "Fonts/Combat_Text"
      (← IO.FS.readFile ".lake/original-combat-text/Combat_Text.font")
    let normal := if flag (field textFixture "missingFonts") then {normal with glyphs := {}} else normal
    let critical := OriginalForestChatLayout.Font.parse "Fonts/Combat_Crit"
      (← IO.FS.readFile ".lake/original-combat-text/Combat_Crit.font")
    let slots := ({} : OriginalCombatText.State).slots.mapIdx fun i entry =>
      if i < nat (field textFixture "busy") then
        {entry with active := true,lifeTime := int (field textFixture "busyLife")} else entry
    state := {state with
      health := {state.health with statLife := int (field textFixture "life"),statMana := int (field textFixture "mana")}
      worldItems := Array.replicate 400 none
      combat := {state.combat with
        texts := {slots},textFonts := some ⟨normal,critical⟩
        textContext := {noPooling := flag (field textFixture "noPooling")}}}
    -- equipment supplement: declared base maxima, immunity and what the player wears
    if has textFixture "lifeMax" then
      state := {state with health := {state.health with
        statLifeMax := int (field textFixture "lifeMax"),statLifeMax2 := int (field textFixture "lifeMax")}}
    if has textFixture "manaMax" then
      state := {state with health := {state.health with statManaMax := int (field textFixture "manaMax")}}
    if has textFixture "immuneTime" then
      let time := int (field textFixture "immuneTime")
      state := {state with health := {state.health with immuneTime := time,immune := time > 0}}
    if has textFixture "lifeRegenCount" then
      state := {state with health := {state.health with lifeRegenCount := int (field textFixture "lifeRegenCount")}}
    if has textFixture "armor" then
      let mut equipment : OriginalPlayerEquipment.Equipment := {extraAccessory := flag (field textFixture "extraAccessory")}
      for j in arr (field textFixture "armor") do
        let row := arr j
        let worn := OriginalPlayerEquipment.Slot.ofItem (nat row[1]!).toUInt16 (nat row[2]!).toUInt8
        let armor := equipment.armor.set! (nat row[0]!) worn
        equipment := {equipment with armor}
      state := state.withCharacter equipment state.voice
    -- hurt supplement: the saved voice, a player already standing in lava
    if has textFixture "voiceVariant" then
      state := {state with voice := {
        variant := (nat (field textFixture "voiceVariant")).toUInt8
        pitchOffset := f32 (field textFixture "voicePitchOffsetBits")}}
    if flag (field textFixture "inLava") then
      state := {state with
        playerLiquid := {state.playerLiquid with wet := true,lavaWet := true,wetCount := nat (field textFixture "wetCount")}
        health := {state.health with lavaWet := true}}
    -- fall supplement: a declared start in the air and a declared fallStart
    if has textFixture "airTiles" then
      let body := state.player.body
      state := {state with player := {state.player with body := {body with
        position := ⟨body.position.x,body.position.y - OriginalCollision.single (16 * int (field textFixture "airTiles"))⟩}}}
    if has textFixture "fallStart" then
      state := {state with player := {state.player with body := {state.player.body with
        fallStart := int (field textFixture "fallStart")}}}
    if has textFixture "fallSpeedBits" then
      let body := state.player.body
      state := {state with player := {state.player with body := {body with
        velocity := ⟨body.velocity.x,f32 (field textFixture "fallSpeedBits")⟩}}}
    if has textFixture "lavaTime" then
      state := {state with health := {state.health with lavaTime := int (field textFixture "lavaTime")}}
    for j in arr (field textFixture "items") do
      let item := arr j
      let drop : OriginalItems.Drop := {
        stack := .ofItem (nat item[1]!).toUInt16 (nat item[2]!)
        position := state.player.body.position,velocity := ⟨0,0⟩}
      state := {state with worldItems := state.worldItems.set! (nat item[0]!) (some drop)}
    if has textFixture "actors" then
      let world : OriginalGreenSlime.World := {
        grid := OriginalCollision.Grid.ofTerrain state.terrain OriginalTileRules.collision
        dayTime := state.dayTime,worldSurface := state.terrain.header.surface,rockLayer := state.terrain.header.rockLayer}
      state := {state with combat := {state.combat with actors := #[]}}
      for j in arr (field textFixture "actors") do
        let actor := arr j
        let slot := nat actor[0]!
        let type := int actor[1]!
        let x := int actor[2]!
        let y := int actor[3]!
        let value : OriginalCombat.Actor ← if type == 123 then
            pure (.boundMechanic (OriginalDungeonMechanic.spawn world x y))
          else if let some enemy := OriginalAngryBones.spawn type x y then pure (.angryBones enemy)
          else if let some enemy := OriginalNightEnemies.spawn world.grid type x y then pure (.nightEnemy enemy)
          else if type == 1 then pure (.greenSlime (OriginalGreenSlime.spawn world x y (netId := 1)))
          else throw (IO.userError s!"unsupported declared NPC fixture {type}")
        state := {state with combat := state.combat.setActor slot value}
      -- night-enemy supplement: a declared life after SetDefaults
      if has textFixture "actorLife" then
        for j in arr (field textFixture "actorLife") do
          let row := arr j
          let slot := nat row[0]!
          let life := int row[1]!
          let actor : OriginalCombat.Actor := match state.combat.actors[slot]?.getD .empty with
            | .nightEnemy e => .nightEnemy { e with body := { e.body with life } }
            | .angryBones e => .angryBones { e with body := { e.body with life } }
            | .greenSlime e => .greenSlime { e with life }
            | other => other
          state := {state with combat := {state.combat with actors := state.combat.actors.set! slot actor}}
  for entry in arr (field trace "inventory") do
    let e := arr entry
    state := setSlot state (nat e[0]!) (nat e[1]!) (nat e[2]!)
  -- time-caller supplement: every capture runs with its own fresh private profile (run-*/home), so no
  -- achievement is completed before the first update
  state := { state with achievements := some #[] }
  -- time-caller supplement: a declared clock and census counter
  if textFixture != Json.null && has textFixture "fixtureClock" then
    let c := arr (field textFixture "fixtureClock")
    let dayTime := flag c[0]!
    let t := c[1]!.getNum?.toOption.map (·.toFloat) |>.getD 0
    state := { state with forest := state.forest.map fun f =>
      let clock := { f.clock with dayTime, time := t }
      { f with clock, timeCaller := f.timeCaller.map fun tc =>
          { tc with phase := { tc.phase with world := { tc.phase.world with clock }, blockLight718 := !dayTime } } } }
  if textFixture != Json.null && has textFixture "townHome" then
    for j in arr (field textFixture "townHome") do
      let row := arr j
      let slot := nat row[0]!
      match state.combat.actors[slot]? with
      | some (.townResident r bow) =>
        let r := { r with homeTile := (int row[1]!, int row[2]!), homeless := flag row[3]! }
        state := { state with combat := { state.combat with actors := state.combat.actors.set! slot (.townResident r bow) } }
      | _ => throw (IO.userError s!"townHome: slot {slot} is not a town resident")
  if textFixture != Json.null && has textFixture "checkForSpawns" then
    let n := int (field textFixture "checkForSpawns")
    state := { state with forest := state.forest.map fun f =>
      { f with timeCaller := f.timeCaller.map fun tc => { tc with phase := { tc.phase with checkForSpawns := n } } } }
  -- night supplement: the declared night clock, applied to the session's clock as the fixture did
  if textFixture != Json.null && has textFixture "nightTime" then
    let t := (field textFixture "nightTime").getNum?.toOption.map (·.toFloat) |>.getD 0
    state := { state with forest := state.forest.map fun f =>
      let clock := { f.clock with dayTime := false, time := t }
      { f with clock, timeCaller := f.timeCaller.map fun tc =>
          { tc with phase := { tc.phase with world := { tc.phase.world with clock }, blockLight718 := true } } } }
  -- outer-weather supplement: the declared weather stream and the statics DoUpdate's weather block reads;
  -- Main.waterStyle as the load left it (the original's weather records carry it; nothing recomputes it here)
  if textFixture != Json.null && has textFixture "fixtureWeather" then
    let w := field textFixture "fixtureWeather"
    let fl := fun (name : String) => ((field w name).getNum?.toOption.map JsonNumber.toFloat |>.getD 0).toFloat32
    let dry : OriginalForestClock.DryWeather := {
      windTarget := fl "windTarget", windCurrent := fl "windCurrent", windCounter := int (field w "windCounter")
      extremeWindCounter := int (field w "extremeWindCounter"), weatherCounter := int (field w "weatherCounter")
      cloudBackground := { active := fl "cloudBGActive", alpha := fl "cloudBGAlpha" }
      clouds := int (field w "numClouds"), pendingClouds := int (field w "numCloudsTemp") }
    state := { state with forest := state.forest.map fun f =>
      { f with weather := some {
          dry, random := UnifiedRandom.seed (int (field w "seed")), ambience := ⟨int (field w "ambienceDelay")⟩
          ambientCounter := int (field w "ambientCounter"), atmo := fl "atmo" } } }
  let scanned := state.forest.map (fun f =>
    f.scanScene state.terrain state.player.body { state.combat with actors := actorsBeforeFixture })
  state := { state with forest := scanned }
  -- rain supplement: declared ongoing rain (Main.raining, rainTime, maxRaining, cloudAlpha := maxRaining),
  -- applied after the load-time scene scan as in the original (its ZoneRain was computed dry)
  if textFixture != Json.null && has textFixture "fixtureRain" then
    let r := arr (field textFixture "fixtureRain")
    let strength := (r[1]!.getNum?.toOption.map JsonNumber.toFloat |>.getD 0).toFloat32
    state := { state with forest := state.forest.map fun f =>
      { f with timeCaller := f.timeCaller.map fun tc =>
          let rain := tc.phase.world.rain
          { tc with phase := { tc.phase with world := { tc.phase.world with
              rain := { rain with active := true, time := int r[0]!, strength, cloudAlpha := strength } } } } } }
  -- Root edit after the sub-task: the entry probe runs the real BlackFadeCameraTeleport, so the
  -- production entry is given the declared camera of the first update (`enterClient (some camera)`).
  let entryCamera : Option OriginalSession.SceneCamera :=
    if field trace "entry" == Json.str "blackFade" then
      let screen := arr (field trace "screen")
      let first := arr (field (field ((arr (field trace "rows"))[0]!) "input") "camera")
      some { position := (OriginalCollision.single (int first[0]!), OriginalCollision.single (int first[1]!))
             size := ((nat screen[0]!).toFloat32, (nat screen[1]!).toFloat32) }
    else none
  state := state.enterClient entryCamera
  if let some delay := mapDelay then
    state := { state with lighting := { state.lighting with
      statics := { state.lighting.statics with mapDelay := Int32.ofInt delay } } }
  let start := field trace "start"
  let streams := field start "streams"
  let some forest := state.forest | throw (IO.userError "no forest phase")
  check "start UpdatePlayers stream" (state.itemRandom.state.1.map Int32.toInt) (table (field streams "UpdatePlayers"))
  check "start SpawnNPC stream" (forest.spawnRandom.table.map Int32.toInt) (table (field streams "SpawnNPC"))
  check "start UpdateNPCs stream" (state.combat.npcRandom.table.map Int32.toInt) (table (field streams "UpdateNPCs"))
  check "start UpdateTime stream" (forest.timeRandom.state.1.map Int32.toInt) (table (field streams "UpdateTime"))
  comparePlayer log "start" state (field start "player") false
  -- The dumped region as the original held it after the same fixture; `native` then follows the
  -- per-update change lists and is only ever compared, never written into the session.
  let mut native : Array (Array Int) := (arr (field start "tiles")).map fun c => (arr c).map int
  for cell in native do compareCell "start" state.terrain cell
  let mut tileChecks := native.size
  let mut priorCount := field start "count"
  let mut placedCells := 0
  let startSlots := arr (field start "slots")
  for i in [:startSlots.size] do
    let actor := state.combat.actors[i]?.getD .empty
    check s!"start slot {i} active" actor.active (flag (field startSlots[i]! "active"))
  let screen := arr (field trace "screen")
  let size : Float32 × Float32 := ((nat screen[0]!).toFloat32, (nat screen[1]!).toFloat32)
  let clientMode := field trace "nativeClient"
  let clientDust := flag (field clientMode "dustStage")
  let textureInfo := field trace "declaredTextures"
  let eventPath := str (field trace "declaredClientEvents")
  let events0 ← if eventPath.isEmpty then pure #[] else do
    let lines := (← IO.FS.readFile eventPath).splitOn "\n"
    let parsed ← lines.filterMapM fun line => do
      if line.isEmpty then return none
      let row ← IO.ofExcept (Json.parse line)
      return some row
    pure parsed.toArray
  let events := events0
  let weatherRun := textFixture != Json.null && has textFixture "fixtureWeather"
  if weatherRun then
    let waterStyle := (events.find? (fun e => str (field e "kind") == "weather")).map fun e =>
      int (field (field e "weather") "waterStyle")
    state := { state with forest := state.forest.map fun f => { f with waterStyle } }
  -- night supplement: the original's `DateTime.Now` (ticks) at the fixture, for checkHalloween / checkXMas
  let nowTicks : Option Int := (events.find? (fun e => str (field e "kind") == "textFixture")).bind fun e =>
    if has e "nowTicks" then some (int (field e "nowTicks")) else none
  let dustRandom := UnifiedRandom.seed (OriginalWorld.numericSeed archive.terrain.header.seed)
  -- hurt supplement: `SoundStyle._random` as the fixture declared it (table and cursor read back
  -- from the original before the first update). Never refreshed from later observations.
  if let some fixtureEvent := events.find? (fun e => str (field e "kind") == "textFixture") then
    let stream := field fixtureEvent "soundStyleRandom"
    if stream != Json.null then
      let pitchRandom : UnifiedRandom := ⟨(table stream).map Int32.ofInt,nat (field stream "index")⟩
      state := {state with hurtSound := {state.hurtSound with pitchRandom := some pitchRandom}}
  -- coverage supplement: slots the fixture declared full, and the one instance-identity map of the run
  let instanceMap ← IO.mkRef (#[] : Array (Nat × Nat))
  if let some fixtureEvent := events.find? (fun e => str (field e "kind") == "textFixture") then
    let slots := field fixtureEvent "maleSlotInstances"
    if slots != Json.null then
      let ids := (arr slots).map nat
      state := {state with hurtSound := {state.hurtSound with
        slots := ids.mapIdx fun variation id => (s!"male:{variation}",id)
        nextRef := nat (field fixtureEvent "nextInstanceId")}}
      instanceMap.set (ids.map fun id => (id,id))
  -- A capture without a declared seed: `SoundStyle._random` as the recorder read it at init, before
  -- the first update (the original seeds it from Environment.TickCount; it is an input of the run).
  if state.hurtSound.pitchRandom.isNone then
    if let some initEvent := events.find? (fun e => str (field e "kind") == "init") then
      let stream := field initEvent "styleRandom"
      if stream != Json.null then
        let pitchRandom : UnifiedRandom := ⟨(table stream).map Int32.ofInt,nat (field stream "index")⟩
        state := {state with hurtSound := {state.hurtSound with pitchRandom := some pitchRandom}}
  let mut hurtSounds := 0
  let mut npcSounds := 0
  let mut deathSounds := 0
  -- death supplement: the original's localized death texts, player name and date, declared by the
  -- fixture event before the first update (inputs of the gravestone inscription, never refreshed).
  if let some fixtureEvent := events.find? (fun e => str (field e "kind") == "textFixture") then
    let texts := field fixtureEvent "deathTexts"
    if texts != Json.null && !has texts "error" then
      let named := match (field texts "named").getObj? with
        | .ok object => object.toArray.map fun (key,value) => (key,str value)
        | .error _ => #[]
      state := {state with contactDeathText := {
        playerName := str (field texts "playerName"), date := str (field texts "date")
        templates := (arr (field texts "generic")).map str, named}}
  -- death supplement: a declared dust budget
  if has textFixture "maxDustToDraw" then
    state := {state with combat := {state.combat with dustDrawBudget := nat (field textFixture "maxDustToDraw")}}
  if has streams "UpdateProjectiles" then
    check "start UpdateProjectiles stream" (state.combat.projectileRandom.state.1.map Int32.toInt) (table (field streams "UpdateProjectiles"))
  let mut hurtRecords := 0
  let guc0 := nat (field trace "gameUpdateCount0")
  let rows := arr (field trace "rows")
  let mut draws := 0
  let mut lightTiles := 0
  let mut scans := 0
  let mut selectCalls := 0
  let mut changes := 0
  let mut sounds := 0
  let mut priorSounds := 0
  let mut slotChecks := 0
  let mut goreChecks := 0
  let mut weatherChecks := 0
  let mut rainChecks := 0
  for row in rows do
    let tick := nat (field row "tick")
    let tag := s!"tick {tick}"
    let input := field row "input"
    let cameraJ := arr (field input "camera")
    let cameraX := int cameraJ[0]!
    let cameraY := int cameraJ[1]!
    let camera : OriginalSession.SceneCamera := { position := (OriginalCollision.single cameraX, OriginalCollision.single cameraY), size := size }
    let before := arr (field row "drawsBefore")
    for d in [:before.size] do
      let phase := state.lighting.lighting.engine.state
      let forced := state.renderNow
      let previous := (state.sceneMetrics.map (·.lastScanTime)).getD 0
      state ← drawLit state camera tag
      draws := draws + 1
      lightTiles := lightTiles + (if forced then 3 else 1)
      if (state.sceneMetrics.map (·.lastScanTime)).getD 0 != previous then scans := scans + 1
      let _ := phase
      compareLight s!"{tag} draw-before {d}" state before[d]!
    -- Declared leftovers of the preceding draw.
    for edit in arr (field input "slots") do
      let e := arr edit
      state := setSlot state (nat e[0]!) (nat e[1]!) (nat e[2]!)
    let cursor := field input "cursor"
    if cursor != Json.null then
      let c := arr cursor
      state := { state with mouseItem := stackOf (nat c[0]!) (nat c[1]!) }
    let keys := (arr (field input "keys")).map str
    let held (name : String) : Bool := keys.contains name
    let mouseInterface := flag (field input "mouseInterface")
    let inventoryOpen := flag (field input "inventoryOpen")
    let changeItem := if field input "changeItem" == Json.null then none else some (nat (field input "changeItem"))
    let selects := selectEvents state changeItem keys (int (field input "wheel")) inventoryOpen
    let mouseJ := arr (field input "mouse")
    let worldX := cameraX + int mouseJ[0]!
    let worldY := cameraY + int mouseJ[1]!
    let target : Option OriginalMining.Cell := if mouseInterface then none else some ⟨worldX.toNat / 16, worldY.toNat / 16⟩
    let mouse : Float32 × Float32 := (OriginalCollision.single worldX, OriginalCollision.single worldY)
    let controls : OriginalPlayerMovement.Controls := { left := held "Left", right := held "Right", jump := held "Jump", down := held "Down" }
    let client : OriginalSession.ClientInput := {
      clockTicks := nowTicks
      selects := selects, mouseLeft := held "MouseLeft", mouseRight := held "MouseRight"
      mouseInterface := mouseInterface, camera := some camera
      -- BEGIN B-ZONE actions-replay-keys (S02): only a capture that declares the triggers presses them
      controlQuickHeal := held "QuickHeal", controlQuickMana := held "QuickMana"
      -- END B-ZONE actions-replay-keys
      bestiaryReferenceEqual := flag (field trace "declaredBestiaryReferenceEqual")
      heldItemFrame := fun item =>
        let visual := field textureInfo (toString item)
        ⟨nat (field visual "width"),nat (field visual "height")⟩
      tileHitContext := if clientDust then some {
        dedicatedServer := flag (field clientMode "dedServ")
        gameMenu := flag (field clientMode "gameMenu")
        audioSupported := flag (field clientMode "audioSupported")
        netMode := int (field clientMode "netMode")
        cameraCenter := ⟨camera.position.1 + size.1 * 0.5,camera.position.2 + size.2 * 0.5⟩ } else none }
    let throwControls : OriginalItemThrow.Controls := { controlThrow := held "Throw", playerInventory := inventoryOpen, mouseRight := flag (field input "mouseRight"), mouseRightRelease := flag (field input "mouseRightRelease"), mouseInterface := mouseInterface }
    -- Root edit: a dead local player returns before the control block, so no Select call is made.
    let wasDead := state.health.dead
    state := state.stepClient controls client target throwControls (mouse := some mouse)
      (projectileViewport := if clientDust then some ⟨⟨camera.position.1,camera.position.2⟩,nat screen[0]!,nat screen[1]!⟩ else none)
    -- hurt supplement, declared scope `lethalScope = hurtSoundPoint`: the update in which the original
    -- player dies is compared only up to the sound point of its lethal Hurt (signed life, request,
    -- instance). KillMe's own continuation of that update is package 1b and is not compared here.
    if str (field textFixture "lethalScope") == "hurtSoundPoint" && flag (field (field row "player") "dead") then
      let tickEvents := events.filter fun e => nat (field e "tick") == tick
      let compared ← compareHurts tag state tickEvents instanceMap
      check (tag ++ " lethal Hurt: one sound request compared, record lethal, player dead with life 0")
        (compared,state.hurts.any (·.lethal),state.health.dead,state.health.statLife) (1,true,true,0)
      IO.println s!"PASS-LETHAL-SCOPE {str (field trace "scenario")}: {tick - 1} complete production ticks, then the lethal Hurt of tick {tick} up to its sound point (statLife {(state.hurts.filter (·.lethal)).map (·.lifeAtSound)} at the request, request and instance compared); the KillMe continuation of that tick is not compared"
      return
    if textFixture != Json.null then
      let expectedError := flag (field textFixture "expectedPlayerError")
      check (tag ++ " expected Player font boundary") state.combat.textBoundary.isSome expectedError
      if expectedError then
        check (tag ++ " original expected font exception count")
          ((events.filter fun e => nat (field e "tick") == tick &&
            str (field e "kind") == "expectedFontException").size) 1
      let phase := if expectedError then "afterPlayer" else "afterFloatingText"
      let some snapshot := events.find? (fun e => nat (field e "tick") == tick &&
        str (field e "kind") == "snapshot" && str (field e "phase") == phase)
        | throw (IO.userError s!"{tag}: missing original FloatingText checkpoint")
      compareTexts tag state.combat.texts (field snapshot "texts")
    selectCalls := selectCalls + (if wasDead then 0 else selects.size)
    let some forest := state.forest | throw (IO.userError s!"{tag}: forest absent")
    -- A candle boundary claims that the original placed the candle and killed a tile in this update.
    let stopText := (forest.stopped.getD "") ++ ((state.combat.npcBoundary.map (·.2)).getD "")
    if (stopText.splitOn "candle placement:").length > 1 then
      let now := field row "count"
      let delta (name : String) : Int := int (field now name) - int (field priorCount name)
      check (tag ++ s!" boundary ({stopText}): PlaceThing_Tiles_PlaceIt and KillTile ran this update")
        (decide (delta "PlaceIt" ≥ 1), decide (delta "KillTile" ≥ 1)) (true, true)
    if let some why := forest.stopped then
      -- night supplement: a natural birth the session has no actor for. Its update is compared up to the
      -- spawner (stream and the born net IDs against the original's new slots), then the run stops.
      if (why.splitOn "has no opening update").length > 1 then
        let rng := field row "rng"
        check (tag ++ " SpawnNPC cursor and stream at the unsupported birth")
          (forest.spawnRandom.inext, forest.spawnRandom.table.map Int32.toInt)
          (nat (field (field rng "SpawnNPC") "index"), table (field rng "SpawnNPC"))
        let born : List Int := match forest.lastSpawn with
          | some (.spawned list) => list.map (·.1)
          | _ => []
        let nativeBorn := ((arr (field row "slots")).toList.zipIdx.filterMap fun (n, i) =>
          if flag (field n "active") && !(state.combat.actors[i]?.any (·.active)) then some (int (field n "netID")) else none)
        check (tag ++ " net IDs born this update (session spawner vs original new slots)") born nativeBorn
        IO.println s!"BOUNDARY-AFTER-COMPARE {str (field trace "scenario")}: {tick - 1} complete updates; update {tick}: spawner stream and births {born} equal, then: {why}"
        return
      throw (IO.userError s!"{tag}: {why}")
    if !flag (field textFixture "expectedPlayerError") then
      if let some why := state.combat.npcBoundary then throw (IO.userError s!"{tag}: boundary {repr why}")
    priorCount := field row "count"
    check (tag ++ " GameUpdateCount") (guc0 + state.updateCount) (guc0 + tick)
    let p := field row "player"
    comparePlayer log tag state p true
    if has p "releaseUseTile" then
      check (tag ++ " tile interaction release/attempt/happened")
        (state.candleInteraction.releaseUseTile,state.candleInteraction.tileInteractAttempted,
          state.candleInteraction.tileInteractionHappened)
        (flag (field p "releaseUseTile"),flag (field p "tileInteractAttempted"),flag (field p "tileInteractionHappened"))
      check (tag ++ " cursor icon state")
        (state.candleInteraction.cursorItemIconEnabled,state.candleInteraction.cursorItemIconID)
        (flag (field p "cursorItemIconEnabled"),int (field p "cursorItemIconID"))
      check (tag ++ " tile interaction cooldowns")
        (state.candleInteraction.quickGrappleCooldown,state.candleInteraction.lockTileInteractionsTimer)
        (int (field p "_quickGrappleCooldown"),int (field p "_lockTileInteractionsTimer"))
    -- death supplement: a capture with a dump after every world stage is compared against that one
    -- (the first dump is taken right after Player.Update, before the projectile stage).
    for change in arr (field row (if has row "tilesChangedEnd" then "tilesChangedEnd" else "tilesChanged")) do
      let c := (arr change).map int
      native := native.map fun old => if old[0]! == c[0]! && old[1]! == c[1]! then c else old
      if c[3]! != 0 && (c[2]! == 49 || c[2]! == 372 || c[2]! == 646) then placedCells := placedCells + 1
    for cell in native do compareCell tag state.terrain cell
    tileChecks := tileChecks + native.size
    let count := field row "count"
    check (tag ++ " cumulative SelectedItemState.Select calls") selectCalls (nat (field count "Select"))
    let soundNow := nat (field count "SelectSound")
    check (tag ++ " Select PlaySound(12) this update") state.selectionMenuTick (soundNow > priorSounds)
    if soundNow > priorSounds then sounds := sounds + 1
    priorSounds := soundNow
    changes := nat (field count "SelectionChanged")
    let rng := field row "rng"
    soft log "player-rng" (tag ++ " UpdatePlayers cursor and table")
      (state.itemRandom.state.2, state.itemRandom.state.1.map Int32.toInt)
      (nat (field (field rng "UpdatePlayers") "index"), table (field rng "UpdatePlayers"))
    check (tag ++ " SpawnNPC cursor") forest.spawnRandom.inext (nat (field (field rng "SpawnNPC") "index"))
    check (tag ++ " SpawnNPC stream") (forest.spawnRandom.table.map Int32.toInt) (table (field rng "SpawnNPC"))
    check (tag ++ " UpdateNPCs cursor") state.combat.npcRandom.inext (nat (field (field rng "UpdateNPCs") "index"))
    check (tag ++ " UpdateNPCs stream") (state.combat.npcRandom.table.map Int32.toInt) (table (field rng "UpdateNPCs"))
    if has rng "UpdateProjectiles" then
      check (tag ++ " UpdateProjectiles cursor and 56 entries")
        (state.combat.projectileRandom.state.2,state.combat.projectileRandom.state.1.map Int32.toInt)
        (nat (field (field rng "UpdateProjectiles") "index"),table (field rng "UpdateProjectiles"))
    check (tag ++ " UpdateTime cursor") forest.timeRandom.state.2 (nat (field (field rng "UpdateTime") "index"))
    check (tag ++ " UpdateTime stream") (forest.timeRandom.state.1.map Int32.toInt) (table (field rng "UpdateTime"))
    -- outer-weather supplement: the weather block's statics and stream (recorded right after the block;
    -- nothing later in the update moves them)
    if weatherRun then
      let some wrow := events.find? (fun e => nat (field e "tick") == tick && str (field e "kind") == "weather")
        | throw (IO.userError s!"{tag}: missing weather record")
      let some w := forest.weather | throw (IO.userError s!"{tag}: session weather absent")
      let x := field wrow "weather"
      let some tc := forest.timeCaller | throw (IO.userError s!"{tag}: no UpdateTime caller")
      check (tag ++ " weather: wind target/current, counters, clouds, cloud background")
        (w.dry.windTarget.toBits, w.dry.windCurrent.toBits, w.dry.windCounter, w.dry.extremeWindCounter,
          w.dry.weatherCounter, w.dry.clouds, w.dry.pendingClouds, w.dry.cloudBackground.active.toBits,
          w.dry.cloudBackground.alpha.toBits)
        ((f32 (field x "windSpeedTarget")).toBits, (f32 (field x "windSpeedCurrent")).toBits, int (field x "windCounter"),
          int (field x "extremeWindCounter"), int (field x "weatherCounter"), int (field x "numClouds"),
          int (field x "numCloudsTemp"), (f32 (field x "cloudBGActive")).toBits, (f32 (field x "cloudBGAlpha")).toBits)
      check (tag ++ " weather: cloudAlpha, maxRaining, raining, lightning, thunderDelay, music, ambience")
        (tc.phase.world.rain.cloudAlpha.toBits, tc.phase.world.rain.strength.toBits,
          tc.phase.world.rain.active, w.thunder.lightning.toBits, w.thunder.delay, w.music.windy, w.music.storm,
          w.ambientCounter, w.ambience.updatesUntilNextAttempt, forest.waterStyle)
        ((f32 (field x "cloudAlpha")).toBits, (f32 (field x "maxRaining")).toBits,
          flag (field x "raining"), (f32 (field x "lightning")).toBits, int (field x "thunderDelay"),
          flag (field x "windyMusic"), flag (field x "stormMusic"), int (field x "ambientCounter"),
          int (field x "ambienceDelay"), some (int (field x "waterStyle")))
      let r := field x "random"
      check (tag ++ " weather stream (cursor, 56 entries) after the weather block")
        (w.random.state.2, w.random.state.1.map Int32.toInt) (nat (field r "index"), table r)
      weatherChecks := weatherChecks + 1
    let slots := arr (field row "slots")
    -- captures with end-of-update NPC records compare those below (after the projectile phase)
    let endSlots := (events.find? fun e => nat (field e "tick") == tick && str (field e "kind") == "snapshot" &&
      str (field e "phase") == "afterDust").any fun e => has e "npcs"
    for i in [:(if endSlots then 0 else slots.size)] do
      let n := slots[i]!
      let actor := state.combat.actors[i]?.getD .empty
      check (tag ++ s!" NPC slot {i} active") actor.active (flag (field n "active"))
      if actor.active then
        check (tag ++ s!" NPC slot {i} netID") (netId actor) (int (field n "netID"))
        if let some position := positionOf actor then
          check (tag ++ s!" NPC slot {i} position") (bits position) (bits (vec (field n "position")))
        slotChecks := slotChecks + 1
    let expectedItems := (arr (field row "items")).map fun j => (nat (field j "slot"), nat (field j "type"), nat (field j "stack"))
    let actualItems := state.worldItems.zipIdx.filterMap fun (item, slot) => item.map fun item => (slot, item.stack.item.toNat, item.stack.count)
    check (tag ++ " world item slots/type/count") actualItems expectedItems
    if clientDust then
      let tickEvents := events.filter fun e => nat (field e "tick") == tick
      compareItemSounds tag state tickEvents
      hurtSounds := hurtSounds + (← compareHurts tag state tickEvents instanceMap)
      hurtRecords := hurtRecords + state.hurts.size
      npcSounds := npcSounds + (← compareNpcSounds tag state tickEvents)
      deathSounds := deathSounds + (← compareDeathSounds tag state tickEvents)
      -- the corpse as KillMe left it, in the update the player died
      if let some after := tickEvents.find? (fun e => str (field e "kind") == "snapshot" && str (field e "phase") == "afterPlayer") then
        let q := field after "player"
        if has q "headVelocity" && flag (field q "dead") && !wasDead then
          check (tag ++ " corpse head/body/leg velocities at KillMe")
            (state.corpse.map fun c => (bits c.head,bits c.body,bits c.legs))
            (some (bits (vec (field q "headVelocity")),bits (vec (field q "bodyVelocity")),bits (vec (field q "legVelocity"))))
        -- every update while dead: the parts as UpdateDead left them (velocities, the head's offset, the fade)
        if has q "headVelocity" && flag (field q "dead") then
          check (tag ++ " dead body parts: head/body/leg velocities, head offset, immuneAlpha")
            (state.corpseParts.map fun c => (bits c.headVelocity,bits c.bodyVelocity,bits c.legVelocity,bits c.headPosition,c.immuneAlpha))
            (some (bits (vec (field q "headVelocity")),bits (vec (field q "bodyVelocity")),bits (vec (field q "legVelocity")),
              bits (vec (field q "headPosition")),int (field q "immuneAlpha")))
        if has q "numberOfDeathsPVE" then
          check (tag ++ " numberOfDeathsPVE") state.health.deathsPVE (nat (field q "numberOfDeathsPVE"))
        if has q "lastDeathPostion" then
          check (tag ++ " showLastDeath, lastDeathPostion bits")
            (state.showLastDeath,bits state.lastDeathPosition)
            (flag (field q "showLastDeath"),bits (vec (field q "lastDeathPostion")))
      let dustPhase := if flag (field textFixture "expectedPlayerError") then "afterPlayer" else "afterDust"
      let snapshots := events.filter fun e => str (field e "kind") == "snapshot" &&
        nat (field e "tick") == tick && str (field e "phase") == dustPhase
      check (tag ++ " one actual afterDust snapshot") snapshots.size 1
      -- death supplement: sign records inside the dumped region (a gravestone's inscription)
      if has snapshots[0]! "signs" then
        let region := (arr (field trace "region")).map int
        let inside := fun (x y : Int) => region[0]! ≤ x && x ≤ region[2]! && region[1]! ≤ y && y ≤ region[3]!
        let order := fun (a b : Int × Int × String) => a.1 < b.1 || (a.1 == b.1 && a.2.1 < b.2.1)
        check (tag ++ " signs in the region (x, y, text)")
          (((state.signs.filter fun sign => inside sign.x sign.y).map fun sign => (sign.x,sign.y,sign.text)).qsort order)
          ((((arr (field snapshots[0]! "signs")).map fun j => (int (field j "x"),int (field j "y"),str (field j "text"))).filter
            fun (x,y,_) => inside x y).qsort order)
      -- The client-wide SoundStyle stream after the whole update, when the capture recorded it.
      -- time-caller supplement: UpdateTime (after Dust and FloatingText) can sample the stream too
      -- (Main.NewText's MenuTick for an achievement), so compare the snapshot after the whole update and
      -- its draw when the capture has one
      let endSnapshot := (tickEvents.find? fun e => str (field e "kind") == "snapshot" &&
        str (field e "phase") == "afterDraw").getD snapshots[0]!
      if has endSnapshot "styleRandom" then
        let styleNow := field endSnapshot "styleRandom"
        check (tag ++ " SoundStyle._random cursor and 56 entries after the update")
          (state.hurtSound.pitchRandom.map fun r => (r.state.2,r.state.1.map Int32.toInt))
          (some (nat (field styleNow "index"),table styleNow))
      compareDust tag state snapshots[0]!
      compareItemPhysics tag state snapshots[0]!
      -- night-enemy supplement: the active NPC slots as the whole update left them (a kill in the
      -- projectile phase is after the rows' UpdateNPCs record), with velocity and life where modelled
      -- UpdateTime (the census: QuickFindHome, the Old Man) runs after the Dust snapshot: the NPC
      -- records of the whole update come from the snapshot after the draw when the capture has one
      let npcSnapshot := (events.find? fun e => nat (field e "tick") == tick && str (field e "kind") == "snapshot" &&
        str (field e "phase") == "afterDraw").getD snapshots[0]!
      if has npcSnapshot "npcs" then
        let lifeOf : OriginalCombat.Actor → Option (Int × Vector) := fun
          | .nightEnemy e => some (e.body.life, e.body.velocity)
          | .angryBones e => some (e.body.life, e.body.velocity)
          | .greenSlime e => some (e.life, e.velocity)
          | _ => none
        let actual := state.combat.actors.zipIdx.filterMap fun (actor, slot) =>
          if actor.active then some (slot, netId actor, (positionOf actor).map bits,
            (lifeOf actor).map fun (life, v) => (life, bits v)) else none
        let expected := (arr (field npcSnapshot "npcs")).map fun j =>
          let slot := nat (field j "slot")
          let actor := state.combat.actors[slot]?.getD .empty
          (slot, int (field j "netID"), (positionOf actor).map fun _ => bits (vec (field j "position")),
            (lifeOf actor).map fun _ => (int (field j "life"), bits (vec (field j "velocity"))))
        check (tag ++ " active NPC slots after the update (slot, netID, position, life, velocity)") actual expected
        -- housing supplement: town residents' home state as QuickFindHome left it
        for j in arr (field npcSnapshot "npcs") do
          if has j "homeless" then
            if let some r := (state.combat.actors[nat (field j "slot")]?.getD .empty).resident? then
              check (tag ++ s!" town NPC slot {nat (field j "slot")} homeless / homeTile")
                (r.homeless, r.homeTile) (flag (field j "homeless"), (int (field j "homeTileX"), int (field j "homeTileY")))
        slotChecks := slotChecks + expected.size
      -- night-enemy supplement: every active Gore slot after the update (slot, type, position,
      -- velocity, rotation, scale, alpha, timeLeft)
      if has snapshots[0]! "gores" then
        goreChecks := goreChecks + (arr (field snapshots[0]! "gores")).size
        check (tag ++ " active Gore slots after the update")
          (state.combat.gorePool.particles.zipIdx.filterMap fun (p, slot) =>
            if p.active then some (slot,p.typeId,bits p.position,bits p.velocity,p.rotation.toBits,p.scale.toBits,p.alpha,p.timeLeft)
            else none)
          ((arr (field snapshots[0]! "gores")).map fun j =>
            (nat (field j "slot"),nat (field j "type"),bits (vec (field j "position")),bits (vec (field j "velocity")),
             (f32 (field j "rotation")).toBits,(f32 (field j "scale")).toBits,int (field j "alpha"),int (field j "timeLeft")))
      let normalized := flag (field trace "declaredNormalizedLights")
      let lights := tickEvents.filter fun e =>
        str (field e "kind") == (if normalized then "lightEngine" else "light") &&
        str (field e "phase") == "beforeDust" &&
        (normalized || str (field e "overload") == "rgb")
      check (tag ++ " ordered Dust AddLight requests")
        (state.dustLights.map fun l => (l.x,l.y,l.r.toBits,l.g.toBits,l.b.toBits))
        (lights.map fun e =>
          let rgb := arr (field e "rgb")
          (int (field e "x"),int (field e "y"),(f32 rgb[0]!).toBits,(f32 rgb[1]!).toBits,(f32 rgb[2]!).toBits))
      -- Every implemented dust lifecycle in this scope is RNG-free. A changed
      -- native fifth stream is a failure, not an input to reset the model from.
      let expectedDustRandom := if flag (field textFixture "expectedPlayerError") then field rng "UpdateDust"
        else field snapshots[0]! "random"
      check (tag ++ " UpdateDust table/cursor")
        (dustRandom.state.2,dustRandom.state.1.map Int32.toInt)
        (nat (field expectedDustRandom "index"),table expectedDustRandom)
    let after := arr (field row "draws")
    if weatherRun && after.size == 0 then throw (IO.userError s!"{tag}: a weather run without a draw")
    for d in [:after.size] do
      let forced := state.renderNow
      let previous := (state.sceneMetrics.map (·.lastScanTime)).getD 0
      state ← drawLit state camera tag
      draws := draws + 1
      lightTiles := lightTiles + (if forced then 3 else 1)
      if (state.sceneMetrics.map (·.lastScanTime)).getD 0 != previous then scans := scans + 1
      compareLight s!"{tag} draw {d}" state after[d]!
      -- outer-weather supplement: the capture's draw ran DoDraw's atmosphere slice and Main.DrawRain;
      -- the sprite colours (Lighting.GetColor) are not recorded, so a constant light is passed for them
      if weatherRun then
        state := state.drawAtmosphere camera
        state := (state.drawRain camera (fun _ _ => 0xFFFFFFFF)).1
      let between := field input "between"
      if between != Json.null && nat (field between "after") == d then
        for edit in arr (field between "slots") do
          let e := arr edit
          state := setSlot state (nat e[0]!) (nat e[1]!) (nat e[2]!)
        let c := arr (field between "cursor")
        state := { state with mouseItem := stackOf (nat c[0]!) (nat c[1]!) }
    -- outer-weather supplement: the rain pool, the weather stream, Main.atmo, ZoneRain and the water dust
    -- as the update and its draws left them
    if weatherRun then
      let some endSnap := events.find? (fun e => nat (field e "tick") == tick && str (field e "kind") == "snapshot" &&
        str (field e "phase") == "afterDraw") | throw (IO.userError s!"{tag}: missing afterDraw snapshot")
      let some forest := state.forest | throw (IO.userError s!"{tag}: forest absent")
      if let some why := forest.stopped then throw (IO.userError s!"{tag}: {why}")
      let some w := forest.weather | throw (IO.userError s!"{tag}: session weather absent")
      let drops := w.rain.drops.zipIdx.filterMap fun (d, i) =>
        if d.active then some (i, d.type.toNat, bits d.position, bits d.velocity, d.rotation.toBits, d.scale.toBits, d.alpha)
        else none
      let expected := (arr (field endSnap "rain")).map fun j =>
        (nat (field j "slot"), nat (field j "type"), bits (vec (field j "position")), bits (vec (field j "velocity")),
          (f32 (field j "rotation")).toBits, (f32 (field j "scale")).toBits, int (field j "alpha"))
      check (tag ++ " active rain drops after the draws (slot, type, position, velocity, rotation, scale, alpha)")
        drops expected
      let x := field endSnap "weather"
      let r := field x "random"
      check (tag ++ " weather stream after DrawRain, Main.atmo, ZoneRain, SurfaceAtmospherics, rainTime")
        (w.random.state.2, w.random.state.1.map Int32.toInt, w.atmo.toBits, forest.zoneRain, forest.surfaceAtmospherics,
          (forest.timeCaller.map (·.phase.world.rain.time)))
        (nat (field r "index"), table r, (f32 (field x "atmo")).toBits, flag (field x "zoneRain"),
          flag (field x "surfaceAtmospherics"), some (int (field x "rainTime")))
      let all := arr (field endSnap "dust")
      let waterSlots := (state.combat.waterDust.filter (·.dust.active)).map (·.slot)
      compareWaterDust (tag ++ " afterDraw") state (all.filter fun p => waterSlots.contains (nat (field p "slot")))
      check (tag ++ " afterDraw: every active original dust slot is modelled")
        ((all.map fun p => nat (field p "slot")).filter fun i => !waterSlots.contains i && !(activeDust state).any (·.slot == i))
        #[]
      rainChecks := rainChecks + expected.size + waterSlots.size
  IO.println s!"weather records compared: {weatherChecks}, rain drop / water dust checks after the draws: {rainChecks}"
  let tolerated := (← log.get).seen
  for (kind, first, count) in tolerated do
    IO.println s!"TOLERATED [{kind}] {count} comparisons differ; first: {first}"
  let scope := if flag (field textFixture "expectedPlayerError") then
      "expected partial Player update; no completed world tick" else "production ticks (startArchive/enterClient/stepClient)"
  IO.println s!"{if tolerated.isEmpty then "PASS" else "PASS-EXCEPT-TOLERATED"} {str (field trace "scenario")}: {rows.size} {scope}, \
    {draws} draws = {lightTiles} LightTiles (drawLighting), {scans} draws that moved LastScanTime, \
    {hurtRecords} Hurt records / {hurtSounds} native hurt sound requests compared, {npcSounds} NPC-phase hit/death sounds compared, {deathSounds} death sounds compared, {selectCalls} Select calls, {changes} native selection changes, {sounds} Select sounds, {slotChecks} occupied NPC slot checks, {goreChecks} active Gore slot checks, \
    {if clientDust then 5 else 4} RNG streams (table + cursor) every tick, {tileChecks} region tile comparisons, {placedCells} candle tiles appeared in the original{if clientDust then "; active dust fields/GetAlpha after every actual Dust stage" else ""}"
