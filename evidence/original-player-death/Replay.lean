import Lean.Data.Json
import Lean4Terria.OriginalCombat
import Lean4Terria.OriginalPlayerDeath
import Lean4Terria.OriginalPlayerRandom

open Lean Lean4Terria
open OriginalPlayerDeath
open OriginalCollision (Grid Vector single)
open OriginalPlayerCollision (Body)

private def field (j : Json) (key : String) := j.getObjValD key
private def int (j : Json) := j.getInt?.toOption.getD 0
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def str (j : Json) := j.getStr?.toOption.getD ""
private def bits (j : Json) : UInt32 :=
  (str j).toList.drop 2 |>.foldl
    (fun n c => n * 16 + (if c.isDigit then c.toNat - 48 else c.toNat - 87).toUInt32) 0
private def vec (j : Json) : Vector :=
  ⟨Float32.ofBits (bits (arr j)[0]!), Float32.ofBits (bits (arr j)[1]!)⟩
private def vecBits (v : Vector) := (v.x.toBits, v.y.toBits)

private def check [BEq α] [Repr α] (path field : String) (actual expected : α) : IO Unit :=
  unless actual == expected do
    throw (IO.userError s!"{path}: {field}: Lean {repr actual}, vanilla {repr expected}")

private def nativeSamples (table : Array Int) (index : Nat) : Array Int := Id.run do
  let mut table := table
  let mut samples := #[]
  for i in [:55] do
    let x := (index + i) % 55 + 1
    let y := (x + 20) % 55 + 1
    let sample := table[x]! - table[y]!
    let sample := if sample == 2147483647 then sample - 1
      else if sample < 0 then sample + 2147483647 else sample
    table := table.set! x sample
    samples := samples.push sample
  return samples

private def samples (random : UnifiedRandom) : Array Int := Id.run do
  let mut random := random
  let mut values := #[]
  for _ in [:55] do
    let (value, next) := random.nextInt
    random := next
    values := values.push value
  return values

