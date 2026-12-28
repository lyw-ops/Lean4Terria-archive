import Lean.Data.Json
import Std.Data.HashMap
import Lean4Terria.OriginalUndergroundSpawn
import Lean4Terria.OriginalForestSpawn

/-! Independent replay of `UndergroundProbe` captures (real, unmodified `Spawner.SpawnAnNPC` below the
surface, day and night).

Per case the model starts from the DECLARED entry state of `SpawnAnNPC` (the 56-entry table and cursor
the probe recorded after `SetSpawnFlags` / `SetSpawnFlagsForChosenTile`, an input), makes the one
`GetZombieSettings` draw `Next(7)` itself (nothing else before IL_45d5 draws for these fixtures:
no living-tree wall 244, dry, no desert walls, Skeletron alive, bartender saved), takes
`spiderBranch` when the tile has wall 62 or `Spawner.spawnSpider` is set, else `underground`.
`Ops` are the released `OriginalForestSpawn` stream and luck wrappers. `Spawner.SpawnNPC` is modelled
as its `RollLuck(180)` pinky roll for net IDs whose native `NPCID.FromNetId` is 1 (table read from the
running original, an input), with `NPC.NewNPC` drawing nothing: the comparison of every birth and of
the final stream state tests that. Compared with zero tolerance: births (netID, Bottom bits, ai[2],
target, in slot order) and the final table and cursor. Where the marble scan draws nothing (a marble /
granite tile at the spawn or player tile) and the tile is below the rock layer, `spiderScan` is run
from the recorded state BEFORE `SetSpawnFlagsForChosenTile` and compared with `spawnSpider` and the
entry state. Cases whose tile enters a declared boundary are counted, not compared. Nothing native
is assigned to the model. -/

open Lean Lean4Terria
open OriginalUndergroundSpawn
open OriginalSurfaceNightSpawn (Birth Stop Outcome)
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
    firstFailures.modify fun a => if a.size < 60 then a.push s!"{tag}: model {reprStr model} native {reprStr native}" else a

private def rngOf (j : Json) : Rng := ⟨(arr (field j "table")).map (fun v => Int32.ofInt (jint v)), jnat (field j "index")⟩
private def stateOf (r : Rng) : Array Int × Nat := (r.table.map (·.toInt), r.inext)

/-- A performed `Spawner.SpawnNPC`: the net ID after the pinky roll, the request. -/
structure Born where
  netID : Int
  birth : Birth

structure Births where
  births : Array Born := #[]

abbrev N := StateT Births OriginalForestSpawn.M

private def ops (luck : Float32) (isOne : Int → Bool) (preTypes : Array Int) : Ops N := {
  next := fun s n => OriginalForestSpawn.nextN s n
  nextRange := fun s a b => OriginalForestSpawn.nextR s a b
  rollLuck := fun s r => OriginalForestSpawn.rollLuck s luck r
  rollOnlyBadLuck := fun s r => OriginalForestSpawn.rollOnlyBadLuck s luck r
  countNPCs := fun t => do
    return Int.ofNat ((preTypes.filter (· == t)).size + ((← get).births.filter (·.netID == t)).size)
  anyHelpfulFairies := pure (preTypes.any fun t => 583 ≤ t && t ≤ 585)
  anyNPCs := fun t => do
    return preTypes.contains t || (← get).births.any (·.netID == t)
  spawn := fun _ b => do
    let mut t := b.typeId
    if isOne t then
      if (← OriginalForestSpawn.rollLuck "Spawner::SpawnNPC IL_000f" luck 180) == 0 then t := -4
    modify fun st => { st with births := st.births.push ⟨t, b⟩ } }

private def tableAt (tables : Array Json) (id : Int) : Int → Int → Int :=
  let rows := tables.filter (fun t => jint (field t "fromCase") ≤ id)
  let t := arr (field rows.back! "table")
  fun a b => jint ((arr t[a.toNat]!)[b.toNat]!)

