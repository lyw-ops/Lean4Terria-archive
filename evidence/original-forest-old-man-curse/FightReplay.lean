import Lean.Data.Json
import Lean4Terria.OriginalCombat

open Lean Lean4Terria
open OriginalForestOldManCurse (Part Slot LocalTarget)
open OriginalCollision (Vector)

def field (j : Json) (key : String) : Json := (j.getObjVal? key).toOption.getD .null
def arr (j : Json) : Array Json := j.getArr?.toOption.getD #[]
def getNat (j : Json) : Nat := j.getNat?.toOption.getD 0
def getInt (j : Json) : Int := j.getInt?.toOption.getD 0
def getBool (j : Json) : Bool := j.getBool?.toOption.getD false
def getF (j : Json) : Float32 := Float32.ofBits (getNat j).toUInt32

def vec (j : Json) : Vector :=
  let a := arr j
  ⟨getF a[0]!, getF a[1]!⟩

def part (j : Json) : Part :=
  let n := fun key => getNat (field j key)
  let i := fun key => getInt (field j key)
  let ai := arr (field j "ai")
  {
    slot := n "slot", typeId := n "type", position := vec (field j "position"), velocity := vec (field j "velocity")
    width := n "width", height := n "height", life := i "life", lifeMax := n "lifeMax"
    damage := n "damage", defense := n "defense", aiStyle := n "aiStyle", target := n "target"
    direction := i "direction", directionY := i "directionY", spriteDirection := i "spriteDirection"
    rotation := getF (field j "rotation"), ai0 := getF ai[0]!, ai1 := getF ai[1]!, ai2 := getF ai[2]!, ai3 := getF ai[3]!
    timeLeft := n "timeLeft", netUpdate := getBool (field j "netUpdate"), active := getBool (field j "active") }

def fields (p : Part) : Array (String × String) :=
  #[
    ("active", toString p.active), ("life", toString p.life), ("timeLeft", toString p.timeLeft),
    ("x", toString p.position.x.toBits), ("y", toString p.position.y.toBits),
    ("vx", toString p.velocity.x.toBits), ("vy", toString p.velocity.y.toBits), ("rotation", toString p.rotation.toBits),
    ("ai0", toString p.ai0.toBits), ("ai1", toString p.ai1.toBits), ("ai2", toString p.ai2.toBits), ("ai3", toString p.ai3.toBits),
    ("direction", toString p.direction), ("directionY", toString p.directionY), ("spriteDirection", toString p.spriteDirection),
    ("damage", toString p.damage), ("defense", toString p.defense), ("target", toString p.target) ]

