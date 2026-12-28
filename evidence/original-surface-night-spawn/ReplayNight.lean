import Lean.Data.Json
import Std.Data.HashMap
import Lean4Terria.OriginalSurfaceNightSpawn
import Lean4Terria.OriginalForestSpawn

/-! Independent replay of `NightProbe` captures (real, unmodified `Spawner.SpawnAnNPC` at night).

Per case the model starts from the DECLARED entry state of `SpawnAnNPC` (the 56-entry table and
cursor the probe recorded after `SetSpawnFlags` / `SetSpawnFlagsForChosenTile`, i.e. an input), makes
the one `GetZombieSettings` draw `Next(7)` itself, then runs `OriginalSurfaceNightSpawn.surfaceNight`
with `Ops` implemented by the released `OriginalForestSpawn` stream and luck wrappers (the shape the
real caller will use). `NPC.NewNPC` is modelled as drawing nothing: the comparison of every birth and
of the final stream state tests that. Compared with zero tolerance: the births (netID, Bottom bits,
ai[2], in slot order), no `Stop`, and the final table and cursor. The probe's `GetZombieSettings`
rows are compared too. Nothing native is assigned to the model. -/

open Lean Lean4Terria
open OriginalSurfaceNightSpawn
open OriginalForestSpawn (Rng)

private def field (j : Json) (k : String) := j.getObjValD k
private def jint (j : Json) : Int := j.getInt?.toOption.getD 0
private def jnat (j : Json) : Nat := (jint j).toNat
private def flag (j : Json) : Bool := j.getBool?.toOption.getD false
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def num (j : Json) : Float := (j.getNum?.toOption.map (·.toFloat)).getD 0
private def f32 (j : Json) : Float32 := Float32.ofBits (jnat j).toUInt32

initialize failures : IO.Ref Nat ← IO.mkRef 0
initialize checks : IO.Ref Nat ← IO.mkRef 0
initialize firstFailures : IO.Ref (Array String) ← IO.mkRef #[]
initialize coverage : IO.Ref (Std.HashMap String Nat) ← IO.mkRef {}

private def hit (k : String) : IO Unit := coverage.modify fun m => m.insert k (m.getD k 0 + 1)

private def check [BEq α] [Repr α] (tag : String) (model native : α) : IO Unit := do
  checks.modify (· + 1)
  unless model == native do
    failures.modify (· + 1)
    firstFailures.modify fun a => if a.size < 40 then a.push s!"{tag}: model {reprStr model} native {reprStr native}" else a

private def rngOf (j : Json) : Rng := ⟨(arr (field j "table")).map (fun v => Int32.ofInt (jint v)), jnat (field j "index")⟩
private def stateOf (r : Rng) : Array Int × Nat := (r.table.map (·.toInt), r.inext)

structure Births where
  births : Array Birth := #[]

abbrev N := StateT Births OriginalForestSpawn.M

private def ops (luck : Float32) : Ops N := {
  next := fun s n => OriginalForestSpawn.nextN s n
  nextRange := fun s a b => OriginalForestSpawn.nextR s a b
  rollLuck := fun s r => OriginalForestSpawn.rollLuck s luck r
  rollOnlyBadLuck := fun s r => OriginalForestSpawn.rollOnlyBadLuck s luck r
  countNPCs := fun t => do return Int.ofNat ((← get).births.filter (·.typeId == t)).size
  anyHelpfulFairies := pure false
  spawn := fun _ b => modify fun st => { st with births := st.births.push b } }

