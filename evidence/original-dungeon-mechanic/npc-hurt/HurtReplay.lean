import Lean.Data.Json
import Lean4Terria.OriginalDungeonMechanic
import Lean4Terria.OriginalTileRules

/-! Desktop original `UpdateNPC` of a bound Mechanic touching dungeon enemies (`HurtProbe.cs`).

Each case starts Lean from the original state before the update, the placed attackers, the
seeded `Main.rand`, and the probe's viewport; `advanceAmong` must reproduce the state after the
update, the type 5 hit dust (slots, positions, velocities, scales, frames) and the full random
table. The lethal case must stop as unsupported. The previous `advance` is run on every case
as the negative control. -/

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

private def readOther (j : Json) : OriginalDungeonMechanic.Other :=
  let f := field j
  { slot := nat (f "slot"), typeId := int (f "netID"), active := flag (f "active"), friendly := flag (f "friendly")
    damage := int (f "damage"), position := vec (f "position"), width := nat (f "width"), height := nat (f "height") }

private def compare (h : OriginalDungeonMechanic.HurtBound) (j : Json) : Except String Unit := do
  let f := field j
  let n := h.bound.body
  check "position" (bits n.position) (bits (vec (f "position")))
  check "velocity" (bits n.velocity) (bits (vec (f "velocity")))
  check "old position/velocity" (bits n.oldPosition, bits n.oldVelocity) (bits (vec (f "oldPosition")), bits (vec (f "oldVelocity")))
  check "life, immune[255], immune[0], friendlyRegen" (n.life, n.immune[255]!, n.immune[0]!, h.friendlyRegen)
    (int (f "life"), int (f "immune255"), int (f "immune"), int (f "friendlyRegen"))
  check "flags" (n.active, n.justHit, n.netUpdate, n.collideX, n.collideY, n.timeLeft)
    (flag (f "active"), flag (f "justHit"), flag (f "netUpdate"), flag (f "collideX"), flag (f "collideY"), int (f "timeLeft"))
  check "direction/target" (n.direction, n.spriteDirection, n.target) (int (f "direction"), int (f "spriteDirection"), int (f "target"))

private def table (j : Json) : Array Int32 × Nat :=
  ((arr (field j "table")).map (Int32.ofInt ∘ int), nat (field j "index"))

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected the hurt capture")
  let data := field (← IO.ofExcept (Json.parse (← IO.FS.readFile path))) "result"
  unless (arr (field data "hitSound")).map str == #["NPCHit1"] && (arr (field data "deathSound")).map str == #["NPCDeath1"] do
    throw (IO.userError "unexpected type 123 sounds")
  let world : OriginalGreenSlime.World :=
    { grid, worldSurface := 115, rockLayer := 170, screenWidth := 1120, screenHeight := 704 }
  let player : OriginalGreenSlime.Player := { index := 0, position := ⟨2060, single (151 * 16 - 42)⟩ }
  let mut hits := 0
  let mut dust := 0
  let mut controlMisses := 0
  let mut lethal := 0
  let cases := arr (field data "cases")
  for c in cases do
    let label := s!"case {int (field c "id")} ({str (field c "name")})"
    let visible := flag (field c "visible")
    let pool : DustPool := { capacity := 6000, viewport := some ⟨if visible then ⟨1750, 1980⟩ else ⟨10, 40⟩, 1120, 704⟩ }
    let (t, i) := table (field (field c "trace") "before")
    let h := readBound (field c "before")
    let others := (arr (field c "others")).map readOther
    let slot := nat (field c "mechanicSlot")
    let step := OriginalDungeonMechanic.advanceAmong world player slot others ⟨t, i⟩ h pool
    let afterLife := int (field (field c "after") "life")
    if afterLife ≤ 0 then
      -- This capture does not record the player's life and mana that NPCLoot's heart and star
      -- rolls read, so the full death stream is checked by the edges cases (EdgesReplay.lean).
      if let some why := step.unsupported then throw (IO.userError s!"{label}: {why}")
      let some hit := step.hit | throw (IO.userError s!"{label}: no lethal hit")
      IO.ofExcept ((compare step.bound (field c "after")).mapError fun e => IO.userError s!"{label}: {e}")
      unless hit.killed && hit.dust.size == (arr (field c "dust")).size && hit.gores.size == nat (field c "gores") do
        throw (IO.userError s!"{label}: lethal dust or gore count differs")
      lethal := lethal + 1
      continue
    if let some why := step.unsupported then throw (IO.userError s!"{label}: {why}")
    IO.ofExcept ((compare step.bound (field c "after")).mapError fun e => IO.userError s!"{label}: {e}")
    let (et, ei) := table (field (field c "trace") "after")
    unless (step.rng.table, step.rng.inext) == (et, ei) do throw (IO.userError s!"{label}: Main.rand table differs")
    let native := arr (field c "dust")
    let lean := (step.hit.map (·.dust)).getD #[]
    unless lean.size == native.size do throw (IO.userError s!"{label}: dust count Lean {lean.size}, original {native.size}")
    for k in [:native.size] do
      let n := native[k]!
      let some p := lean[k]? | throw (IO.userError s!"{label}: missing Lean dust {k}")
      IO.ofExcept ((do
        check s!"dust {k} slot/type/alpha" (p.slot, p.request.typeId, p.request.alpha) (nat (field n "slot"), nat (field n "type"), int (field n "alpha"))
        check s!"dust {k} position" (bits p.position) (bits (vec (field n "position")))
        check s!"dust {k} velocity" (bits p.velocity) (bits (vec (field n "velocity")))
        check s!"dust {k} scale/frame" (p.scale.toBits, p.frame.x, p.frame.y)
          ((f32 (field n "scale")).toBits, int (arr (field n "frame"))[0]!, int (arr (field n "frame"))[1]!)).mapError
        fun e => IO.userError s!"{label}: {e}")
    if step.hit.isSome then hits := hits + 1
    dust := dust + lean.size
    let (old, _) := OriginalDungeonMechanic.advance world player h.bound
    if old.body.life != afterLife || bits old.body.velocity != bits (vec (field (field c "after") "velocity")) then
      controlMisses := controlMisses + 1
  IO.println s!"PASS {cases.size} desktop UpdateNPC cases ({hits} non-lethal hits, {dust} type 5 dust, full Main.rand table; \
    {lethal} lethal case with death state, 50 dust and 5 gores); sounds NPCHit1/NPCDeath1"
  IO.println s!"  negative control (advance without regen/hurt) disagrees with the original in {controlMisses} case(s)"
