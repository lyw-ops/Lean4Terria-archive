import Lean.Data.Json
import Lean4Terria.OriginalDungeonMechanic
import Lean4Terria.OriginalTileRules

/-! Desktop original death-by-NPC and rescue updates of a bound Mechanic (`HurtProbe.cs` edges).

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


private def compareDrops (label : String) (drops : Array OriginalItems.Drop) (j : Json) : Except String Unit := do
  let list := arr j
  check s!"{label} drop count" drops.size list.size
  for k in [:list.size] do
    let some d := drops[k]? | throw "missing drop"
    let f := field list[k]!
    check s!"{label} drop {k}" (d.stack.item.toNat, d.stack.count, bits d.position, bits d.velocity)
      (nat (f "type"), nat (f "count"), bits (vec (f "position")), bits (vec (f "velocity")))

private def compareDust (label : String) (lean : Array OriginalForestGuideArrow.DustParticle) (native : Json) :
    Except String Unit := do
  let native := arr native
  check s!"{label} dust count" lean.size native.size
  for k in [:native.size] do
    let some p := lean[k]? | throw "missing dust"
    let n := native[k]!
    check s!"{label} dust {k}" (p.slot, p.request.typeId, bits p.position, bits p.velocity, p.scale.toBits)
      (nat (field n "slot"), nat (field n "type"), bits (vec (field n "position")), bits (vec (field n "velocity")),
       (f32 (field n "scale")).toBits)

def main (args : List String) : IO Unit := do
  let [path, namesPath] := args | throw (IO.userError "expected the edges capture and the Mechanic name list")
  let cases := arr (field (← IO.ofExcept (Json.parse (← IO.FS.readFile path))) "result")
  let names := (arr (← IO.ofExcept (Json.parse (← IO.FS.readFile namesPath)))).map str
  let world : OriginalGreenSlime.World :=
    { grid, worldSurface := 115, rockLayer := 170, screenWidth := 1120, screenHeight := 704 }
  let player : OriginalGreenSlime.Player := { index := 0, position := ⟨2060, single (151 * 16 - 42)⟩ }
  let mut deaths := 0
  let mut rescues := 0
  let mut stillControl := 0
  let mut serverControl := 0
  let mut rescueControl := 0
  let mut sameTickHits := 0
  for c in cases do
    let label := s!"case {int (field c "id")} ({str (field c "name")})"
    let visible := flag (field c "visible")
    let pool : DustPool := { capacity := 6000, viewport := some ⟨if visible then ⟨1750, 1980⟩ else ⟨10, 40⟩, 1120, 704⟩ }
    let loot : OriginalCombat.Loot.Context :=
      { grid := some grid, needsLife := int (field c "playerLife") < 100, needsMana := int (field c "playerMana") < 20 }
    let (t, i) := table (field (field c "trace") "before")
    let (et, ei) := table (field (field c "trace") "after")
    let h := readBound (field c "before")
    let others := (arr (field c "others")).map readOther
    let slot := nat (field c "mechanicSlot")
    let after := field c "after"
    if str (field c "kind") == "death" then
      let step := OriginalDungeonMechanic.advanceAmong world player slot others ⟨t, i⟩ h pool loot
      if let some why := step.unsupported then throw (IO.userError s!"{label}: {why}")
      let some hit := step.hit | throw (IO.userError s!"{label}: no hit")
      unless hit.killed && !step.bound.bound.body.active do throw (IO.userError s!"{label}: not killed")
      IO.ofExcept ((compare step.bound after).mapError fun e => IO.userError s!"{label}: {e}")
      unless (step.rng.table, step.rng.inext) == (et, ei) do throw (IO.userError s!"{label}: Main.rand table differs")
      IO.ofExcept ((do
        compareDust label hit.dust (field c "dust")
        let gores := arr (field c "gores")
        check s!"{label} gore count" hit.gores.size gores.size
        for k in [:gores.size] do
          let some g := hit.gores[k]? | throw "missing gore"
          let n := field gores[k]!
          check s!"{label} gore {k}" (g.typeId, bits g.position, bits g.velocity)
            (nat (n "type"), bits (vec (n "position")), bits (vec (n "velocity")))
        compareDrops label hit.drops (field c "drops")).mapError fun e => IO.userError e)
      deaths := deaths + 1
      -- Controls: stopping at the death position, and the dedicated-server (no effects) stream.
      let deathSpot := h.bound.body.position
      if bits deathSpot != bits (vec (field after "position")) then stillControl := stillControl + 1
      let server := OriginalDungeonMechanic.advanceAmong world player slot others ⟨t, i⟩ h { enabled := false } loot
      if (server.rng.table, server.rng.inext) != (et, ei) then serverControl := serverControl + 1
    else
      let step := OriginalDungeonMechanic.rescueAmong world player slot others names ⟨t, i⟩ h pool loot
      if let some why := step.unsupported then throw (IO.userError s!"{label}: {why}")
      let r := step.resident
      let f := field after
      IO.ofExcept ((do
        check s!"{label} type" (int (f "type")) 124
        check s!"{label} name" r.name (str (f "givenName"))
        check s!"{label} life, friendlyRegen, immune[255]" (r.life, r.friendlyRegen, r.hostileImmunity)
          (int (f "life"), nat (f "friendlyRegen"), nat (f "immune255"))
        check s!"{label} position/velocity" (bits r.position, bits r.velocity) (bits (vec (f "position")), bits (vec (f "velocity")))
        check s!"{label} direction/target" (r.direction, r.target) (int (f "direction"), int (f "target"))
        check s!"{label} home" (r.homeTile, r.homeless) ((int (arr (f "homeTile"))[0]!, int (arr (f "homeTile"))[1]!), flag (f "homeless"))
        compareDust label ((step.hit.map (fun (x : OriginalDungeonMechanic.Hit) => x.dust)).getD #[]) (field c "dust")).mapError fun e => IO.userError e)
      unless (step.rng.table, step.rng.inext) == (et, ei) do throw (IO.userError s!"{label}: Main.rand table differs")
      if let some hit := step.hit then
        sameTickHits := sameTickHits + 1
        let ai := arr (f "ai")
        let some timer := hit.panic | throw (IO.userError s!"{label}: town hit without a panic roll")
        unless (single timer).toBits == (f32 ai[1]!).toBits && (f32 ai[0]!) == 1 && r.timer.toBits == (f32 ai[1]!).toBits do
          throw (IO.userError s!"{label}: panic ai[0]/ai[1] Lean (1, {timer}), original ({(f32 ai[0]!)}, {(f32 ai[1]!)})")
      rescues := rescues + 1
      let (old, oldRng) := OriginalDungeonMechanic.rescue world player h.bound names ⟨t, i⟩
      if (old.life, old.friendlyRegen, old.hostileImmunity) != (int (f "life"), nat (f "friendlyRegen"), nat (f "immune255")) ||
          (oldRng.table, oldRng.inext) != (et, ei) then rescueControl := rescueControl + 1
  IO.println s!"PASS {deaths} death-by-NPC updates (dust, gores, NPCLoot drops, inactive slot, post-death movement, \
    full Main.rand) and {rescues} rescue updates ({sameTickHits} hit in the rescue update itself)"
  IO.println s!"  negative controls: stopping at the death spot misses {stillControl}/{deaths}; a pool without dust \
    misses the desktop stream in {serverControl}/{deaths} (the 2 off-screen deaths make no dust anyway); the previous rescue misses {rescueControl}/{rescues}"
