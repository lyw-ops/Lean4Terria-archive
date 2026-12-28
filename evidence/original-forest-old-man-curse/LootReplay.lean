import Lean4Terria.OriginalCombat
import Lean

open Lean Lean4Terria OriginalCombat

def require (test : Bool) (message : String) : Except String Unit :=
  if test then pure () else throw message

def field (record : Json) (name : String) : Except String Json := record.getObjVal? name
def readField [FromJson α] (record : Json) (name : String) : Except String α :=
  record.getObjValAs? α name

def vectorBits (v : OriginalCollision.Vector) : Array UInt32 := #[v.x.toBits, v.y.toBits]

def compareDrops (label : String) (actual : Array OriginalItems.Drop) (scenario : Json) : Except String Nat := do
  let expected ← (← field scenario "drops").getArr?
  require (actual.size == expected.size)
    s!"{label}, drop count. Expected {expected.size}, produced {repr (actual.map (·.stack))}"
  for i in [:expected.size] do
    let some got := actual[i]? | throw "Missing drop"
    let want := expected[i]!
    let kind : Nat ← readField want "type"
    let count : Nat ← readField want "count"
    let prefixId : Nat ← readField want "prefix"
    let position : Array Nat ← readField want "position"
    let velocity : Array Nat ← readField want "velocity"
    require ((got.stack.item.toNat, got.stack.count, got.stack.prefixId.toNat) == (kind, count, prefixId))
      s!"{label}, item {i}. Expected {(kind, count, prefixId)}, produced {repr got.stack}"
    require (vectorBits got.position == position.map Nat.toUInt32 && vectorBits got.velocity == velocity.map Nat.toUInt32)
      s!"{label}, item {i} differs in position or velocity. {repr got.position}, {repr got.velocity}, {want}"
  return expected.size

def compareRandom (label : String) (random : UnifiedRandom) (scenario : Json) : Except String Unit := do
  let after ← field (← field scenario "rngTrace") "after"
  let cursor : Nat ← readField after "index"
  let table : Array Nat ← readField after "table"
  require (random.state == (table.map Nat.toInt32, cursor))
    s!"{label}, random state differs. Index {random.state.2}, expected {cursor}"

def replay (input : Json) : Except String (Nat × Nat) := do
  let cases : Array Json ← (← field input "loot").getArr?
  let mut items := 0
  for scenario in cases do
    let seed : Int ← readField scenario "seed"
    let hand : Bool ← readField scenario "hand"
    let context : Loot.Context := {
      needsLife := ← readField scenario "lowLife"
      needsMana := ← readField scenario "lowMana"
      bloodMoon := ← readField scenario "bloodMoon" }
    let width := if hand then 52 else 80
    let height := if hand then 52 else 102
    let position := Loot.dropPosition ⟨2254.75, 2257.25⟩ width height
    let result := Loot.skeletron context position (!hand) true (UnifiedRandom.seed seed)
    let label := s!"loot seed {seed}"
    items := items + (← compareDrops label result.drops scenario)
    compareRandom label result.random scenario
  return (cases.size, items)

def replayStrikes (input : Json) : Except String (Nat × Nat) := do
  let cases : Array Json ← (← field input "strikes").getArr?
  let mut particles := 0
  for scenario in cases do
    let seed : Int ← readField scenario "seed"
    let label := s!"strike seed {seed}"
    let hand : Bool ← readField scenario "hand"
    let lethal : Bool ← readField scenario "lethal"
    let visible : Bool ← readField scenario "visible"
    let direction : Int ← readField scenario "direction"
    let position : OriginalCollision.Vector := ⟨2254.75, 2257.25⟩
    let lifeMax : Nat := if hand then 600 else 4400
    let part : OriginalForestOldManCurse.Part := {
      slot := 5, typeId := if hand then 36 else 35,
      width := if hand then 52 else 80, height := if hand then 52 else 102,
      life := if lethal then 1 else lifeMax, lifeMax,
      position, velocity := ⟨1.5, -3.25⟩, damage := if hand then 20 else 32,
      defense := if hand then 14 else 10, aiStyle := if hand then 12 else 11, timeLeft := 749 }
    let body : OriginalPlayerCollision.Body := { position := position + ⟨12, 0⟩, velocity := ⟨0, 0⟩ }
    let grid : OriginalCollision.Grid := ⟨360, 290, fun _ _ => {}, fun _ => {}⟩
    let stab : OriginalStarterMelee.Stab := {
      position, velocity := ⟨OriginalCollision.single direction * 2.1, 0⟩, damage := 31, knockBack := 4 }
    let state : OriginalCombat.State := { projectileRandom := UnifiedRandom.seed seed }
    let state := (state.setActor 5 (.skeletronPart part)).insertProjectile (.stab stab)
    let viewport : OriginalForestGuideArrow.Viewport :=
      ⟨if visible then ⟨1750, 1820⟩ else ⟨20, 100⟩, 1120, 704⟩
    let (state, drops) := state.advanceProjectile 0 grid body false { needsLife := true } (some viewport)
    let .skeletronPart actual := state.actors[5]! | throw s!"{label}, missing actor slot"
    let life : Int ← readField scenario "life"
    let defeated : Bool ← readField scenario "defeated"
    require (actual.life == life && state.skeletronDefeated == defeated)
      s!"{label}, life/defeat differs, got {(actual.life, state.skeletronDefeated)}, expected {(life, defeated)}"
    let _ ← compareDrops label drops scenario
    compareRandom label state.projectileRandom scenario
    let expected ← (← field scenario "particles").getArr?
    require (state.guideDust.size == expected.size) s!"{label}, particle count"
    for i in [:expected.size] do
      let some dust := state.guideDust[i]? | throw s!"{label}, missing dust {i}"
      let want := expected[i]!
      let kind : Nat ← readField want "type"
      let position : Array Nat ← readField want "position"
      let velocity : Array Nat ← readField want "velocity"
      let scale : Nat ← readField want "scale"
      require (dust.request.typeId == kind && vectorBits dust.position == position.map Nat.toUInt32 &&
          vectorBits dust.velocity == velocity.map Nat.toUInt32 && dust.scale.toBits == scale.toUInt32)
        s!"{label}, dust {i} differs"
    particles := particles + expected.size
  return (cases.size, particles)

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "Expected native JSON path")
  let input ← IO.ofExcept ((Json.parse (← IO.FS.readFile path)).mapError IO.userError)
  let (cases, items) ← IO.ofExcept ((replay input).mapError IO.userError)
  let (strikes, particles) ← IO.ofExcept ((replayStrikes input).mapError IO.userError)
  IO.println s!"PASS {strikes} strikes through OriginalCombat.State.advanceProjectile and {particles} exact bone dust births."
  IO.println s!"PASS {cases} original head and hand loot phases, {items} complete item births and {cases} complete random tables."