private def runCase (c : Json) : IO Unit := do
  let fl := field c "fields"
  let tag := s!"case {jint (field c "id")}"
  if !(field c "failure").isNull then
    check (tag ++ " native failure") "none" (field c "failure").compress
    return
  let luck := f32 (field fl "luck")
  let act : N (Except Stop Outcome) := do
    let family ← OriginalForestSpawn.nextN "Spawner::GetZombieSettings IL_0016" 7
    let settings := zombieSettings family (flag (field fl "playerHasStartingHealth")) (jint (field fl "numberOfActivePlayers"))
    let ctx : Context := {
      x := jint (field c "x"), y := jint (field c "y"), tileType := jnat (field c "tileType"),
      wallType := jnat (field c "wallAtTile"), wallAtTile := jnat (field fl "wallAtTile"),
      worldSurface := num (field fl "worldSurface"), rockLayer := num (field fl "rockLayer"),
      maxTilesY := jint (field fl "maxTilesY"), dayTime := false,
      waterTile := flag (field fl "waterTile"), livingTree := flag (field fl "livingTree"),
      raining := flag (field fl "raining"), fairyLog := flag (field fl "fairyLog"),
      moonPhase := jint (field fl "moonPhase"), halloween := flag (field fl "halloween"), xMas := flag (field fl "xMas"),
      expertMode := flag (field fl "expert"), tooWindyForButterflies := flag (field fl "tooWindy"),
      fireFlyChance := jint (field fl "fireFlyChance"), fireFlyMultiple := jint (field fl "fireFlyMultiple"),
      icesSnow := flag (field fl "icesSnow"), zoneCorrupt := flag (field fl "zoneCorrupt"),
      zoneCrimson := flag (field fl "zoneCrimson"), settings,
      offFlags := [("ZoneSnow", flag (field fl "zoneSnow")), ("ZoneJungle", flag (field fl "zoneJungle")),
        ("ZoneGraveyard", flag (field fl "zoneGraveyard")), ("ZoneDungeon", flag (field fl "zoneDungeon")),
        ("ZoneMeteor", flag (field fl "zoneMeteor"))] }
    surfaceNight (ops luck) ctx
  let (res, trace) := (act.run {}).run.run { rng := rngOf (field c "entry") }
  match res with
  | .error e => check (tag ++ " stopped") (reprStr e) "no stop"
  | .ok (.error stop, _) => check (tag ++ " boundary") (reprStr stop) "ordinary selection"
  | .ok (.ok out, st) =>
    let before := (arr (field c "before")).map (fun b => jnat (field b "slot"))
    let born := (arr (field c "births")).filter (fun b => !before.contains (jnat (field b "slot")))
    let model := st.births.map fun b => (b.typeId, (Float32.ofInt b.x).toBits, (Float32.ofInt b.y).toBits, b.ai2.toBits)
    -- NewNPC's set_Bottom(X, Y) leaves position = (X - width/2f, Y - height); the call argument is
    -- recovered as position + (width/2f, height) (the probe's own `bottom` used integer width/2)
    let native := born.map fun b =>
      let px := f32 ((arr (field b "position"))[0]!)
      let py := f32 ((arr (field b "position"))[1]!)
      (jint (field b "netID"), (px + Float32.ofInt (jint (field b "width")) / 2).toBits,
        (py + Float32.ofInt (jint (field b "height"))).toBits, (jnat (field b "ai2")).toUInt32)
    check (tag ++ " births (netID, Bottom, ai2) in slot order") model native
    match out with
    | .spawned bs => check (tag ++ " outcome lists the performed births") (bs.toArray.map (·.typeId)) (st.births.map (·.typeId))
    | .nothing s => check (tag ++ " nothing") s "spawned"
    for b in st.births do hit s!"birth {b.typeId}"
    hit s!"births per call {st.births.size}"
    if luck != 0 then hit "luck != 0"
  check (tag ++ " random after SpawnAnNPC") (stateOf trace.rng) ((arr (field (field c "after") "table")).map jint, jnat (field (field c "after") "index"))
  for d in trace.draws do
    if d.site.endsWith "NextFloat" then hit "luck NextFloat draws"
    if d.site.endsWith "IL_acf2" then hit "new-moon second eye roll"
    if d.site.endsWith "IL_b0a2" && d.call == "NextFloat()" then hit "RollOnlyBadLuck float drawn"

private def settingsRow (r : Json) : IO Unit := do
  let (family, rng) := (Rng.seed (jnat (field r "seed"))).next 7
  let s := zombieSettings family (flag (field r "playerHasStartingHealth")) (jint (field r "numberOfActivePlayers"))
  let tag := s!"GetZombieSettings life {jint (field r "life")} players {jint (field r "activePlayers")} seed {jint (field r "seed")}"
  check (tag ++ " playerHasStartingHealth = !(statLifeMax > 100)") (!(jint (field r "life") > 100)) (flag (field r "playerHasStartingHealth"))
  check (tag ++ " outputs") (s.family, s.canSpawnArmed, s.torchZombieChance, s.maggotZombieChance)
    (jint (field r "family"), flag (field r "canSpawnArmed"), jint (field r "torch"), jint (field r "maggot"))
  check (tag ++ " random") (stateOf rng) ((arr (field (field r "after") "table")).map jint, jnat (field (field r "after") "index"))

def main (args : List String) : IO UInt32 := do
  let some path := args.head? | throw (IO.userError "usage: ReplayNight native.json")
  let d ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let cases := arr (field d "cases")
  for c in cases do runCase c
  let rows := arr (field d "settings")
  for r in rows do settingsRow r
  for (k, v) in (← coverage.get).toArray.qsort (fun a b => a.1 < b.1) do IO.println s!"coverage {k} {v}"
  for msg in (← firstFailures.get) do IO.eprintln s!"MISMATCH {msg}"
  IO.println s!"TOTAL: {cases.size} SpawnAnNPC calls, {rows.size} GetZombieSettings rows, {← checks.get} checks, {← failures.get} mismatches"
  return if (← failures.get) == 0 then 0 else 1
