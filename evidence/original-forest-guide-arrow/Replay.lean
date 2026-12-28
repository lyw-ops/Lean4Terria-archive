import Lean.Data.Json
import Lean4Terria.OriginalForestGuideArrow
import Lean4Terria.OriginalCombat.Loot

open Lean Lean4Terria
open OriginalForestGuideArrow
open OriginalCollision (Grid Vector)
open OriginalStarterMelee (Npc Rect)
open OriginalForestGuideBow (Shot)

private def field (value : Json) := value.getObjValD
private def int (value : Json) := value.getInt?.toOption.getD 0
private def nat (value : Json) := (int value).toNat
private def arr (value : Json) := value.getArr?.toOption.getD #[]
private def str (value : Json) := value.getStr?.toOption.getD ""
private def flag (value : Json) := value.getBool?.toOption.getD false
private def f32 (value : Json) := Float32.ofBits (nat value).toUInt32
private def vec (value : Json) : Vector :=
  ⟨f32 (arr value)[0]!, f32 (arr value)[1]!⟩
private def bits (value : Vector) := #[value.x.toBits, value.y.toBits]
private def rect (value : Json) : Array Int := (arr value).map int
private def rectValue (value : Rect) := #[value.x, value.y, value.w, value.h]

private def check [BEq α] [Repr α] (tag : String) (actual expected : α) : IO Unit :=
  unless actual == expected do
    throw (IO.userError s!"{tag}: Lean {repr actual}, desktop {repr expected}")

private def rngCheck (tag : String) (random : UnifiedRandom) (expected : Json) : IO Unit := do
  let (table, index) := random.state
  check (tag ++ " RNG cursor") index (nat (field expected "index"))
  check (tag ++ " RNG table") (table.map Int32.toInt) ((arr (field expected "table")).map int)

private def rawReplay (tag : String) (random : UnifiedRandom) (raw : Array Json) : IO UnifiedRandom := do
  let mut stream := random
  for (sample, i) in raw.zipIdx do
    let (value, next) := stream.nextInt
    check s!"{tag} raw sample {i}" value (int sample)
    stream := next
  return stream