private def replayDeath (j : Json) : IO Gravestone := do
  let path := str (field j "name")
  let c {α : Type} [BEq α] [Repr α] := @check α _ _ path
  let before := field j "before"
  let after := field j "after"
  let body : Body := { position := vec (field before "position"), velocity := vec (field before "velocity") }
  let nativeDir := -int (field j "npcSide")
  let slime : OriginalGreenSlime.Slime := {
    position := body.position + ⟨single (-nativeDir * 12) - 0.5, 25⟩ }
  let combat : OriginalCombat.State := { actors := #[.greenSlime slime] }
  let random := UnifiedRandom.seed (int (field j "seed"))
  c "initial player stream" (samples random) (nativeSamples ((arr (field j "beforeRng")).map int) 0)
  let random := OriginalPlayerRandom.initialManaHeatVisuals random
  let (knockback, health, _, random, killer) := combat.contact body { statLife := 4 } random
  c "contact killed player" (health.dead, killer) (true, some "Green Slime")
  c "contact knockback" (vecBits knockback.velocity) (vecBits (vec (field after "velocity")))
  let hitDirection := if knockback.velocity.x > 0 then 1 else -1
  c "hit direction" hitDirection nativeDir
  let (corpse, random) := corpseVelocities hitDirection random
  for (label, velocity) in #[("headVelocity", corpse.head), ("bodyVelocity", corpse.body), ("legVelocity", corpse.legs)] do
    c label (vecBits velocity) (vecBits (vec (field after label)))
  let visible := (field j "visible").getBool?.toOption.getD false
  let calls := (arr (field j "calls")).map (fun stack => (arr stack).map str)
  let categorySize := (int (field j "deathTextCount")).toNat
  let allocations := if visible then 100 else 0
  if categorySize > 0 then
    c "death-dust draws" ((calls.filter (·.contains "Player.KillMe_DustExplosion")).size) (6 * allocations)
    c "death-text draw" ((calls.filter (·.contains "Lang.CreateDeathMessage")).size) 1
  if visible then
    c "empty initial dust pool" (arr (field j "dustBefore")).size 0
    c "100 type-5 allocations" ((arr (field j "dustAfter")).map int) (Array.replicate 100 5)
  let random := consumeBloodDustAllocations allocations random
  let (_, random) := deathTextIndex categorySize random
  let inventory : OriginalItems.Inventory := (arr (field j "inputCoins")).foldl (fun result row =>
    let row := arr row
    result.set! (int row[0]!).toNat (some (.ofItem (int row[1]!).toNat.toUInt16 (int row[2]!).toNat)))
    (Array.replicate 59 none)
  let coins := dropClassicCoins body inventory random
  c "lost coins" (coins.lostCopper : Int) (int (field j "lostCoins"))
  let remaining := coins.inventory.filterMap fun s => do
    let stack ← s
    return #[(stack.item.toNat : Int), stack.count, stack.prefixId.toNat]
  c "remaining coins" remaining ((arr (field j "remainingCoins")).map (fun row => (arr row).map int))
  let nativeDrops := arr (field j "drops")
  c "coin drop slot count" coins.drops.size nativeDrops.size
  for ((drop, native), slot) in (coins.drops.zip nativeDrops).zipIdx do
    c "coin drop slot" (slot : Int) (int (field native "slot"))
    c "coin drop type" (drop.stack.item.toNat : Int) (int (field native "type"))
    c "coin drop count" (drop.stack.count : Int) (int (field native "stack"))
    c "coin drop position" (vecBits drop.position) (vecBits (vec (field native "position")))
    c "coin drop velocity" (vecBits drop.velocity) (vecBits (vec (field native "velocity")))
    c "coin drop age" (drop.age : Int) (int (field native "timeSinceItemSpawned"))
    c "coin grab delay" (drop.delays.grabDelay : Int) (int (field native "grabDelayTime"))
  let nativeText := str (field j "spawnText")
  let [deathMessage, date] := nativeText.splitOn "\n" |
    throw (IO.userError s!"{path}: expected death message and date")
  let inscription := gravestoneInscription deathMessage date
  c "inscription and separator" inscription nativeText
  c "inscription terminator" (date.isEmpty || date.contains '\x00') false
  let (grave, random) := throwGravestone body hitDirection coins.carriedCopper coins.random inscription
  let native := field j "projectile"
  c "projectile type" (grave.projectileType.toNat : Int) (int (field native "type"))
  c "projectile position" (vecBits grave.position) (vecBits (vec (field native "position")))
  c "projectile launch velocity" (vecBits grave.velocity) (vecBits (vec (field native "velocity")))
  c "projectile width, height and AI" (int (field native "width"), int (field native "height"), int (field native "aiStyle"))
    (24, 24, 17)
  c "projectile damage and lifetime" (int (field native "damage"), int (field native "timeLeft"))
    (0, grave.timeLeft)
  c "initial projectile direction" grave.direction (int (field native "direction"))
  let grid : Grid := ⟨4200, 1200, fun _ _ => {}, fun _ => {}⟩
  let random := OriginalPlayerRandom.crackedBrickCheck grid knockback false random
  let random := OriginalPlayerRandom.otherItemRevolverDecay random
  let count := (int (field j "draws")).toNat
  c "ending player stream" (samples random) (nativeSamples ((arr (field j "afterRng")).map int) count)
  return grave

private def fixtureGrid (layout : String) : Grid :=
  ⟨4200, 1200, fun x y =>
    if layout == "wall" && x == 2055 && 278 ≤ y && y < 296 then { id := some 1 }
    else if y == 297 || (y == 296 && (layout != "short-anchor" || x == 2057)) then { id := some 0 }
    else {}, OriginalTileRules.collision⟩

private def replayFlight (path : String) : IO (Nat × Nat) := do
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let mut grave ← replayDeath data
  let c {α : Type} [BEq α] [Repr α] := @check α _ _ path
  let flight := arr (field data "flight")
  let grid := fixtureGrid (str (field data "layout"))
  let capturedTiles := (arr (field data "tiles")).map (fun row => (arr row).map int)
  for i in [:flight.size] do
    let native := flight[i]!
    let step := grave.step grid
    grave := step.projectile
    c s!"flight {i+1} position" (vecBits grave.position) (vecBits (vec (field native "position")))
    c s!"flight {i+1} velocity" (vecBits grave.velocity) (vecBits (vec (field native "velocity")))
    c s!"flight {i+1} rotation" grave.rotation.toBits (bits (field native "rotation"))
    c s!"flight {i+1} direction" grave.direction (int (field native "direction"))
    c s!"flight {i+1} lifetime" (grave.timeLeft : Int) (int (field native "timeLeft"))
    c s!"flight {i+1} active" (grave.timeLeft != 0)
      ((field native "active").getBool?.toOption.getD false)
    let some placement := step.placement | continue
    c "tile 85 footprint and frames"
      (placement.frames.map fun (x, y, fx, fy) => #[(x : Int), y, fx, fy]) capturedTiles
    c "full sign text" placement.inscription (str (field data "landedText"))
    if let .arr coords := field data "signOrigin" then
      c "sign origin" #[(placement.x : Int), placement.y] (coords.map int)
    c "picked gravestone" (arr (field data "recovered") |>.map (fun drop => (int (field drop "type"), int (field drop "stack"))))
      #[(((itemForTileStyle placement.style).getD 0).toNat, 1)]
    c "removed footprint" (arr (field data "tilesAfterBreak")).size 0
    IO.println s!"{path}: placed on projectile update {i+1}, style {placement.style}"
    return (1, i + 1)
  c "no placement" capturedTiles.size 0
  IO.println s!"{path}: placement blocked for {flight.size} updates"
  return (0, flight.size)

def main (args : List String) : IO Unit := do
  let matrix :: flights := args | throw (IO.userError "Expected the death capture matrix")
  let cases := arr (← IO.ofExcept (Json.parse (← IO.FS.readFile matrix)))
  for sample in cases do discard <| replayDeath sample
  IO.println s!"{cases.size} Classic contact deaths matched"
  let mut placed := 0
  let mut frames := 0
  for flight in flights do
    let (count, updates) ← replayFlight flight
    placed := placed + count
    frames := frames + updates
  IO.println s!"{flights.length} flights, {placed} gravestones placed, {frames} projectile updates matched"