def production (doc : Json) : IO UInt32 := do
  let mut checks := 0
  let mut dustChecks := 0
  let mut rngChecks := 0
  for scene in arr (field doc "scenarios") do
    let label := (field scene "label").getStr?.toOption.getD "?"
    let oldSlot := getNat (field scene "oldSlot")
    let original := part (field scene "oldBefore")
    let resident : OriginalForestGuide.Resident := {
      kind := .oldMan, position := original.position, homeTile := (137, 150) }
    let mut state : OriginalCombat.State := {
      actors := (Array.replicate (oldSlot + 1) OriginalCombat.Actor.empty).set! oldSlot (.townResident resident)
      npcRandom := OriginalGreenSlime.Rng.seed (getInt (field scene "npcSeed")) }
    let (spawned, dialogue, announced) := state.curse { dayTime := false }
      { talkNPC := oldSlot, text := .legacy 85 } (OriginalGreenSlime.Rng.seed (getInt (field scene "seed")))
    unless announced && dialogue.text == .none && dialogue.talkNPC == (oldSlot : Int) do
      throw (IO.userError s!"{label}: click did not schedule the encounter")
    let first := (arr (field scene "afterClick")).filter (fun j => getNat (field j "type") == 35)
    let birth := part first[0]!
    unless ((spawned.actors[birth.slot]?.bind OriginalCombat.Actor.skeletron?).any
        (fun result => fields result == fields birth)) do
      throw (IO.userError s!"{label}: draw-path new NPC differed")
    let grid : OriginalCollision.Grid := { width := 360, height := 290, tileAt := fun _ _ => {}, rules := fun _ => {} }
    let world : OriginalGreenSlime.World := { grid, worldSurface := 151, rockLayer := 230, dayTime := false }
    let view : OriginalForestGuideArrow.Viewport := ⟨⟨1750, 1820⟩, 1120, 704⟩
    let loot : OriginalCombat.Loot.Context := { grid := some grid }
    let body : OriginalPlayerCollision.Body := { position := ⟨getF (field scene "px"), getF (field scene "py")⟩, velocity := ⟨0, 0⟩ }
    state := spawned.advanceNpcs world body false 0 loot (view := some view)
    let firstStages := arr (field scene "stage")
    let verifyRng := fun (state : OriginalCombat.State) (native : Json) (frame : Nat) => do
      let r := field (field native "movement") "after"
      let wantTable := (arr (field r "table")).map (fun j => Int32.ofInt (getInt j))
      unless state.npcRandom.inext == getNat (field r "index") && state.npcRandom.table == wantTable do
        throw (IO.userError s!"{label} {frame}: NPC random stream cursor {state.npcRandom.inext} expected {getNat (field r "index")}")
    let verifyPart := fun (s : OriginalCombat.State) (want : Part) (frame : Nat) => do
      let some got := s.actors[want.slot]?.bind OriginalCombat.Actor.skeletron? |
        throw (IO.userError s!"{label} {frame}: slot {want.slot} empty")
      let diffs := ((fields got).zip (fields want)).filter (fun (a,b) => a != b)
      unless diffs.isEmpty do throw (IO.userError s!"{label} {frame} slot {want.slot}: {reprStr diffs}")
    for step in firstStages do
      let p := part (field step "after")
      if p.typeId != 37 then
        verifyPart state p 1
        checks := checks + 1
    unless state.oldManRetired && state.actors[oldSlot]?.any (!·.active) do
      throw (IO.userError s!"{label}: Old Man stayed active")
    verifyRng state (firstStages.back?.getD .null) 1
    rngChecks := rngChecks + 1
    for frame in arr (field scene "fight") do
      let tick := getNat (field frame "frame")
      let body := { body with position := vec (field frame "position") }
      let world := { world with dayTime := getBool (field frame "daytime") }
      let dead := getBool (field frame "dead")
      state := ({state with guideDust := #[] } : OriginalCombat.State).updateProtectedSpawnSlots
      state := state.advanceNpcs world body dead 0 loot (view := some view)
      for j in arr (field frame "parts") do
        verifyPart state (part j) tick
        checks := checks + 1
      verifyRng state frame tick
      rngChecks := rngChecks + 1
      let effect := field frame "effects"
      if effect != .null then
        let expected := arr (field effect "dust")
        unless state.guideDust.size == expected.size do
          throw (IO.userError s!"{label} {tick}: dust count {state.guideDust.size} expected {expected.size}")
        for i in [:expected.size] do
          let n := expected[i]!
          let some d := state.guideDust[i]? | throw (IO.userError "missing dust slot")
          let p := vec (field n "position")
          let v := vec (field n "velocity")
          unless d.request.typeId == getNat (field n "type") && d.noGravity == getBool (field n "noGravity") &&
              d.position.x.toBits == p.x.toBits && d.position.y.toBits == p.y.toBits &&
              d.velocity.x.toBits == v.x.toBits && d.velocity.y.toBits == v.y.toBits &&
              d.scale.toBits == (getF (field n "scale")).toBits do
            throw (IO.userError s!"{label} {tick}: dust {i} diverged. {reprStr d}; {n.compress}")
          dustChecks := dustChecks + 1
    IO.println s!"{label}: full production NPC loop and random tables agreed"
  IO.println s!"PASS {checks} boss part updates, {rngChecks} complete named RNG tables, {dustChecks} dust births."
  return 0

def main (args : List String) : IO UInt32 := do
  let src :: flags := args | throw (IO.userError "pass native fight JSON")
  let doc ← IO.ofExcept ((Json.parse (← IO.FS.readFile ⟨src⟩)).mapError IO.userError)
  if flags == ["--production"] then return ← production doc
  let mut all := 0
  let mut failures := 0
  for scene in arr (field doc "scenarios") do
    let label := (field scene "label").getStr?.toOption.getD "?"
    let mut prev := (arr (field scene "stage")).filterMap fun step =>
      let p := part (field step "after")
      if p.typeId == 35 || p.typeId == 36 then some (p.slot, p) else none
    let mut firsts := #[]
    let mut diffs : Std.HashMap String Nat := {}
    for frame in arr (field scene "fight") do
      let target : LocalTarget := { position := vec (field frame "position") }
      let world : OriginalGreenSlime.World := {
        grid := { width := 360, height := 290, tileAt := fun _ _ => {}, rules := fun _ => {} }, worldSurface := 151, rockLayer := 230,
        dayTime := getBool (field frame "daytime") }
      let frameIdx := getNat (field frame "frame")
      let dead := getBool (field frame "dead")
      let want := (arr (field frame "parts")).map part
      let mut frameParts := prev
      for p in want do
        all := all + 1
        let some old := (prev.find? (·.1 == p.slot)).map (·.2) | throw (IO.userError "empty fixture actor")
        let next := if !old.active then old
          else if old.typeId == 35 then (OriginalSkeletron.advanceHead old world target dead).part
          else
            let head := (frameParts.find? (·.1 == old.ai1.toUInt32.toNat)).map (·.2) |>.filter (·.active)
            OriginalSkeletron.advanceHand old head target
        frameParts := frameParts.map (fun item => if item.1 == p.slot then (p.slot, next) else item)
        let checks := (fields next).zip (fields p)
        let wrong := checks.filter fun (a, b) => a != b
        if !wrong.isEmpty then
          failures := failures + 1
          for ((key, actual), (_, expected)) in wrong do
            let kind := s!"{p.typeId}.{key}"
            if !(diffs.contains kind) then
              firsts := firsts.push s!"{frameIdx}: {kind} got {actual}, native {expected}"
            diffs := diffs.insert kind ((diffs[kind]?.getD 0) + 1)
      prev := want.map fun p => (p.slot, p)
    IO.println s!"{label}: {reprStr diffs.toList}"
    for line in firsts do IO.println s!"  {line}"
  IO.println s!"{all - failures}/{all} NPC updates agreed"
  return if failures == 0 then 0 else 1