private def runCase (tables : Array Json) (isOne : Int → Bool) (c : Json) : IO Unit := do
  let fl := field c "fields"
  let id := jint (field c "id")
  let tag := s!"case {id}"
  if !(field c "failure").isNull then
    check (tag ++ " native failure") "none" (field c "failure").compress
    return
  let luck := f32 (field fl "luck")
  let x := jint (field c "x")
  let y := jint (field c "y")
  let tileType := jnat (field c "tileType")
  -- the declared world: walls / tiles the probe placed (everything else is wall 0, inactive type 0)
  let walls62 := (arr (field c "walls62")).map fun w => (jint (arr w)[0]!, jint (arr w)[1]!)
  let px := jint (field c "px")
  let py := jint (field c "py")
  -- probe order: spawn tile, wall-62 cells, extra marble / granite tiles (wall 0), the player's tile
  let extras := (arr (field c "extraTiles")).map fun e => (jint (arr e)[0]!, jint (arr e)[1]!, jint (arr e)[2]!)
  let extraAt := fun (i j : Int) => extras.findSome? fun (a, b, t) => if a == i && b == j then some t else none
  let wallAt : Int → Int → Nat := fun i j =>
    if i == px && j == py then jnat (field c "playerWall")
    else if (extraAt i j).isSome then 0
    else if walls62.contains (i, j) then 62
    else if i == x && j == y then jnat (field c "wallAtTile") else 0
  check (tag ++ " declared wall at the tile") (wallAt x y) (jnat (field fl "wallAtTile"))
  let before := (arr (field c "before")).map (fun b => jnat (field b "slot"))
  let preTypes := (arr (field c "before")).map (fun b => jint (field b "netID"))
  let o := ops luck isOne preTypes
  let spider : SpiderContext := {
    x, y, wallAt, pX := jint (field fl "pX"), pY := jint (field fl "pY"),
    rockLayer := num (field fl "rockLayer"), maxTilesX := jint (field fl "maxTilesX"),
    maxTilesY := jint (field fl "maxTilesY"), underworldLayer := jint (field fl "underworldLayer"),
    zoneDungeon := flag (field fl "zoneDungeon"), invaders := flag (field fl "invaders"),
    deeperThanRockLayer := flag (field fl "deeperThanRockLayer"), waterTile := flag (field fl "waterTile"),
    savedStylist := flag (field fl "savedStylist") }
  -- declared facts the replay relies on (fixture, not model)
  check (tag ++ " UnderworldLayer = maxTilesY - 200") (jint (field fl "underworldLayer")) (jint (field fl "maxTilesY") - 200)
  check (tag ++ " underGround = !(y > rockLayer)") (!(Float.ofInt y > num (field fl "rockLayer"))) (flag (field fl "underGround"))
  check (tag ++ " deeperThanRockLayer = !(y < rockLayer)") (!(Float.ofInt y < num (field fl "rockLayer"))) (flag (field fl "deeperThanRockLayer"))
  -- spiderScan from the state before SetSpawnFlagsForChosenTile, where nothing else there draws
  let playerTile := jint (field c "playerTile")
  let actualTile := (extraAt x y).getD (Int.ofNat tileType)
  let actualPlayerTile := if playerTile ≥ 0 then playerTile else (extraAt px py).getD 0
  let marbleSkip := actualTile == 367 || actualTile == 368 || actualPlayerTile == 367 || actualPlayerTile == 368
  if marbleSkip && Float.ofInt y > num (field fl "rockLayer") then
    let (res, trace) := ((spiderScan o spider).run {}).run.run { rng := rngOf (field c "pre") }
    match res with
    | .error e => check (tag ++ " spiderScan stopped") (reprStr e) "no stop"
    | .ok (found, _) =>
      check (tag ++ " spiderScan = Spawner.spawnSpider") found (flag (field fl "spawnSpider"))
      check (tag ++ " random after SetSpawnFlagsForChosenTile") (stateOf trace.rng)
        ((arr (field (field c "entry") "table")).map jint, jnat (field (field c "entry") "index"))
      hit s!"spiderScan checked (found {found})"
  let ctx : Context := {
    x, y, tileType, wallType := jnat (field c "wallType"), wallAtTile := jnat (field fl "wallAtTile"),
    worldSurface := num (field fl "worldSurface"), rockLayer := num (field fl "rockLayer"),
    maxTilesY := jint (field fl "maxTilesY"), dayTime := flag (field fl "dayTime"),
    waterTile := flag (field fl "waterTile"), livingTree := flag (field fl "livingTree"),
    noWorms := flag (field fl "noWorms"), underGround := flag (field fl "underGround"),
    nearMarble := flag (field fl "nearMarble"), nearGranite := flag (field fl "nearGranite"),
    offensiveToTim := flag (field fl "offensiveToTim"), zoneShadowCandle := flag (field fl "zoneShadowCandle"),
    fairyLog := flag (field fl "fairyLog"), halloween := flag (field fl "halloween"),
    expertMode := flag (field fl "expert"), goldCritterChance := jint (field fl "goldCritterChance"),
    cavernMonsterType := tableAt tables id,
    offFlags := [("ZoneSnow", flag (field fl "zoneSnow")), ("ZoneJungle", flag (field fl "zoneJungle")),
      ("ZoneCorrupt", flag (field fl "zoneCorrupt")), ("ZoneCrimson", flag (field fl "zoneCrimson")),
      ("ZoneHallow", flag (field fl "zoneHallow")), ("ZoneGlowshroom", flag (field fl "zoneGlowshroom")),
      ("ZoneGraveyard", flag (field fl "zoneGraveyard")), ("ZoneDungeon", flag (field fl "zoneDungeon")),
      ("ZoneMeteor", flag (field fl "zoneMeteor")), ("Spawner.invaders", flag (field fl "invaders")),
      ("Spawner.spawnUndergroundDesert", flag (field fl "spawnUndergroundDesert"))] }
  let act : N (Except Stop Outcome) := do
    let _ ← OriginalForestSpawn.nextN "Spawner::GetZombieSettings IL_0016" 7
    if let some out ← spiderBranch o spider (flag (field fl "spawnSpider")) then return .ok out
    underground o ctx
  let (res, trace) := (act.run {}).run.run { rng := rngOf (field c "entry") }
  match res with
  | .error e => check (tag ++ " stopped") (reprStr e) "no stop"
  | .ok (.error (.boundary s why), _) =>
    hit s!"boundary {s}: {why}"
    -- the declared inputs must meet that boundary's own CIL condition (an independent restatement)
    let t := tileType
    let expected : Bool := match s with
      | "Spawner::SpawnAnNPC IL_7e7f" => t == 60
      | "Spawner::SpawnAnNPC IL_82ba" => t == 225
      | "Spawner::SpawnAnNPC IL_87b3" => jnat (field c "wallType") == 86
      | "Spawner::SpawnAnNPC IL_909a" => [199, 200, 203, 234, 662].contains t
      | "Spawner::SpawnAnNPC IL_9447" => [23, 25, 112, 163, 661].contains t
      | "Spawner::SpawnAnNPC IL_bb5b" => !flag (field fl "underGround") && y > jint (field fl "maxTilesY") - 190
      | _ => false
    check (tag ++ s!" boundary {s} holds for the declared inputs") expected true
    -- what the model drew before the boundary is a prefix of the original's draws in this call
    let target := ((arr (field (field c "after") "table")).map jint, jnat (field (field c "after") "index"))
    let mut r := trace.rng
    let mut found := stateOf r == target
    for _ in [0:400] do
      if !found then
        r := (r.internalSample).2
        found := stateOf r == target
    check (tag ++ " draws before the boundary are a prefix of the original's") found true
    return
  | .ok (.ok out, st) =>
    let born := (arr (field c "births")).filter (fun b => !before.contains (jnat (field b "slot")))
    let model := st.births.map fun b =>
      (b.netID, (Float32.ofInt b.birth.x).toBits, (Float32.ofInt b.birth.y).toBits, b.birth.ai2.toBits,
        if b.birth.targetClosest then (0 : Int) else 255)
    -- NewNPC's set_Bottom(X, Y): the call argument is position + (width/2f, height)
    let native := born.map fun b =>
      let p := arr (field b "position")
      (jint (field b "netID"), (f32 p[0]! + Float32.ofInt (jint (field b "width")) / 2).toBits,
        (f32 p[1]! + Float32.ofInt (jint (field b "height"))).toBits, (jnat (field b "ai2")).toUInt32,
        jint (field b "target"))
    check (tag ++ " births (netID, Bottom, ai2, target) in slot order") model native
    match out with
    | .spawned bs => check (tag ++ " outcome lists the requested births") (bs.toArray.map (·.typeId)) (st.births.map (·.birth.typeId))
    | .nothing s => check (tag ++ " nothing") s "spawned"
    for b in st.births do hit s!"birth {b.netID}"
    let layer := if flag (field fl "underGround") then "dirt" else "cavern"
    hit s!"layer {layer} {if flag (field fl "dayTime") then "day" else "night"}"
    if luck != 0 then hit "luck != 0"
    check (tag ++ " random after SpawnAnNPC") (stateOf trace.rng) ((arr (field (field c "after") "table")).map jint, jnat (field (field c "after") "index"))
  for d in trace.draws do
    hit s!"draw {d.site}"

def main (args : List String) : IO UInt32 := do
  let some path := args.head? | throw (IO.userError "usage: ReplayUnderground native.json")
  let d ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let cases := arr (field d "cases")
  let tables := arr (field d "tables")
  let fromNet := field d "fromNetId"
  let isOne : Int → Bool := fun t => jint (field fromNet (toString t)) == 1
  for c in cases do runCase tables isOne c
  for (k, v) in (← coverage.get).toArray.qsort (fun a b => a.1 < b.1) do IO.println s!"coverage {k} {v}"
  for msg in (← firstFailures.get) do IO.eprintln s!"MISMATCH {msg}"
  IO.println s!"TOTAL: {cases.size} SpawnAnNPC calls, {← checks.get} checks, {← failures.get} mismatches"
  return if (← failures.get) == 0 then 0 else 1
