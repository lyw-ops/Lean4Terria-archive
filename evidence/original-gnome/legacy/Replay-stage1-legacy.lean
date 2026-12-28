import Lean.Data.Json
import Std.Data.HashMap
import Lean4Terria.OriginalGnome
import Lean4Terria.OriginalForestSpawn

/-! Replay of `GnomeProbe` captures: the real, patched-for-recording `Spawner.SpawnAnNPC` in day and night. The patch only records
`Main.rand` at IL_74f1 (entry of the gnome decisions, the declared entry state) and at IL_75e4 (no gnome born; it then returns). -/

open Lean Lean4Terria
open OriginalSurfaceNightSpawn (Ops Birth)
open OriginalGnome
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

private def ops (luck : Float32) (existing : Int) : Ops N := {
  next := fun s n => OriginalForestSpawn.nextN s n
  nextRange := fun s a b => OriginalForestSpawn.nextR s a b
  rollLuck := fun s r => OriginalForestSpawn.rollLuck s luck r
  rollOnlyBadLuck := fun s r => OriginalForestSpawn.rollOnlyBadLuck s luck r
  countNPCs := fun t => do return Int.ofNat ((← get).births.filter (·.typeId == t)).size + (if t == 624 then existing else 0)
  anyHelpfulFairies := pure false
  spawn := fun _ b => modify fun st => { st with births := st.births.push b } }

private def runCase (c : Json) : IO Unit := do
  let fl := field c "fields"
  let tag := s!"case {jint (field c "id")}"
  if !(field c "failure").isNull then
    check (tag ++ " native failure") "none" (field c "failure").compress
    return
  let points := arr (field c "points")
  let p1 := points.find? (fun p => jint (field p "tag") == 1)
  let p2 := points.find? (fun p => jint (field p "tag") == 2)
  let some p1 := p1 | hit "entry IL_74f1 not reached (earlier branch)"; return
  let luck := f32 (field fl "luck")
  let ctx : Context := {
    x := jint (field c "x"), y := jint (field c "y"), wallAtTile := jnat (field fl "wallAtTile"),
    worldSurface := num (field fl "worldSurface"), dayTime := flag (field c "day"),
    waterTile := flag (field fl "waterTile"), livingTree := flag (field fl "livingTree"),
    zoneCorrupt := flag (field fl "zoneCorrupt"), zoneCrimson := flag (field fl "zoneCrimson"), bloodMoon := flag (field fl "bloodMoon") }
  let act : N (Option Birth) := gnomeSelection (ops luck (jint (field c "gnomes"))) ctx
  let (res, trace) := (act.run {}).run.run { rng := rngOf (field p1 "random") }
  match res with
  | .error e => check (tag ++ " stopped") (reprStr e) "no stop"
  | .ok (out, st) =>
    let before := (arr (field c "before")).map (fun b => jnat (field b "slot"))
    let born := (arr (field c "births")).filter (fun b => !before.contains (jnat (field b "slot")))
    let model := st.births.map fun b => (b.typeId, (Float32.ofInt b.x).toBits, (Float32.ofInt b.y).toBits, b.ai2.toBits)
    let native := born.map fun b =>
      let px := f32 ((arr (field b "position"))[0]!)
      let py := f32 ((arr (field b "position"))[1]!)
      (jint (field b "netID"), (px + Float32.ofInt (jint (field b "width")) / 2).toBits,
        (py + Float32.ofInt (jint (field b "height"))).toBits, (jnat (field b "ai2")).toUInt32)
    check (tag ++ " births (netID, Bottom, ai2)") model native
    for b in born do
      let d := defaults (flag (field (field c "statics") "expert"))
      check (tag ++ " defaults") (jint (field b "type"), jint (field b "width"), jint (field b "height"), jint (field b "life"), jint (field b "lifeMax"), jint (field b "damage"), jint (field b "defense"), jint (field b "aiStyle"), jnat (field b "knockBackResist"), jint (field b "rarity"), jnat (field b "scale"), jint (field b "alpha"), jnat (field b "value"), jnat (field b "npcSlots"), jint (field b "direction"), jint (field b "spriteDirection"), jint (field b "target"), jint (field b "timeLeft"))
        (624, d.width, d.height, d.life, d.lifeMax, d.damage, d.defense, d.aiStyle, d.knockBackResist.toBits.toNat, d.rarity, d.scale.toBits.toNat, d.alpha, d.value.toBits.toNat, d.npcSlots.toBits.toNat, d.direction, d.spriteDirection, d.target, d.timeLeft)
      hit "birth defaults compared"
    check (tag ++ " outcome") (out.map (·.typeId)) (if native.isEmpty then none else some 624)
    check (tag ++ " reached IL_75e4 iff no gnome") p2.isSome native.isEmpty
    let target := match p2 with | some p => field p "random" | none => field c "after"
    check (tag ++ " random") (stateOf trace.rng) ((arr (field target "table")).map jint, jnat (field target "index"))
    hit (if native.isEmpty then "no gnome" else "gnome born")
    hit (if ctx.dayTime then "day" else "night")
    if ctx.livingTree then hit "living tree"
    if luck != 0 then hit "luck != 0"
    for d in trace.draws do
      if d.site.endsWith "IL_7553" then hit "living-tree Next(3) drawn"
      if d.site.endsWith "IL_008b" then hit "underground Next(3) drawn"

def main (args : List String) : IO UInt32 := do
  let some path := args.head? | throw (IO.userError "usage: Replay native.json")
  let d ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let cases := arr (field d "cases")
  for c in cases do runCase c
  for (k, v) in (← coverage.get).toArray.qsort (fun a b => a.1 < b.1) do IO.println s!"coverage {k} {v}"
  for msg in (← firstFailures.get) do IO.eprintln s!"MISMATCH {msg}"
  IO.println s!"TOTAL: {cases.size} SpawnAnNPC calls, {← checks.get} checks, {← failures.get} mismatches"
  return if (← failures.get) == 0 then 0 else 1
