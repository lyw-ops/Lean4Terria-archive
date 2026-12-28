import Lean.Data.Json
import Lean4Terria.OriginalDungeonMechanic
import Lean4Terria.OriginalTileRules

/-! Natural bound Mechanic traces through `OriginalDungeonMechanic.advanceAmong`.

The Mechanic starts from the original `Spawner.SpawnNPC` anchor and then carries the Lean state.
Each update receives the original `Main.rand` table at its `UpdateNPC` entry (other NPC slots
draw before it) and the other slots as `GetHurtByOtherNPCs` reads them. The dedicated-server
host makes no hit dust, so the dust pool is disabled. The previous `advance`, which has no
regeneration or hostile-NPC damage, runs alongside on the same inputs as a negative control. -/

open Lean Lean4Terria
open OriginalGreenSlime (Slime Rng)
open OriginalCollision (Vector Grid)
open OriginalWorld (LiquidKind)

private def arr (j : Json) : Array Json := j.getArr?.toOption.getD #[]
private def int (j : Json) : Int := j.getInt?.toOption.getD 0
private def nat (j : Json) : Nat := (int j).toNat
private def flag (j : Json) : Bool := j.getBool?.toOption.getD (int j != 0)
private def f64 (j : Json) : Float := (j.getNum?.toOption.getD 0).toFloat
private def f32 (j : Json) : Float32 := Float32.ofBits (nat j).toUInt32
private def field (j : Json) (k : String) : Json := j.getObjValD k

private def vec (j : Json) : Vector :=
  let a := arr j
  ⟨f32 a[0]!, f32 a[1]!⟩

private def bits (v : Vector) : UInt32 × UInt32 := (v.x.toBits, v.y.toBits)

private def readRng (j : Json) : Rng :=
  ⟨(arr (field j "table")).map (Int32.ofInt ∘ int), nat (field j "index")⟩

private def readFlags (j : Json) : Array Bool := Id.run do
  let a := arr j
  let mut flags := Array.replicate (nat (arr a.back!)[1]!) false
  for v in a do
    if let .ok index := v.getNat? then flags := flags.set! index true
  return flags

private def readGrid (j : Json) : Grid :=
  let f := field j
  let cells := (arr (f "tiles")).foldl (init := ({} : Std.HashMap (Nat × Nat) OriginalWorld.Tile)) fun cells value =>
    let a := arr value
    let slope := nat a[5]!
    let amount := nat a[6]!
    let kind : LiquidKind := match nat a[7]! with
      | 1 => .lava | 2 => .honey | 3 => .shimmer | _ => .water
    cells.insert (nat a[0]!, nat a[1]!) {
      id := if flag a[10]! then some (nat a[2]!).toUInt16 else none
      frame := some (int a[8]!, int a[9]!)
      shape := if flag a[3]! then .halfBlock else if slope == 0 then .full else .slope slope.toUInt8
      actuated := flag a[4]!, wall := (nat a[11]!).toUInt16, tilePaint := (nat a[12]!).toUInt8
      liquid := if amount == 0 then none else some ⟨kind, amount.toUInt8⟩ }
  let solid := readFlags (f "tileSolid")
  let top := readFlags (f "tileSolidTop")
  let platform := readFlags (f "platforms")
  { width := nat (f "width"), height := nat (f "height")
    tileAt := fun x y => cells.getD (x, y) {}
    rules := fun id =>
      { solid := solid[id.toNat]?.getD false, solidTop := top[id.toNat]?.getD false
        platform := platform[id.toNat]?.getD false
        closedDoor := (OriginalTileRules.collision id).closedDoor } }

private def readPlayer (j : Json) : OriginalGreenSlime.Player :=
  let f := field j
  { index := 1, active := flag (f "active"), dead := flag (f "dead"), ghost := flag (f "ghost")
    position := vec (f "position"), width := nat (f "width"), height := nat (f "height")
    aggro := int (f "aggro"), itemAnimation := int (f "itemAnimation") }

private def readOther (slot : Nat) (j : Json) : OriginalDungeonMechanic.Other :=
  let f := field j
  { slot, typeId := int (f "netID"), active := flag (f "active"), friendly := flag (f "friendly")
    damage := int (f "damage"), position := vec (f "position"), width := nat (f "width"), height := nat (f "height") }

private def check [BEq α] [Repr α] (label : String) (a b : α) : Except String Unit := do
  unless a == b do throw s!"{label}: Lean {repr a}, original {repr b}"

