"""Join the new branch handlers to the existing common town tick for replay."""
from pathlib import Path

root = Path(__file__).parent
baseline = (root / "SharedBaseline.lean").read_text()
text = "import Lean4Terria.OriginalForestResidentNight\n" + baseline
text = text.replace("open OriginalPlayerCollision (Body)", """open OriginalPlayerCollision (Body)

abbrev Night := OriginalForestResidentNight.State
abbrev NightContext := OriginalForestResidentNight.Context""", 1)
text = text.replace("  shot : Option OriginalForestGuideBow.Shot\n", """  shot : Option OriginalForestGuideBow.Shot
  night : Night
  afterAI : Night
  location : OriginalForestResidentNight.Location
  teleport : Option OriginalForestResidentNight.Cell
  seatAttempts : Array OriginalForestResidentNight.Cell
""", 1)
text = text.replace("  shot : Option OriginalForestGuideBow.Shot := none\n", """  shot : Option OriginalForestGuideBow.Shot := none
  sitting : Bool := false
  afterAI : Option Night := none
  location : OriginalForestResidentNight.Location := ⟨(0, 0), (0, 0)⟩
  teleport : Option OriginalForestResidentNight.Cell := none
  seatAttempts : Array OriginalForestResidentNight.Cell := #[]
""", 1)
text = text.replace("private def update (world : World) (n : Resident)", "private def update (world : World) (nightContext : NightContext) (n : Resident)", 1)
text = text.replace("if !world.dayTime || world.eclipse", "if world.eclipse", 1)
text = text.replace(" || n.homelessDespawn ||\n      (n.kind == .guide && !n.homeless)", " || n.homelessDespawn", 1)
start = text.index("  if n.kind == .oldMan then n := { n with homeTile := world.dungeon", text.index("private def update ("))
end = text.index("  let danger := nearbyDanger", start)
text = text[:start] + """  let prepared := OriginalForestResidentNight.prepare nightContext ⟨n, (← get).sitting⟩ (← get).random
  if prepared.needsHousingSearch then throw .furniture
  let location := prepared.location
  let x := location.current.1
  let homeX := location.rest.1
  n := prepared.progress.state.resident
  modify fun s => { s with
    random := prepared.progress.random
    rolls := s.rolls ++ prepared.progress.rolls.map (fun roll => ⟨0, roll.upper, roll.value⟩)
    sitting := prepared.progress.state.sitting
    location, teleport := prepared.teleport, seatAttempts := prepared.progress.seatAttempts }
  let state ← get
""" + text[end:]
start = text.index("    n ← match n.activity with", text.index("private def update ("))
end = text.index("  let velocity := ⟨if n.velocity.x.abs.toFloat", start)
text = text[:start] + """    let s ← get
    let p : OriginalForestResidentNight.Progress := { state := ⟨n, s.sitting⟩, random := s.random }
    if let some night := OriginalForestResidentNight.activity nightContext location false p then
      n := night.state.resident
      modify fun s => { s with
        random := night.random, sitting := night.state.sitting
        rolls := s.rolls ++ night.rolls.map (fun roll => ⟨0, roll.upper, roll.value⟩)
        seatAttempts := s.seatAttempts ++ night.seatAttempts }
    else
      n ← match n.activity with
        | .idle => idle n x homeX
        | .walking => roam world n homeX danger.isSome
        | .pausing => pause n
        | .talking => talking world n
        | .cornered => cornered n danger.isSome
  if !(← get).sitting then n ← ambient world n danger
  else modify fun s => { s with bow := s.bow.afterTownCooldown }
  modify fun s => { s with afterAI := some ⟨n, s.sitting⟩ }
""" + text[end:]
text = text.replace("  else return findFrame n", """  else if let some seated := OriginalForestResidentNight.State.sittingFrame ⟨n, (← get).sitting⟩ then return seated
  else return findFrame n""", 1)
start = text.index("def step (world : World)")
text = text[:start] + """def step (world : World) (nightContext : NightContext) (random : UnifiedRandom) (resident : Night)
    (bow : OriginalForestGuideBow.State := {}) : Except Boundary Step := do
  let (resident', state) ← (update world nightContext resident.resident).run
    { random, bow, sitting := resident.sitting }
  let night : Night := ⟨resident', state.sitting⟩
  return {
    resident := resident', random := state.random, rolls := state.rolls, bow := state.bow, shot := state.shot
    night, afterAI := state.afterAI.getD night, location := state.location, teleport := state.teleport
    seatAttempts := state.seatAttempts
  }

end Lean4Terria.OriginalForestGuide
"""
(root / "NightHarness.lean").write_text(text)
