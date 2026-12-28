import Lean.Data.Json
import NightHarness

open Lean Lean4Terria
open OriginalForestResidentNight (Context State ViewPlayer)
open OriginalForestGuide (Activity Kind Resident World)
open OriginalCollision (Grid Vector)

private def field (j : Json) := j.getObjValD
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def str (j : Json) := j.getStr?.toOption.getD ""
private def int (j : Json) := j.getInt?.toOption.getD 0
private def nat (j : Json) := j.getNat?.toOption.getD 0
private def flag (j : Json) := j.getBool?.toOption.getD false
private def f32 (j : Json) := Float32.ofBits (nat j).toUInt32
private def f64 (j : Json) := Float.ofBits (nat j).toUInt64
private def vec (j : Json) : Vector := ⟨f32 (arr j)[0]!, f32 (arr j)[1]!⟩
private def bits (v : Vector) := #[v.x.toBits, v.y.toBits]
private def pair (j : Json) : Int × Int := (int (arr j)[0]!, int (arr j)[1]!)

private def check [BEq α] [Repr α] (tag : String) (actual expected : α) : IO Unit :=
  unless actual == expected do throw (IO.userError s!"{tag}: Lean {repr actual}, desktop {repr expected}")

private def rngCheck (tag : String) (rng : UnifiedRandom) (j : Json) : IO Unit := do
  let (table, index) := rng.state
  check (tag ++ " RNG index") index (nat (field j "index"))
  check (tag ++ " RNG full table") (table.map Int32.toInt) ((arr (field j "table")).map int)

private def fixtureGrid (fixture : Json) (tick : Nat) : Grid :=
  let chair := int (field fixture "ChairX")
  let removed := nat (field fixture "RemoveChairAt")
  let actorTile := (int (field fixture "X")) / 16
  { width := 420, height := 290
    tileAt := fun x y =>
      if y ≥ 150 then
        let brick := flag (field fixture "Brick") && (Int.ofNat x - actorTile).natAbs ≤ 4
        { id := some (if brick then 41 else 0) }
      else if (removed == 0 || tick < removed) && (x : Int) == chair && (y == 148 || y == 149) then
        { id := some 15
          frame := some (int (field fixture "ChairFrameX"), int (field fixture "ChairFrameY") + (y - 148 : Nat) * 18) }
      else {}
    rules := fun id => { solid := id == 0 || id == 41 } }

private def firstState (j : Json) : State :=
  let ai := arr (field j "ai")
  let localAI := arr (field j "local")
  let mode := (f32 ai[0]!).toInt32.toInt
  let activity : Activity := match mode with
    | 1 => .walking
    | 2 => .pausing
    | 7 => .talking
    | 8 => .cornered
    | _ => .idle
  let kind : Kind := if nat (field j "type") == 37 then .oldMan else .guide
  { sitting := mode == 5
    resident := {
      kind, activity, position := vec (field j "position"), velocity := vec (field j "velocity")
      oldPosition := vec (field j "oldPosition"), oldVelocity := vec (field j "oldVelocity")
      direction := int (field j "direction"), directionY := int (field j "directionY")
      spriteDirection := int (field j "spriteDirection"), target := int (field j "target")
      homeTile := pair (field j "home"), homeless := flag (field j "homeless")
      frameRow := nat (arr (field j "frame"))[1]! / 56, frameCounter := f64 (field j "frameCounter")
      life := int (field j "life"), collideX := flag (field j "collideX"), collideY := flag (field j "collideY")
      stairFall := flag (field j "stairFall"), active := flag (field j "active"), wet := flag (field j "wet")
      gfxOffY := f32 (field j "gfxOffY"), stepSpeed := f32 (field j "stepSpeed")
      timer := f32 ai[1]!, talkTarget := (f32 ai[2]!).toUInt64.toNat, turnTimer := f32 localAI[3]!
    } }

private def actorCheck (tag : String) (state : State) (j : Json) (movement : Bool) : IO Unit := do
  let n := state.resident
  let old := firstState j
  let m := old.resident
  check (tag ++ " position") (bits n.position) (bits m.position)
  check (tag ++ " velocity") (bits n.velocity) (bits m.velocity)
  check (tag ++ " directions") (n.direction, n.directionY) (m.direction, m.directionY)
  check (tag ++ " home and homeless") (n.homeTile, n.homeless) (m.homeTile, m.homeless)
  check (tag ++ " mode") state.aiValue.toBits old.aiValue.toBits
  check (tag ++ " timers") (n.timer.toBits, n.turnTimer.toBits, n.talkTarget) (m.timer.toBits, m.turnTimer.toBits, m.talkTarget)
  check (tag ++ " active health target") (n.active, n.life, n.target) (m.active, m.life, m.target)
  if movement then
    check (tag ++ " sprite") (n.frameRow, n.frameCounter.toBits, n.spriteDirection)
      (m.frameRow, m.frameCounter.toBits, m.spriteDirection)
    check (tag ++ " oldPosition") (bits n.oldPosition) (bits m.oldPosition)
    check (tag ++ " oldVelocity") (bits n.oldVelocity) (bits m.oldVelocity)
    check (tag ++ " collision") (n.collideX, n.collideY, n.stairFall, n.wet)
      (m.collideX, m.collideY, m.stairFall, m.wet)
    check (tag ++ " step effects") (n.gfxOffY.toBits, n.stepSpeed.toBits) (m.gfxOffY.toBits, m.stepSpeed.toBits)