/-- Every field this path reads or writes, as the original reports it after `UpdateNPC`. -/
private def compare (h : OriginalDungeonMechanic.HurtBound) (j : Json) : Except String Unit := do
  let f := field j
  let n := h.bound.body
  check "position" (bits n.position) (bits (vec (f "position")))
  check "velocity" (bits n.velocity) (bits (vec (f "velocity")))
  check "old position/velocity" (bits n.oldPosition, bits n.oldVelocity) (bits (vec (f "oldPosition")), bits (vec (f "oldVelocity")))
  check "life, immune[255], friendlyRegen" (n.life, n.immune[255]!, h.friendlyRegen)
    (int (f "life"), int (f "immune255"), int (f "friendlyRegen"))
  check "justHit, netUpdate, active, timeLeft" (n.justHit, n.netUpdate, n.active, n.timeLeft)
    (flag (f "justHit"), flag (f "netUpdate"), flag (f "active"), int (f "timeLeft"))
  check "direction, sprite, target" (n.direction, n.directionY, n.spriteDirection, n.target, n.oldTarget)
    (int (f "direction"), int (f "directionY"), int (f "spriteDirection"), int (f "target"), int (f "oldTarget"))
  check "collision" (n.collideX, n.collideY, n.stairFall) (flag (f "collideX"), flag (f "collideY"), flag (f "stairFall"))

def main (args : List String) : IO Unit := do
  for path in args do
    let trace ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
    let geometry := field trace "geometry"
    let world : OriginalGreenSlime.World :=
      { grid := readGrid geometry, worldSurface := f64 (field geometry "surface"), rockLayer := f64 (field geometry "rock") }
    let mut mechanics : Std.HashMap Nat OriginalDungeonMechanic.HurtBound := {}
    let mut controls : Std.HashMap Nat OriginalDungeonMechanic.Bound := {}
    let mut updates := 0
    let mut hits : Array (Nat × Nat × Int × Int) := #[]
    let mut regens := 0
    let mut firstControlMiss : Option Nat := none
    let mut deaths := 0
    -- A scripted Mechanic (dedicated-server death check) starts at its scripted life.
    if let .ok scripted := trace.getObjVal? "scripted" then
      if !scripted.isNull then
        let bound := OriginalDungeonMechanic.spawn world (int (field scripted "x")) (int (field scripted "y"))
        let bound : OriginalDungeonMechanic.Bound := ⟨{ bound.body with life := int (field scripted "life") }⟩
        mechanics := mechanics.insert (nat (field scripted "slot")) { bound }
        controls := controls.insert (nat (field scripted "slot")) bound
    for row in arr (field trace "rows") do
      let tick := nat (field row "tick")
      let clock := field row "clock"
      let world := { world with dayTime := flag (field clock "dayTime") }
      for b in arr (field row "spawns") do
        if int (field b "netId") != 123 then continue
        let bound := OriginalDungeonMechanic.spawn world (int (field b "x")) (int (field b "y"))
        mechanics := mechanics.insert (nat (field b "slot")) { bound }
        controls := controls.insert (nat (field b "slot")) bound
      let player := readPlayer (field row "player")
      let before := arr (field row "slotsBefore")
      let after := arr (field row "slots")
      for record in arr (field row "npcs") do
        let slot := nat (field (field record "before") "whoAmI")
        let label := s!"{path} tick {tick} slot {slot}"
        let some h := mechanics[slot]? | throw (IO.userError s!"{label}: no Mechanic birth")
        let others := (Array.range before.size).filterMap fun i =>
          if i == slot then none else some (readOther i (if i < slot then after[i]! else before[i]!))
        let entry := readRng (field record "beforeRng")
        let p := field row "player"
        -- NPCLoot's heart and star rolls read the local player's life and mana when recorded.
        let needs (now max : String) := match (field p now).getInt?, (field p max).getInt? with
          | .ok a, .ok b => a < b
          | _, _ => false
        let loot : OriginalCombat.Loot.Context :=
          { grid := some world.grid, needsLife := needs "statLife" "statLifeMax2", needsMana := needs "statMana" "statManaMax2" }
        let step := OriginalDungeonMechanic.advanceAmong world player slot others entry h (loot := loot)
        if let some why := step.unsupported then throw (IO.userError s!"{label}: {why}")
        IO.ofExcept ((compare step.bound (field record "after")).mapError fun e => IO.userError s!"{label}: {e}")
        let expected := readRng (field record "afterRng")
        unless (step.rng.table, step.rng.inext) == (expected.table, expected.inext) do
          throw (IO.userError s!"{label}: Main.rand table after the update differs")
        if let some hit := step.hit then hits := hits.push (tick, hit.attacker, hit.damage, hit.direction)
        if step.bound.bound.body.life > h.bound.body.life then regens := regens + 1
        if step.hit.any (·.killed) then deaths := deaths + 1
        mechanics := mechanics.insert slot step.bound
        -- Negative control: the previous advance on the same inputs.
        if let some old := controls[slot]? then
          let (next, _) := OriginalDungeonMechanic.advance world player old
          controls := controls.insert slot next
          if firstControlMiss.isNone &&
              (next.body.life != int (field (field record "after") "life") ||
               bits next.body.velocity != bits (vec (field (field record "after") "velocity"))) then
            firstControlMiss := some tick
        updates := updates + 1
    IO.println s!"PASS {path}: {updates} Mechanic updates; hits (tick, attacker slot, damage, direction) {hits}; \
      {regens} regeneration ticks, {deaths} deaths; full Main.rand table after every update"
    match firstControlMiss with
    | some tick => IO.println s!"  negative control (advance without regen/hurt) first diverges at tick {tick}"
    | none => IO.println "  negative control never diverged"
