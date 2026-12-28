import Lean.Data.Json
import Lean4Terria.OriginalForestSpawn
import Lean4Terria.OriginalForestNightSpawn

open Lean Lean4Terria
open OriginalForestSpawn (Rng M)
open OriginalForestNightSpawn (Birth)

private def arr (j : Json) : Array Json := j.getArr?.toOption.getD #[]
private def int (j : Json) : Int := j.getInt?.toOption.getD 0
private def flag (j : Json) : Bool := j.getBool?.toOption.getD false
private def str (j : Json) : String := j.getStr?.toOption.getD ""
private def rng (j : Json) : Rng :=
  ⟨(arr (j.getObjValD "table")).map (Int32.ofInt ∘ int), (int (j.getObjValD "index")).toNat⟩

private def check [BEq α] [Repr α] (tag : String) (actual expected : α) : IO Unit := do
  unless actual == expected do
    throw <| IO.userError s!"{tag}: Lean {repr actual}; native {repr expected}"

private def readRolls (rows : Array Json) : Array (Int × Int × Int) :=
  rows.map fun value =>
    let r := arr value
    (int r[0]!, int r[1]!, int r[2]!)

private def checkTrace (tag : String) (trace : OriginalForestSpawn.Trace)
    (rolls : Array (Int × Int × Int)) (after : Rng) : IO Unit := do
  check (tag ++ " bounded rolls") (trace.draws.map fun d => (d.call, d.result))
    (rolls.map fun (lo, hi, value) =>
      ((if lo == 0 then s!"Next({hi})" else s!"Next({lo}, {hi})"), value))
  check (tag ++ " random cursor and full table") trace.rng after

private def simulate (program : M α) (before : Rng) :
    IO (α × OriginalForestSpawn.Trace) := do
  let (result, trace) := (program.run).run { rng := before }
  let value ← IO.ofExcept (result.mapError fun err => IO.userError (reprStr err))
  return (value, trace)

private def f32 (j : Json) : Float32 := Float32.ofBits (int j).toNat.toUInt32

private def checkBirth (tag : String) (birth : Json) : IO Unit := do
  let field := birth.getObjValD
  let slot := int (field "slot")
  if slot < 0 || slot ≥ 200 then throw <| IO.userError s!"{tag} rejected allocator slot {slot}"
  let a := arr (field "args")
  let actor := (field "created").getObjValD
  check (tag ++ " active") (flag (actor "active")) true
  check (tag ++ " netID") (int (actor "netID")) (int a[2]!)
  let pos := arr (actor "position")
  let x := pixel (int a[0]!) - pixel (int (actor "width")) / 2
  let y := pixel (int a[1]! - int (actor "height"))
  check (tag ++ " initialized position") (x, y) (f32 pos[0]!, f32 pos[1]!)
where
  pixel (value : Int) : Float32 := (Int32.ofInt value).toFloat32

private def float (j : Json) : Float := (j.getNum?.toOption.getD 0).toFloat

private def originalGrid (doc : Json) : Option OriginalForestSpawn.World := do
  let geo ← (doc.getObjVal? "geometry").toOption
  let f := geo.getObjValD
  let b := (arr (f "box")).map int
  let box := (b[0]!, b[1]!, b[2]!, b[3]!)
  let cells := (arr (f "tiles")).foldl (init := ({} : Std.HashMap (Int × Int) OriginalForestSpawn.Tile)) fun cells cell =>
    let a := arr cell
    cells.insert (int a[0]!, int a[1]!) {
      type := (int a[2]!).toNat, active := flag a[3]!, inActive := flag a[4]!
      liquid := (int a[5]!).toNat, liquidType := (int a[6]!).toNat, wall := (int a[7]!).toNat }
  let arrays := (f "arrays").getObjValD
  let flags name : Array Bool := Id.run do
    let members := arr (arrays name)
    let capacity := (int (arr members.back!)[1]!).toNat
    let mut values := Array.replicate capacity false
    for member in members do
      if let .ok index := member.getInt? then
        values := values.set! index.toNat true
    return values
  return {
    tile := OriginalForestSpawn.boxLookup cells box
    maxTilesX := int (f "width"), maxTilesY := int (f "height")
    worldSurface := float (f "surface"), rockLayer := float (f "rockLayer")
    underworldLayer := int (f "height") - 200, spawnTileX := int (f "spawnX")
    sWidth := 1920, sHeight := 1200, dayTime := false, time := float (doc.getObjValD "time")
    windSpeedTarget := 0, oceanDistance := 250, beachDistance := 380
    stinkBugChance := 1, butterflyChance := 1, goldCritterChance := 400
    fairyLog := true, savedAngler := false, readyToFindBartender := false
    isThereAWorldSurface := true, expertMode := false
    tileSolid := flags "tileSolid", tileSolidTop := flags "tileSolidTop", wallHouse := flags "wallHouse"
    inheritTypeOfTileBelow := flags "inheritBelow", desertWalls := flags "desertWalls" }

