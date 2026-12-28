import Lean.Data.Json
import Lean4Terria.OriginalForestGuideBow

open Lean Lean4Terria
open OriginalForestGuideBow
open OriginalCollision (Grid Vector)
open OriginalForestGuide (Resident Activity)

private def f (value : Json) := value.getObjValD
private def num (value : Json) : Int := value.getInt?.toOption.getD 0
private def nat (value : Json) : Nat := (num value).toNat
private def arr (value : Json) := value.getArr?.toOption.getD #[]
private def str (value : Json) := value.getStr?.toOption.getD ""
private def flag (value : Json) := value.getBool?.toOption.getD false
private def f32 (value : Json) := Float32.ofBits (nat value).toUInt32
private def f64 (value : Json) := Float.ofBits (nat value).toUInt64
private def arrayFloat (obj : Json) (field : String) (index : Nat) := f32 (arr (f obj field))[index]!
private def vec (value : Json) : Vector :=
  ⟨f32 (arr value)[0]!, f32 (arr value)[1]!⟩
private def vecBits (value : Vector) := (value.x.toBits, value.y.toBits)

private def check [BEq α] [Repr α] (tag : String) (actual expected : α) : IO Unit :=
  unless actual == expected do throw (IO.userError s!"{tag}: Lean {repr actual}, desktop {repr expected}")

private def rngCheck (tag : String) (actual : UnifiedRandom) (expected : Json) : IO Unit := do
  let (table, cursor) := actual.state
  check (tag ++ " RNG cursor") cursor (nat (f expected "index"))
  check (tag ++ " RNG table") (table.map Int32.toInt) ((arr (f expected "table")).map num)

private def rawReplay (tag : String) (rng : UnifiedRandom) (raw : Array Json) : IO UnifiedRandom := do
  let mut rng := rng
  for (sample, i) in raw.zipIdx do
    let (value, next) := rng.nextInt
    check s!"{tag} raw sample {i}" value (num sample)
    rng := next
  return rng

private def actor (row : Json) : Resident :=
  let ai0 := (arrayFloat row "ai" 0).toInt32.toInt
  let activity : Activity := match ai0 with
    | 1 => .walking
    | 2 => .pausing
    | 8 => .cornered
    | _ => .idle
  { kind := .guide, activity, position := vec (f row "position"), velocity := vec (f row "velocity"),
    direction := num (f row "direction"), directionY := num (f row "directionY"),
    spriteDirection := num (f row "spriteDirection"), target := num (f row "target"),
    timer := arrayFloat row "ai" 1, turnTimer := arrayFloat row "ai" 2,
    frameRow := nat (f row "row"), frameCounter := f64 (f row "frameCounter") }

private def actorCheck (tag : String) (n : Resident) (expected : Json) : IO Unit := do
  check (tag ++ " position and velocity") (vecBits n.position, vecBits n.velocity)
    (vecBits (vec (f expected "position")), vecBits (vec (f expected "velocity")))
  check (tag ++ " facing") (n.direction, n.spriteDirection) (num (f expected "direction"), num (f expected "spriteDirection"))
  check (tag ++ " timer and aim") (n.timer.toBits, n.turnTimer.toBits)
    ((arrayFloat expected "ai" 1).toBits, (arrayFloat expected "ai" 2).toBits)
  check (tag ++ " pose and counter") (n.frameRow, n.frameCounter.toBits)
    (nat (f expected "row"), (f64 (f expected "frameCounter")).toBits)

private def stateCheck (tag : String) (resident : Resident) (state : State)
    (remembered : Activity) (expected : Json) : IO Unit := do
  check (tag ++ " ai0") (state.activityValue resident).toBits (arrayFloat expected "ai" 0).toBits
  check (tag ++ " cooldown, previous AI, and timer")
    (state.cooldown, remembered.aiValue.toBits, Int.ofNat state.localTimer)
    ((arrayFloat expected "local" 1).toInt32.toInt.toNat,
      (arrayFloat expected "local" 2).toBits, (arrayFloat expected "local" 3).toInt32.toInt)

