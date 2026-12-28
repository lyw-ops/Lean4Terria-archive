import Lean.Data.Json
import Lean4Terria.OriginalCandleBuffs
import Lean4Terria.UnifiedRandom
open Lean Lean4Terria OriginalCandleBuffs
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def n (j : Json) := j.getNat?.toOption.getD 0
private def i (j : Json) := j.getInt?.toOption.getD 0
private def b (j : Json) := j.getBool?.toOption.getD false
private def s (j : Json) := j.getStr?.toOption.getD ""
private def f := Json.getObjValD
private def check [BEq α] [Repr α] (label : String) (a b : α) : IO Unit := do
  unless a == b do throw (IO.userError s!"{label}: Lean {repr a}, original {repr b}")
private def slots (j : Json) : Slots := {
  types := (arr (f j "types")).map n
  times := (arr (f j "times")).map i }
private def state (label : String) (a : Slots) (rng : UnifiedRandom) (j : Json) : IO Unit := do
  check (label++" all 44 Buff types/timers") a (slots j)
  let random := f j "random"
  check (label++" RNG cursor") rng.state.2 (n (f random "index"))
  check (label++" RNG table") (rng.state.1.map Int32.toInt) ((arr (f random "table")).map i)
private def tickTimers (slots : Slots) (localPlayer : Bool) : Slots := Id.run do
  if !localPlayer then return slots
  let mut result := slots
  -- Fixture Buffs 2,23,48,86,157,350 all use ordinary one-tick decay;
  -- their additional effects do not mutate these slots or consume random samples.
  for index in [:44] do
    if result.types[index]! > 0 && result.times[index]! > 0 then
      result := { result with times := result.times.set! index (result.times[index]!-1) }
  return result

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected native candle trace")
  let j ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let debuffs := (arr (f j "debuffIds")).map n
  for id in [:1000] do check s!"Main.debuff[{id}]" (desktopDebuff id) (debuffs.contains id)
  for m in arr (f j "metadata") do
    check "candle flags" (b (f m "debuff"),b (f m "noTime"),b (f m "timeDoesNotDecrease"),
      n (f m "additiveCap"),b (f m "potionExtended"),b (f m "difficultyExtended"))
      (true,false,false,0,false,false)
  let mut frames := 0
  for trace in arr (f j "traces") do
    let name := s (f trace "name")
    let localPlayer := b (f trace "local")
    let rng := UnifiedRandom.seed (i (f trace "seed"))
    let mut value := slots (f trace "initial")
    let mut immune := Array.replicate 1000 false
    for id in arr (f trace "immune") do immune := immune.set! (n id) true
    state (name++" initial") value rng (f trace "initial")
    for row in arr (f trace "rows") do
      let tag := s!"{name}/{n (f row "tick") }"
      let zones := (Zones.mk (b (f row "water")) (b (f row "peace")) (b (f row "shadow"))).withHeld (n (f row "heldType"))
      let z := f row "zones"
      check (tag++" SceneMetrics held additions") zones (Zones.mk (b (f z "water")) (b (f z "peace")) (b (f z "shadow")))
      state (tag++" entry") value rng (f row "before")
      value ← IO.ofExcept (refresh value {zones,localPlayer,immune})
      state (tag++" refresh") value rng (f row "afterRefresh")
      value := tickTimers value localPlayer
      state (tag++" UpdateBuffs") value rng (f row "afterUpdate")
      value := clearExpired value localPlayer
      state (tag++" cleanup") value rng (f row "after")
      frames := frames+1
  let rejected := match refresh {types := #[86],times := #[1]} {zones := {water := true}} with
    | .error _ => true
    | .ok _ => false
  check "invalid shape rejected" rejected true
  for scene in arr (f j "sceneCases") do
    let tag := s (f scene "name")
    let width := i (f scene "width")
    let height := i (f scene "height")
    let dx := i (f scene "dx")
    let dy := i (f scene "dy")
    let inside := dx ≥ -(width/2) && dx < width-width/2 && dy ≥ -(height/2) && dy < height-height/2
    let id := n (f scene "id")
    let mut counts : Counts := if inside then ({} : Counts).addTile (b (f scene "active")) id (i (f scene "fx")) else {}
    if b (f scene "allThree") then counts := (counts.addTile true 372 0).addTile true 646 0
    check (tag++" native placed-tile counts") #[counts.water,counts.peace,counts.shadow] ((arr (f scene "counts")).map n)
    let zones := counts.zones.withHeld (n (f scene "held"))
    let z := f scene "zones"
    check (tag++" native scene zones") zones (Zones.mk (b (f z "water")) (b (f z "peace")) (b (f z "shadow")))
    for phase in ["randomBefore","randomAfter"] do
      let r := f (f scene phase) "random"
      let rng := UnifiedRandom.seed 901
      check (tag++" scene RNG cursor") rng.state.2 (n (f r "index"))
      check (tag++" scene RNG table") (rng.state.1.map Int32.toInt) ((arr (f r "table")).map i)
  for row in arr (f j "spawnCases") do
    let z := f row "zones"
    let zones := Zones.mk (b (f z "water")) (b (f z "peace")) (b (f z "shadow"))
    let kind := s (f row "kind")
    if kind == "rates" then
      let result := spawnFactors zones {rate := i (f row "rate"),maximum := i (f row "maximum")}
      check "native candle rate/maximum factors" result
        (SpawnNumbers.mk (i (f row "afterRate")) (i (f row "afterMaximum")))
    else if kind == "sky" then
      let y := Float32.ofBits (n (f row "y")).toUInt32
      let surface := ((fromJson? (f row "worldSurface") : Except String Float).toOption.getD 0)
      check "native water/sky factor" (waterSkyFactor zones y surface (i (f row "rate"))) (i (f row "afterRate"))
      check "native sky keeps maximum" (i (f row "maximum")) (i (f row "afterMaximum"))
    else if kind == "shadow" || kind == "chosen" then
      let result := shadowSpawnFlags zones {townNPCs := i (f row "town"),noWorms := b (f row "worms"),noGroundWorms := b (f row "ground")}
      let result := if kind == "chosen" then result.forChosenTile (b (f row "sky")) else result
      check "native shadow/town/worm flags" result
        (SpawnFlags.mk (i (f row "afterTown")) (b (f row "afterWorms")) (b (f row "afterGround")))
    else throw (IO.userError s!"unknown spawn case {kind}")
    state ("native spawn "++kind) {} (UnifiedRandom.seed 902) (f row "random")
  let mut lastCounter : Option Nat := none
  let mut cachedZones : Zones := {}
  for row in arr (f j "sceneCacheCases") do
    let counter := n (f row "counter")
    if lastCounter != some counter then
      cachedZones := if b (f row "perspective") then ({} : Zones).withHeld (n (f row "held")) else {}
      lastCounter := some counter
    let z := f row "zones"
    check "native held scene cache clock" cachedZones (Zones.mk (b (f z "water")) (b (f z "peace")) (b (f z "shadow")))
    check "native lastScan counter" counter (n (f row "lastScan"))
    state "native held scene cache RNG" {} (UnifiedRandom.seed 903) (f row "random")
  IO.println s!"PASS {(arr (f j "traces")).size} scenarios, {frames} continuous native candle updates, 44 Buff slots and complete RNG at four phases; {(arr (f j "sceneCases")).size} actual SceneMetrics.Scan cases; {(arr (f j "spawnCases")).size} rate/sky/shadow fragments; {(arr (f j "sceneCacheCases")).size} cache-clock phases"