private def checkRejection (tag : String) (w : OriginalForestSpawn.World) (player : Json)
    (before after : Rng) (rolls : Array (Int × Int × Int)) (site : Int) : IO Unit := do
  let p := player.getObjValD
  let position := arr (p "position")
  let player : OriginalForestSpawn.Player := {
    whoAmI := 1, active := true, dead := false
    position := (f32 position[0]!, f32 position[1]!), luck := f32 (p "luck")
    nearbyActiveNPCs := f32 (p "nearbyActiveNPCs") }
  let (result, trace) := OriginalForestSpawn.attempt w player before
  let outcome ← IO.ofExcept (result.mapError fun e => IO.userError (reprStr e))
  let site' := match outcome with
    | .tooManyNPCs => 0x1d
    | .rateRoll _ => 0x2c
    | .noSpawnTile => 0x3d
    | .onScreen .. => 0x49
    | .postCheck _ => 0x82
    | _ => 0
  check (tag ++ " production rejection") site' site
  checkTrace (tag ++ " production rejection") trace rolls after

private def verify (path : String) : IO Unit := do
  let doc ← IO.ofExcept <| Json.parse (← IO.FS.readFile path)
  let name := str (doc.getObjValD "scenario")
  let frames := arr (doc.getObjValD "frames")
  let direct := name.startsWith "sweep-"
  let geometry := originalGrid doc
  let mut lastRng := OriginalForestSpawn.Rng.seed (int (doc.getObjValD "seed"))
  let mut dryCount := 0
  let mut wetLeaves := 0
  let mut aquatic := 0
  let mut noSlot := 0
  let mut rateRejected := 0
  let mut positionRejected := 0
  let mut settingsCount := 0
  let mut productionRejects := 0
  let mut ids : Array Int := #[]
  for (row, idx) in frames.zipIdx do
    let field := row.getObjValD
    let tag := s!"{name} tick {idx + 1}"
    let phase := (field "phase").getObjValD
    let before := rng (phase "before")
    let after := rng (phase "after")
    let rolls := readRolls (arr (field "rolls"))
    if direct then lastRng := OriginalForestSpawn.Rng.seed (int (field "attemptSeed"))
    check (tag ++ " initial phase RNG") before lastRng
    lastRng := after
    let mut replay := before
    for (lo, hi, value) in rolls do
      let (actual, next) := replay.nextRange lo hi
      check (tag ++ " native bounded value") actual value
      replay := next
    check (tag ++ " full SpawnNPC phase") replay after
    check (tag ++ " total native RNG samples") rolls.size (int (phase "samples")).toNat
    let births := arr (field "births")
    let attempt := (arr (field "attemptReturn")).map int
    if attempt.size == 2 && attempt[1]! == 0 then
      check (tag ++ " rejected attempt leaves no births") births.size 0
      check (tag ++ " rejected attempt skips SpawnAnNPC") (row.getObjVal? "entry").isOk false
      if let some w := geometry then
        checkRejection tag w (field "player") before after rolls attempt[0]!
        productionRejects := productionRejects + 1
      match attempt[0]! with
      | 0x1d => noSlot := noSlot + 1
      | 0x2c => rateRejected := rateRejected + 1
      | 0x3d | 0x49 | 0x82 => positionRejected := positionRejected + 1
      | address => throw <| IO.userError s!"{tag}: unknown rejection at {address}"
    if let .ok entry := row.getObjVal? "entry" then
      let input := (field "inputs").getObjValD
      let nativeSettings := (arr (field "settings")).map int
      let start := (int (field "entryRollIndex")).toNat
      let hp := int ((field "player").getObjValD "statLifeMax")
      let (settings, trace) ← simulate
        (OriginalForestNightSpawn.getZombieSettings OriginalForestSpawn.nextN (hp ≤ 100) (int (input "numberPlayers")))
        (rng entry)
      check (tag ++ " starting health predicate") (if hp ≤ 100 then 1 else 0) (int (input "startingHealth"))
      check (tag ++ " zombie settings") nativeSettings
        #[settings.family, if settings.canSpawnArmed then 1 else 0,
          settings.torchDenominator, settings.graveyardDenominator]
      checkTrace (tag ++ " GetZombieSettings") trace (rolls.extract start (start + 1))
        (rng (field "afterSettings"))
      settingsCount := settingsCount + 1
      let finish := (int (field "returnRollIndex")).toNat
      let returnSite := int (field "selectedReturn")
      let x := int (input "x")
      let y := int (input "y")
      let tile := (int (input "tileType")).toNat
      let time := (field "clock").getObjValD
      let view : OriginalForestNightSpawn.Surface := {
        groundType := tile, moonPhase := (int (time "moonPhase")).toNat
        tooWindyForFireFlies := flag (field "tooWindy")
        fireFlyChance := int (field "fireFlyChance"), fireFlyMultiple := int (field "fireFlyMultiple") }
      let water := int (input "waterTile") != 0
      let wetChoice := OriginalForestNightSpawn.chooseInlandWater OriginalForestSpawn.nextN tile y 323
        (int (field "goldCritterChance"))
      if let .ok leaf := row.getObjVal? "leaf" then
        check (tag ++ " ordinary surface preconditions")
          (int (input "surface"), int (input "raining"), int (input "graveyard"),
            (f32 ((field "player").getObjValD "luck")).toBits, flag (time "dayTime"))
          (1, 0, 0, 0, false)
        let first := (int (field "leafRollIndex")).toNat
        let (expected, trace) ← simulate (OriginalForestNightSpawn.choose OriginalForestSpawn.nextN view settings) (rng leaf)
        checkTrace (tag ++ " ordinary night leaf") trace (rolls.extract first finish)
          (rng (field "afterChoice"))
        let args := births.map fun birth =>
          let a := arr (birth.getObjValD "args")
          (int a[0]!, int a[1]!, int a[2]!, int a[3]!)
        check (tag ++ " selected births") args
          (expected.toArray.map fun b => (x * 16 + 8 + b.xOffset, y * 16 + b.yOffset, b.typeId, 0))
        for birth in births do
          checkBirth tag birth
          check (tag ++ " NPC allocation RNG") (rng (birth.getObjValD "before")) (rng (birth.getObjValD "after"))
        for b in expected do
          if !ids.contains b.typeId then ids := ids.push b.typeId
        if water then
          let (result, trace) ← simulate wetChoice (rng (field "afterSettings"))
          check (tag ++ " failed inland water gate") result none
          check (tag ++ " wet tile initial roll") (trace.draws.map (·.result))
            ((rolls.extract (start + 1) (start + 2)).map (·.2.2))
          wetLeaves := wetLeaves + 1
        else dryCount := dryCount + 1
      else if water && (#[0x1fbc, 0x23e8, 0x2426, 0x2454] : Array Int).contains returnSite then
        let (result, trace) ← simulate wetChoice (rng (field "afterSettings"))
        let waterIds := births.map fun b => int (arr (b.getObjValD "args"))[2]!
        check (tag ++ " inland water result") (result.toArray) waterIds
        checkTrace (tag ++ " inland water rolls") trace (rolls.extract (start + 1) finish)
          (rng (field "afterChoice"))
        aquatic := aquatic + 1
  IO.println s!"{name}: {frames.size} phases, {settingsCount} zombie settings, {dryCount} dry and {wetLeaves} wet surface selections, {aquatic} early inland water outcomes."
  IO.println s!"  Rejects: {rateRejected} rate, {positionRejected} tile/screen/post-check, {noSlot} nearby-NPC cap."
  if geometry.isSome then
    IO.println s!"  {productionRejects} full rejections independently replayed through OriginalForestSpawn.attempt."
  IO.println s!"  Ordinary selected net IDs: {repr (ids.qsort (· < ·))}"

def main (args : List String) : IO Unit := do
  if args.isEmpty then throw <| IO.userError "Expected native JSON capture paths"
  for path in args do verify path