private def shotCheck (tag : String) (shot : Shot) (native endpoint : Json) : IO Unit := do
  check (tag ++ " source and sample position") (str (f native "source"), nat (f native "atSamples"))
    ("EntitySource_Parent", 2)
  check (tag ++ " NewProjectile origin and velocity") (vecBits shot.center, vecBits shot.velocity)
    (vecBits (vec (f native "position")), vecBits (vec (f native "velocity")))
  for row in #[native, endpoint] do
    check (tag ++ " projectile data") (shot.typeId, shot.damage, shot.knockback.toBits, shot.owner)
      (nat (f row "type"), num (f row "damage"), (f32 (f row "knockback")).toBits, nat (f row "owner"))
    check (tag ++ " projectile AI args") (arr (f row "ai")).size 3
    check (tag ++ " projectile AI zeros") ((arr (f row "ai")).map nat) #[0, 0, 0]
  check (tag ++ " initialized arrow") (vecBits shot.initialPosition, vecBits shot.velocity,
      shot.width, shot.height, shot.timeLeft, shot.penetrate)
    (vecBits (vec (f endpoint "position")), vecBits (vec (f endpoint "velocity")),
      nat (f endpoint "width"), nat (f endpoint "height"), nat (f endpoint "timeLeft"), nat (f endpoint "penetrate"))
  check (tag ++ " projectile flags and AI style")
    (flag (f endpoint "npcProj"), flag (f endpoint "noDropItem"), flag (f endpoint "friendly"),
      flag (f endpoint "hostile"), flag (f endpoint "tileCollide"), nat (f endpoint "aiStyle"))
    (shot.npcProj, shot.noDropItem, true, false, true, 1)

private def rangeGrid (corner : Bool) : Grid :=
  ⟨360, 290, fun x y => if y ≥ 150 || (corner && x == 136 && y ≥ 146) then { id := some 0 } else {},
    fun id => { solid := id == 0 }⟩

-- The fixture's ordinary dry collision, between the town AI and FindFrame.
private def move (grid : Grid) (resident : Resident) : Resident :=
  let vx := if resident.velocity.x.toFloat.abs < 0.005 then 0 else resident.velocity.x
  let velocity := ⟨vx, resident.velocity.y + 0.3⟩
  let hit := OriginalCollision.tileCollision grid resident.position velocity resident.width resident.height { hoik := true }
  { resident with position := resident.position + hit.displacement, velocity := hit.displacement }