private def arrowCheck (tag : String) (arrow : Arrow) (native : Json) : IO Unit := do
  for (value, key) in #[(arrow.position, "position"), (arrow.velocity, "velocity"),
      (arrow.oldPosition, "oldPosition")] do
    check (tag ++ " " ++ key) (bits value) (bits (vec (field native key)))
  for (value, key) in #[(arrow.direction, "direction"), (arrow.oldDirection, "oldDirection"),
      (spriteDirection, "spriteDirection"), (arrow.owner, "owner"), (arrow.damage, "damage"),
      (arrow.timeLeft, "timeLeft"), (arrow.penetrate, "penetrate"), (width, "width"),
      (height, "height"), (typeId, "type"), (1, "aiStyle"), (0, "frame"),
      (0, "frameCounter"), (0, "alpha")] do
    check (tag ++ " " ++ key) value (int (field native key))
  for (value, key) in #[(arrow.active, "active"), (true, "npcProj"), (true, "noDropItem"),
      (true, "friendly"), (false, "hostile"), (true, "tileCollide"),
      (false, "correctSlopeCollision"), (false, "ignoreWater")] do
    check (tag ++ " " ++ key) value (flag (field native key))
  check (tag ++ " rotation") arrow.rotation.toBits (nat (field native "rotation")).toUInt32
  check (tag ++ " knockback") arrow.knockback.toBits (nat (field native "knockback")).toUInt32
  check (tag ++ " ai") (#[ (OriginalCollision.single arrow.age).toBits, 0, 0 ] : Array UInt32)
    ((arr (field native "ai")).map (fun value => (nat value).toUInt32))
  check (tag ++ " localAI") ((arr (field native "local")).map int) #[0, 0, 0]

private def initialNpc (target snap : Json) : Npc := {
  active := flag (field snap "active")
  position := vec (field snap "position")
  velocity := vec (field snap "velocity")
  width := nat (field target "width")
  height := nat (field target "height")
  life := int (field snap "life")
  lifeMax := int (field snap "lifeMax")
  defense := int (field snap "defense")
  knockBackResist := f32 (field snap "knockbackResist")
  immune := nat (field snap "immune")
  justHit := flag (field snap "justHit")
}

private def npcCheck (tag : String) (npc : Npc) (native : Json) : IO Unit := do
  check (tag ++ " npc position") (bits npc.position) (bits (vec (field native "position")))
  check (tag ++ " npc velocity") (bits npc.velocity) (bits (vec (field native "velocity")))
  check (tag ++ " npc life") (npc.life, npc.lifeMax) (int (field native "life"), int (field native "lifeMax"))
  check (tag ++ " npc defense") npc.defense (int (field native "defense"))
  check (tag ++ " npc knockbackResist") npc.knockBackResist.toBits (f32 (field native "knockbackResist")).toBits
  check (tag ++ " npc immune") npc.immune (nat (field native "immune"))
  check (tag ++ " npc active/justHit") (npc.active, npc.justHit)
    (flag (field native "active"), flag (field native "justHit"))

private def camera : Vector := ⟨1750, 1820⟩

private def drawCheck (tag : String) (arrow : Arrow) (values : Array Json) : IO Unit := do
  if let some draw := draw arrow camera then
    check (tag ++ " number of draws") values.size 1
    let native := values[0]!
    check (tag ++ " draw position") (bits draw.position) (bits (vec (field native "position")))
    check (tag ++ " draw origin") (bits draw.origin) (bits (vec (field native "origin")))
    check (tag ++ " draw frame") (rectValue draw.source) (rect (field native "source"))
    check (tag ++ " draw rotation") draw.rotation.toBits (f32 (field native "rotation")).toBits
    check (tag ++ " draw scale") (bits draw.scale) (bits (vec (field native "scale")))
    check (tag ++ " x flip") draw.flipX (int (field native "effects") == 1)
    check (tag ++ " draw flags") (int (field native "effects"), int (field native "depth")) (0, 0)
  else
    check (tag ++ " number of draws") values.size 0

private def rangeGrid (label : String) : Grid :=
  ⟨360, 290, fun x y =>
      if y ≥ 150 || (label == "cornered-right" && x == 136 && y ≥ 146) ||
        (label.startsWith "wall" && x == 139 && y ≥ 145) then { id := some 0 } else {},
    fun id => { solid := id == 0 }⟩

private def dustCheck (tag : String) (step : Step) (events particles : Array Json)
    (firstSample killSample : Nat) : IO Unit := do
  let expected := events.filter (fun value => str (field value "kind") == "dust")
  check (tag ++ " dust count") step.dust.size expected.size
  check (tag ++ " particle count") step.dust.size particles.size
  let mut slimeDust := 0
  let mut arrowDust := 0
  for (dust, i) in step.dust.zipIdx do
    let request := dust.request
    let native := expected[i]!
    if request.typeId == 4 then
      check s!"{tag} dust {i} RNG order" (firstSample + 6 * slimeDust) (nat (field native "atSamples"))
      slimeDust := slimeDust + 1
    else
      check s!"{tag} dust {i} RNG order" (killSample + 6 * arrowDust) (nat (field native "atSamples"))
      arrowDust := arrowDust + 1
    check s!"{tag} dust {i} request" (request.typeId, bits request.position, request.width, request.height,
        bits request.speed, request.alpha, request.scale.toBits)
      (nat (field native "type"), bits (vec (field native "position")), nat (field native "width"),
        nat (field native "height"), bits (vec (field native "speed")), int (field native "alpha"),
        (f32 (field native "scale")).toBits)
    let particle := particles[i]!
    check s!"{tag} particle {i}" (dust.slot, bits dust.position, bits dust.velocity, rectValue dust.frame, dust.scale.toBits)
      (nat (field particle "slot"), bits (vec (field particle "position")), bits (vec (field particle "velocity")),
        rect (field particle "source"), (f32 (field particle "scale")).toBits)

private def slimeLoot (grid : Grid) : OriginalStarterMelee.OnKill :=
  fun _slot npc random =>
    let slime : OriginalGreenSlime.Slime := { position := npc.position }
    let env : OriginalCombat.Loot.Context := { grid := some grid }
    let result := OriginalCombat.Loot.dropHeals env slime
      (OriginalCombat.Loot.dropMoney env slime { random })
    (result.drops, result.random)

private def replay (case : Json) : IO (Nat × Nat × Nat) := do
  let label := str (field case "label")
  let trajectory := arr (field case "trajectory")
  let frames := arr (field case "projectiles")
  let some launch := trajectory.find? (fun frame => !(arr (field frame "shots")).isEmpty)
    | throw (IO.userError s!"{label}: missing launch")
  let args := (arr (field launch "shots"))[0]!
  let shot : Shot := {
    center := vec (field args "position"), velocity := vec (field args "velocity")
    owner := nat (field args "owner"), typeId := nat (field args "type")
    damage := int (field args "damage"), knockback := f32 (field args "knockback")
  }
  let some arrow := spawn shot | throw (IO.userError s!"{label}: invalid Guide shot")
  check (label ++ " same-frame update") (nat (field frames[0]! "frame")) (nat (field launch "frame"))
  arrowCheck (label ++ " native NewProjectile") arrow (arr (field launch "firstArrows"))[0]!
  let mut arrow := if label == "expiry" then { arrow with timeLeft := 1 } else arrow
  let mut random := UnifiedRandom.seed (int (field case "shotSeed"))
  let mut pool : DustPool := { viewport := some ⟨camera, 1120, 704⟩ }
  let mut npc := initialNpc (field case "target") (field (field frames[0]! "projectile") "targetBefore")
  let mut samples := 0
  let mut draws := 0
  let mut killed := none
  for row in frames do
    let tag := s!"{label} frame {nat (field row "frame")}"
    let native := field row "projectile"
    let events := arr (field native "effects")
    let before := field native "before"
    arrowCheck (tag ++ " before") arrow before
    npcCheck (tag ++ " before") npc (field native "targetBefore")
    rngCheck (tag ++ " before") random (field native "rngBefore")
    let grid := rangeGrid label
    let result := step { grid, onKill := slimeLoot grid }
      arrow #[none, none, some { npc, slime := true }] random pool
    let raw := arr (field native "samples")
    let rawResult ← rawReplay tag random raw
    check (tag ++ " modeled RNG strikes raw samples") result.random.state rawResult.state
    let drops := (result.hit.map (·.drops)).getD #[]
    let actualItems := drops.map (fun drop => (drop.stack.item.toNat, drop.stack.count))
    let nativeItems := (arr (field native "spawnedItems")).map
      (fun item => (nat (field item "type"), nat (field item "stack")))
    check (tag ++ " NPC drops and no additional recovered items") actualItems nativeItems
    rngCheck (tag ++ " after") result.random (field native "rngAfter")
    let strikes := events.filter (fun event => str (field event "kind") == "strike")
    if let some hit := result.hit then
      check (tag ++ " strike count") strikes.size 1
      let native := strikes[0]!
      check (tag ++ " strike")
        (hit.slot, hit.strike.rolled, hit.direction, hit.strike.crit, hit.fromPlayer, arrow.knockback.toBits)
        (nat (field native "slot"), int (field native "value"), int (field native "direction"),
          flag (field native "critical"), nat (field native "from"), (f32 (field native "knockback")).toBits)
      check (tag ++ " strike RNG order") (nat (field native "atSamples")) 1
      check (tag ++ " damage applied") hit.strike.damage (npc.life - hit.strike.npc.life)
      npc := hit.strike.npc
    else
      check (tag ++ " strike count") strikes.size 0
    let killEvents := events.filter (fun event => str (field event "kind") == "kill")
    check (tag ++ " kill count") killEvents.size (if result.ended.isSome then 1 else 0)
    let killSample := (killEvents[0]?.map (fun event => nat (field event "atSamples"))).getD 0
    if let some _ := result.ended then
      let event := killEvents[0]!
      let caller := str (field event "caller")
      let reason := if (caller.splitOn "Projectile.HandleMovement").length > 1 then .tile
        else if result.hit.isSome then .enemy else .expired
      check (tag ++ " cause") result.ended (some reason)
      check (tag ++ " dust active slots") result.dust.size (nat (field native "liveDust"))
      killed := result.ended
    if let some hit := result.hit then
      let beforeKill ← rawReplay (tag ++ " pre-Kill") random (raw.extract 0 killSample)
      check (tag ++ " NPC effects and loot precede projectile Kill") hit.strike.random.state beforeKill.state
    else if result.ended == some .tile then
      check (tag ++ " tile impact consumes one roll before Kill") killSample 1
      let (roll, _) := random.next 0 3
      let firstRoll := (arr (field native "rolls"))[0]!
      check (tag ++ " tile impact roll") (roll, 3) (int (field firstRoll "value"), int (field firstRoll "bound"))
    dustCheck tag result events (arr (field native "particles")) 3 killSample
    npcCheck (tag ++ " after") npc (field native "targetAfter")
    arrowCheck (tag ++ " after") result.arrow (field native "after")
    let drawCalls := arr (field native "draws")
    drawCheck tag result.arrow drawCalls
    arrow := result.arrow
    random := result.random
    pool := result.dustPool
    samples := samples + raw.size
    draws := draws + drawCalls.size
  check (label ++ " inactive final state") arrow.active false
  IO.println s!"{label}: {frames.size}/{frames.size} projectile ticks, {draws} draws, {samples} random samples, {repr killed}"
  return (frames.size, draws, samples)

def main (args : List String) : IO Unit := do
  let some file := args.head? | throw (IO.userError "Pass native.json")
  let body ← IO.FS.readFile file
  let json ← IO.ofExcept (Json.parse body)
  let cases := arr (field json "scenarios")
  check "scene count" cases.size 9
  let mut ticks := 0
  let mut draws := 0
  let mut samples := 0
  for case in cases do
    let (tickCount, drawCount, sampleCount) ← replay case
    ticks := ticks + tickCount
    draws := draws + drawCount
    samples := samples + sampleCount
  IO.println s!"PASS {cases.size} scenes, {ticks} consecutive projectile ticks, {draws} draws, {samples} raw samples"
