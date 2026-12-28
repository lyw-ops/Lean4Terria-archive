import Lean4Terria.OriginalForest
import Lean

open Lean Lean4Terria OriginalForestSpawn

def need (check : Bool) (message : String) : Except String Unit :=
  if check then pure () else throw message

def get [FromJson α] (record : Json) (key : String) : Except String α := record.getObjValAs? α key

def field (record : Json) (key : String) : Except String Json := record.getObjVal? key

def bits (n : Nat) : Float32 := Float32.ofBits n.toUInt32

def vector (j : Json) (key : String) : Except String OriginalCollision.Vector := do
  let a : Array Nat ← get j key
  return ⟨bits a[0]!, bits a[1]!⟩

def expectedRng (j : Json) : Except String Rng := do
  let after ← field j "after"
  let table : Array Nat ← get after "table"
  let cursor : Nat ← get after "index"
  return ⟨table.map Nat.toInt32, cursor⟩

def dryTiles (x y : Int) : Option OriginalForestSpawn.Tile :=
  if x < 0 || x ≥ 880 || y < 0 || y ≥ 720 then none else
  some { type := if y ≥ 383 then 41 else 0, active := y ≥ 383, wall := 7 }

def spawnWorld (day downed : Bool) : OriginalForestSpawn.World :=
  { tile := dryTiles, maxTilesX := 880, maxTilesY := 720, worldSurface := 230, rockLayer := 410,
    underworldLayer := 520, spawnTileX := 0, sWidth := 1920, sHeight := 1200,
    dayTime := day, time := 1000, windSpeedTarget := 0,
    oceanDistance := 250, beachDistance := 380, stinkBugChance := 0, butterflyChance := 0,
    goldCritterChance := OriginalForestClock.goldCritterChance, fairyLog := false,
    savedAngler := false, readyToFindBartender := false, isThereAWorldSurface := true, expertMode := false,
    downedSkeletron := downed, tileSolid := (Array.replicate 754 false).set! 41 true,
    tileSolidTop := #[], wallHouse := #[], inheritTypeOfTileBelow := #[], desertWalls := #[] }

def spawnCases (cases : Array Json) : Except String (Nat × Nat) := do
  let mut phases := 0
  let mut births := 0
  let p : OriginalForestSpawn.Player := {
    whoAmI := 0, active := true, dead := false, position := (7030.25, 5935.5)
    offFlags := [("ZoneDungeon", true)] }
  for c in cases do
    let label : String ← get c "label"
    let stage : Array Json ← get c "phases"
    let seed : Int ← get c "seed"
    let w := spawnWorld (← get c "day") (← get c "downed")
    let mut rng := Rng.seed seed
    for i in [:stage.size] do
      let native := stage[i]!
      let (outcome, trace) := attempt w p rng
      let label := s!"{label} spawn phase {i+1}"
      let expected ← expectedRng native
      let draws : Array Nat ← get native "samples"
      need (trace.rng.table == expected.table && trace.rng.inext == expected.inext)
        s!"{label}, RNG expected {draws.size} draws, got {trace.draws.size}. {repr outcome}. {repr (trace.draws.map (·.site))}"
      let born : Array Json ← get native "births"
      if born.isEmpty then
        need ((match outcome with | .ok (.spawned _) => false | _ => true)) s!"{label}, unexpected spawn"
      else
        let dates ← born.toList.mapM fun b => do
          return (← get b "type", ← get b "x", ← get b "y")
        let actual ← outcome.mapError reprStr
        need (actual == .spawned dates) s!"{label}, {repr actual} vs {repr dates}"
        for (b, (kind, x, y)) in born.toList.zip dates do
          if kind == 68 then
            let slot ← get b "slot"
            let got := OriginalSkeletron.spawnGuardian slot x y 750
            let state ← field b "state"
            need (got.position == (← vector state "position") &&
                  got.target == (← get state "target") && got.timeLeft == (← get state "timeLeft"))
              s!"{label}, actual natural allocation differs"
        births := births + born.size
      phases := phases + 1
      rng := trace.rng
  return (phases, births)

def combatWorld (day : Bool) : OriginalGreenSlime.World :=
  { grid := ⟨880, 720, fun _ _ => {}, fun _ => {}⟩,
    dayTime := day, worldSurface := 230, rockLayer := 410 }

def combatCases (cases : Array Json) : Except String Nat := do
  let mut frames := 0
  for c in cases do
    let label : String ← get c "label"
    let day : Bool ← get c "day"
    let source ← field c "defaults"
    let part : OriginalForestOldManCurse.Part := {
      slot := 10, typeId := 68, width := 80, height := 102, position := ← vector source "position",
      life := 9999, lifeMax := 9999, damage := 9999, defense := 9999, aiStyle := 11, timeLeft := 750 }
    let mut combat := ({ npcRandom := OriginalGreenSlime.Rng.seed 70 } : OriginalCombat.State).setActor 10 (.skeletronPart part)
    let steps : Array Json ← get c "steps"
    for i in [:steps.size] do
      let row := steps[i]!
      let label := s!"{label} phase {i + 1}"
      let body : OriginalPlayerCollision.Body := { position := ← vector row "position", velocity := ⟨0, 0⟩ }
      combat := combat.advanceNpcs (combatWorld day) body (← get row "dead") 0 {}
      let some part := combat.actors[10]?.bind OriginalCombat.Actor.skeletron? | throw s!"{label}, no actor"
      let expected ← field row "state"
      let pos ← vector expected "position"
      let vel ← vector expected "velocity"
      need (part.position.x.toBits == pos.x.toBits && part.position.y.toBits == pos.y.toBits)
        s!"{label}, position {repr part.position} vs {repr pos}"
      need (part.velocity.x.toBits == vel.x.toBits && part.velocity.y.toBits == vel.y.toBits)
        s!"{label}, velocity {repr part.velocity} vs {repr vel}"
      let ai : Array Nat ← get expected "ai"
      let rotation : Nat ← get expected "rotation"
      let nearby : Nat ← get row "nearby"
      need (#[part.ai0, part.ai1, part.ai2, part.ai3].map (·.toBits.toNat) == ai &&
          part.rotation.toBits.toNat == rotation && combat.nearbyActiveNPCs.toBits.toNat == nearby)
        s!"{label}, AI/rotation/slot count {repr part}, nearby {combat.nearbyActiveNPCs}, expected {nearby}"
      let timeLeft : Nat ← get expected "timeLeft"
      need (part.active == (← get expected "active") && part.timeLeft == timeLeft &&
          part.direction == (← get expected "direction") && part.directionY == (← get expected "directionY") &&
          part.target == (← get expected "target") && part.life == (← get expected "life"))
        s!"{label}, target, active or timeLeft differs: {repr part}, native timeLeft {timeLeft}"
      let rng ← expectedRng (← field row "update")
      need (combat.npcRandom.table == rng.table && combat.npcRandom.inext == rng.inext)
        s!"{label}, NPC RNG differs"
      frames := frames + 1
  return frames

def lootCases (cases : Array Json) : Except String Nat := do
  let mut count := 0
  for row in cases do
    let seed : Int ← get row "seed"
    let label := s!"guardian loot seed {seed}"
    let result := OriginalCombat.Loot.dungeonGuardian
      { needsLife := ← get row "needsLife", needsMana := ← get row "needsMana" }
      (OriginalCombat.Loot.dropPosition ⟨6320.5, 6142.25⟩ 80 102) (UnifiedRandom.seed seed)
    let expected : Array Json ← get row "drops"
    need (result.drops.size == expected.size) s!"{label}, actual drops {repr (result.drops.map (·.stack))}, expected {toString (Json.arr expected)}"
    for i in [:expected.size] do
      let some d := result.drops[i]? | throw "missing drop"
      let e := expected[i]!
      let pos ← vector e "position"
      let vel ← vector e "velocity"
      need (d.stack.item.toNat == (← get e "type") && d.stack.count == (← get e "count") &&
          d.stack.prefixId.toNat == (← get e "prefix") && d.position == pos && d.velocity == vel)
        s!"{label}, item {i}: {repr d}, native {toString e}"
      count := count + 1
    let rng ← expectedRng (← field row "trace")
    need (result.random.state == (rng.table, rng.inext)) s!"{label}, RNG differs"
  return count

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected guardian native JSON")
  let j ← IO.ofExcept ((Json.parse (← IO.FS.readFile path)).mapError IO.userError)
  let result : Except String String := do
    let (spawns, count) ← spawnCases (← get j "cases")
    let frames ← combatCases (← get j "updateCases")
    let items ← lootCases (← get j "loot")
    return s!"PASS {spawns} spawn phases ({count} births), {frames} production NPC frames, and {items} dropped item records."
  IO.println (← IO.ofExcept (result.mapError IO.userError))