private def replay (config item : Json) : IO (Nat × Nat × Nat × Nat) := do
  let fixture := field item "fixture"
  let name := str (field fixture "Label")
  let rows := arr (field item "trajectory")
  let mut state := firstState (field rows[0]! "before")
  let mut random := UnifiedRandom.seed (int (field fixture "Seed"))
  let mut bow : OriginalForestGuideBow.State := {}
  let mut samplesTotal := 0
  let mut teleports := 0
  let mut seatedFrames := 0
  let player : ViewPlayer := { position := ⟨OriginalCollision.single (int (field fixture "PlayerX")), 2358⟩ }
  let occupied := if flag (field fixture "OccupiedChair") then #[(int (field fixture "ChairX"), 149)] else #[]
  let dungeon := (int (field fixture "DungeonX"), int (field fixture "DungeonY"))
  for (row, i) in rows.zipIdx do
    let tag := s!"{name} tick {i + 1}"
    let dayTime := flag (field row "day")
    let time := (field row "time").getInt?.toOption.getD 0
    let grid := fixtureGrid fixture (i + 1)
    let world : World := {
      grid, dungeon, dayTime, players := #[{ position := player.position }]
      time := time.toFloat, surface := 150, rockLayer := 240 }
    let context : Context := {
      grid, dungeon, dayTime, players := #[player], occupiedSeats := occupied
      screenWidth := nat (field config "sWidth"), screenHeight := nat (field config "sHeight")
      safeX := nat (field config "safeX"), safeY := nat (field config "safeY") }
    actorCheck (tag ++ " before") state (field row "before") true
    rngCheck (tag ++ " before") random (field row "rngBefore")
    let result ← match OriginalForestGuide.step world context random state bow with
      | .ok result => pure result
      | .error boundary => throw (IO.userError s!"{tag}: shared town boundary {repr boundary}")
    let events := arr (field row "events")
    let rest := events[0]!
    check (tag ++ " resting helper current") result.location.current (int (field rest "x"), int (field rest "y"))
    check (tag ++ " resting helper output") result.location.rest (int (field rest "hx"), int (field rest "hy"))
    let point := fun event => (int (field event "x"), int (field event "y"))
    let nativeTeleport := (events.find? (fun event => str (field event "kind") == "teleport")).map point
    let seatAttempts := (events.filter (fun event => str (field event "kind") == "trySit")).map point
    check (tag ++ " teleport") result.teleport nativeTeleport
    check (tag ++ " forced seat") result.seatAttempts seatAttempts
    let raw := arr (field row "samples")
    let mut unfolded := random
    for (raw, sample) in raw.zipIdx do
      let (value, next) := unfolded.nextInt
      check s!"{tag} raw sample {sample}" value (int raw)
      unfolded := next
    check (tag ++ " raw sample count and resulting table") result.random.state unfolded.state
    let nativeRolls := (arr (field row "rolls")).map (fun j => (int (field j "lower"), int (field j "upper"), int (field j "value")))
    check (tag ++ " bounded rolls") (result.rolls.map fun roll => (roll.lower, roll.upper, roll.value)) nativeRolls
    rngCheck (tag ++ " after") result.random (field row "rngAfter")
    actorCheck (tag ++ " after town AI") result.afterAI (field row "aiAfter") false
    actorCheck (tag ++ " after NPC.UpdateNPC") result.night (field row "after") true
    state := result.night
    random := result.random
    bow := result.bow
    samplesTotal := samplesTotal + raw.size
    teleports := teleports + if result.teleport.isSome then 1 else 0
    seatedFrames := seatedFrames + if state.sitting then 1 else 0
  IO.println s!"{name}: {rows.size}/{rows.size} ticks, {samplesTotal} samples, {teleports} teleports, {seatedFrames} seated"
  return (rows.size, samplesTotal, teleports, seatedFrames)

def main (args : List String) : IO Unit := do
  let some path := args.head? | throw (IO.userError "Pass native.json")
  let native ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let config := field native "config"
  check "native chair types" ((arr (field config "sitterTiles")).map nat) #[15, 497]
  let cases := arr (field native "cases")
  check "scene count" cases.size 17
  let mut ticks := 0
  let mut samples := 0
  let mut teleports := 0
  let mut seats := 0
  for case in cases do
    let (nt, ns, np, nc) ← replay config case
    ticks := ticks + nt
    samples := samples + ns
    teleports := teleports + np
    seats := seats + nc
  IO.println s!"PASS {cases.size} scenes, {ticks} ticks, {samples} samples, {teleports} teleports, {seats} seated"