private def replay (scenario : Json) : IO Unit := do
  let label := str (f scenario "label")
  let grid := rangeGrid (label == "cornered-right")
  let rawTarget := f scenario "target"
  let target : OriginalForestCritter.Other :=
    { index := 2, type := nat (f rawTarget "type"), friendly := false
      damage := num (f rawTarget "damage"), position := vec (f rawTarget "position"),
      width := nat (f rawTarget "width"), height := nat (f rawTarget "height") }
  let mut state : State := {}
  let mut resident : Option Resident := none
  let mut rng := UnifiedRandom.seed (num (f scenario "seed"))
  let mut remembered : Activity := .idle
  let mut entry := 0
  let mut release := 0
  let mut exit := 0
  let samples := arr (f scenario "trajectory")
  for row in samples do
    let tick := nat (f row "frame")
    let tag := s!"{label} tick {tick}"
    rngCheck tag rng (f row "rngBefore")
    let randomDraws := arr (f row "samples")
    let endRng ← rawReplay tag rng randomDraws
    for nativeRoll in arr (f row "rolls") do
      let index := nat (f nativeRoll "atSample") - 1
      let beforeRoll ← rawReplay tag rng (randomDraws.extract 0 index)
      let (roll, _) := beforeRoll.next 0 (num (f nativeRoll "bound"))
      check (tag ++ " rolled value") roll (num (f nativeRoll "value"))
    let active := flag (f row "targetActive")
    let targets : Targets := { danger := active, nearest := if active then some target else none }
    let checkPoint := f row "attempt"
    if let some n := resident then
      let nativeBefore := f row "aiBefore"
      actorCheck (tag ++ " before active AI") n nativeBefore
      stateCheck (tag ++ " before active AI") n state remembered nativeBefore
      let some step := advance n state targets 0 rng | throw (IO.userError s!"{tag} missing bow state")
      let nativeExit := f row "exit"
      let core := if nativeExit != Json.null then f nativeExit "state" else f row "aiAfter"
      let coreSamples := if nativeExit != Json.null then nat (f nativeExit "samples") else randomDraws.size
      let coreRng ← rawReplay tag rng (randomDraws.extract 0 coreSamples)
      check (tag ++ " core RNG state") step.random.state coreRng.state
      actorCheck (tag ++ " after bow AI") step.resident core
      stateCheck (tag ++ " after bow AI") step.resident step.state remembered core
      check (tag ++ " netUpdate from bow AI") step.netUpdate (flag (f core "netUpdate"))
      let shots := arr (f row "shots")
      check (tag ++ " arrow count") step.shot.isSome (!shots.isEmpty)
      if let some shot := step.shot then
        check (tag ++ " exact shot count") shots.size 1
        shotCheck tag shot shots[0]! (arr (f row "firstArrows"))[0]!
        release := tick
      state := step.state.afterTownCooldown
      let expected := f row "after"
      let moved := move grid step.resident
      stateCheck (tag ++ " after shared tail") moved state remembered (f row "aiAfter")
      if state.active then
        let animated := findFrame moved
        actorCheck (tag ++ " after movement and FindFrame") animated expected
        resident := some animated
      else
        check (tag ++ " exit motion") (vecBits moved.position, vecBits moved.velocity)
          (vecBits (vec (f expected "position")), vecBits (vec (f expected "velocity")))
        check (tag ++ " exit to ordinary frame") (nat (f expected "row"), (f64 (f expected "frameCounter")).toBits)
          (0, (0 : Float).toBits)
        exit := tick
        resident := none
    else if checkPoint != Json.null then
      let prior := actor (f checkPoint "state")
      let prefixSize := nat (f checkPoint "samples")
      let launchRng ← rawReplay tag rng (randomDraws.extract 0 prefixSize)
      let launched := attempt grid prior state targets launchRng
      let nativeAfter := f row "aiAfter"
      check (tag ++ " attempt RNG") launched.random.state endRng.state
      actorCheck (tag ++ " attempt state") launched.resident nativeAfter
      check (tag ++ " attempt ai0") (launched.state.activityValue launched.resident).toBits
        (arrayFloat nativeAfter "ai" 0).toBits
      if launched.state.active then
        entry := tick
        remembered := prior.activity
        state := launched.state
        stateCheck (tag ++ " entry state") launched.resident state remembered nativeAfter
        let animated := findFrame (move grid launched.resident)
        actorCheck (tag ++ " entry collision and frame") animated (f row "after")
        resident := some animated
    rngCheck tag endRng (f row "rngAfter")
    rng := endRng
  check (label ++ " entry/release/exit") (entry, release, exit) (37, 38, 67)
  check (label ++ " final bow state") state.active false
  IO.println s!"{label}: {samples.size} native NPC frames, entered at {entry}, NewProjectile at {release}, exited at {exit}"

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "Expected native capture")
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let config := f data "config"
  check "native Guide timing and chance table" (nat (f config "attackTime"), num (f config "attackChance") * 2)
    (attackTime, attemptChance)
  let scenarios := arr (f data "scenarios")
  check "native case count" scenarios.size 4
  for scenario in scenarios do replay scenario
