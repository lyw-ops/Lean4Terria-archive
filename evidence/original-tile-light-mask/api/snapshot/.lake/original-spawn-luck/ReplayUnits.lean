import Lean.Data.Json
import Std.Data.HashMap
import Lean4Terria.OriginalForestSpawn
import Lean4Terria.OriginalLuck

/-! Independent replay of `LuckProbe` (real unmodified desktop methods). Every row starts from its
declared input (seed, draw prefix, fields, tiles) and is run through the formal modules; the
native result, the 56-entry table and the cursor are only compared, with zero tolerance. -/

open Lean Lean4Terria Lean4Terria.OriginalForestSpawn

private def field (j : Json) (k : String) := j.getObjValD k
private def jint (j : Json) : Int := j.getInt?.toOption.getD 0
private def jnat (j : Json) : Nat := (jint j).toNat
private def flag (j : Json) : Bool := j.getBool?.toOption.getD false
private def str (j : Json) : String := j.getStr?.toOption.getD ""
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def f32 (j : Json) : Float32 := Float32.ofBits (jnat j).toUInt32

initialize failures : IO.Ref Nat ← IO.mkRef 0
initialize checks : IO.Ref Nat ← IO.mkRef 0
initialize firstFailures : IO.Ref (Array String) ← IO.mkRef #[]

private def check [BEq α] [Repr α] (tag : String) (model native : α) : IO Unit := do
  checks.modify (· + 1)
  unless model == native do
    failures.modify (· + 1)
    firstFailures.modify fun a => if a.size < 40 then a.push s!"{tag}: model {reprStr model} native {reprStr native}" else a

private def stateOf (r : Rng) : Array Int × Nat := (r.table.map (·.toInt), r.inext)
private def nativeState (j : Json) : Array Int × Nat := ((arr (field j "table")).map jint, jnat (field j "index"))

private def seeded (seed burn : Nat) : Rng := Id.run do
  let mut r := Rng.seed seed
  for _ in [0:burn] do r := r.internalSample.2
  return r

private def luckRows (rows : Array Json) : IO Unit := do
  for row in rows do
    let m := str (field row "method")
    let luck := f32 (field row "luck")
    let range := jint (field row "range")
    let rng := seeded (jnat (field row "seed")) (jnat (field row "burn"))
    let act : M Int := match m with
      | "RollLuck" => rollLuck "t" luck range
      | "RollBadLuck" => rollBadLuck "t" luck range
      | "RollBadLuckExtreme" => rollBadLuckExtreme "t" luck range
      | "RollOnlyBadLuck" => rollOnlyBadLuck "t" luck range
      | _ => rollOnlyBadLuckExtreme "t" luck range
    let (r, t) := (act.run.run { rng })
    let tag := s!"{m}(luck bits {luck.toBits}, {range}) seed {jint (field row "seed")}+{jint (field row "burn")}"
    match r with
    | .ok v => check (tag ++ " result") v (jint (field row "result"))
    | .error e => check (tag ++ " stopped") (reprStr e) "no stop"
    check (tag ++ " random") (stateOf t.rng) (nativeState (field row "after"))

private def recalcRows (md : Json) (rows : Array Json) : IO Unit := do
  let good := jint (field md "ladyBugGoodLuckTime")
  let bad := jint (field md "ladyBugBadLuckTime")
  for row in rows do
    let lady := OriginalLuck.ladyBugLuck (jint (field row "ladyBugLuckTimeLeft")) good bad
    let coin := f32 (field row "coinLuck")
    let f : OriginalLuck.Factors := {
      ladyBugLuck := lady, torchLuck := f32 (field row "torchLuck"),
      luckPotion := (jnat (field row "luckPotion")).toUInt8, kiteLuckLevel := (jnat (field row "kiteLuckLevel")).toUInt8,
      usedGalaxyPearl := flag (field row "usedGalaxyPearl"), lanternsUp := flag (field row "lanternsUp"),
      hasGardenGnomeNearby := flag (field row "hasGardenGnomeNearby"), stinky := flag (field row "stinky"),
      equipmentBasedLuckBonus := f32 (field row "equipmentBasedLuckBonus"), coinLuck := coin,
      brokenMirrorBadLuck := flag (field row "brokenMirrorBadLuck") }
    let tag := s!"RecalculateLuck {row.compress.take 160}"
    check (tag ++ " GetLadyBugLuck") lady.toBits (jnat (field row "ladyBugLuck")).toUInt32
    check (tag ++ " CalculateCoinLuck") (OriginalLuck.coinLuckBonus coin).toBits (jnat (field row "coinLuckBonus")).toUInt32
    check (tag ++ " luck") (OriginalLuck.recalculate f).toBits (jnat (field row "luck")).toUInt32

private def equipRows (rows : Array Json) : IO Unit := do
  for row in rows do
    let fl := (arr (field row "flagsAfter")).map flag
    let a : OriginalLuck.Accessories := {
      luckyClover := fl[0]!, wiltedClover := fl[1]!, ravenFeather := fl[2]!,
      luckyHorseshoe := fl[3]!, luckyCoin := fl[4]! }
    let isLocal := if (field row "item").isNull then flag (field row "local") else true
    check s!"UpdateEquips luck {row.compress.take 120}" (OriginalLuck.equipmentBonus isLocal a).toBits
      (jnat (field row "equipmentBasedLuckBonus")).toUInt32
    if !(field row "item").isNull then
      check s!"item {jint (field row "item")} sets exactly its hasLuck flag" fl
        (if jint (field row "item") == 158 then #[false, false, false, true, false] else #[false, false, false, false, true])

private def world (md wj : Json) (expert : Bool) : World := Id.run do
  let mut tiles : Std.HashMap (Int × Int) Tile := {}
  for t in arr (field wj "tiles") do
    tiles := tiles.insert (jint (field t "x"), jint (field t "y"))
      { type := jnat (field t "type"), active := flag (field t "active"), wall := jnat (field t "wall") }
  let solidFrom := jint (field wj "solidRowsFrom")
  let solidType := jnat (field wj "solidType")
  let tiles' := tiles
  let w := jint (field wj "width")
  let h := jint (field wj "height")
  let desert := (arr (field md "desertWalls")).map jnat
  let maxWall := 400
  return {
    tile := fun x y => if x < 0 || y < 0 || x ≥ w || y ≥ h then none else
      some ((tiles'.get? (x, y)).getD (if y ≥ solidFrom then { type := solidType, active := true } else {})),
    maxTilesX := w, maxTilesY := h, worldSurface := Float.ofInt (jint (field wj "worldSurface")),
    rockLayer := Float.ofInt (jint (field wj "rockLayer")), underworldLayer := jint (field md "underworldLayer"),
    spawnTileX := w / 2, sWidth := jint (field md "sWidth"), sHeight := jint (field md "sHeight"),
    dayTime := true, time := 13500, windSpeedTarget := 0, oceanDistance := jint (field md "oceanDistance"),
    beachDistance := jint (field md "beachDistance"), stinkBugChance := 1, butterflyChance := 1, goldCritterChance := 1,
    fairyLog := false, savedAngler := false, readyToFindBartender := false, isThereAWorldSurface := true,
    expertMode := expert, defaultSpawnRate := jint (field md "defaultSpawnRate"),
    defaultMaxSpawns := jint (field md "defaultMaxSpawns"),
    tileSolid := #[], tileSolidTop := #[], wallHouse := #[], inheritTypeOfTileBelow := #[],
    desertWalls := (Array.range maxWall).map desert.contains }

private def chosenRows (md wj : Json) (rows : Array Json) : IO Unit := do
  let w := world md wj false
  for row in rows do
    let rng := seeded (jnat (field row "seed")) (jnat (field row "burn"))
    check "chosen-tile entry state" (stateOf rng) (nativeState (field row "before"))
    let (r, t) := ((chosenTileFlags w (jint (field row "px")) (jint (field row "py")) (jint (field row "x")) (jint (field row "y"))
      (jnat (field row "tile"))).run.run { rng })
    let tag := s!"SetSpawnFlagsForChosenTile {row.compress.take 70}"
    match r with
    | .ok f =>
      check (tag ++ " flags") [f.nearMarble, f.nearGranite, f.waterTile, f.undergroundDesert, f.surfaceSpawn,
          f.deeperThanRockLayer, f.isOcean, f.isBeach]
        ([ "nearMarble", "nearGranite", "waterTile", "spawnUndergroundDesert", "surfaceSpawn", "deeperThanRockLayer",
           "isOcean", "isBeach"].map fun k => flag (field row k))
    | .error e => check (tag ++ " stopped") (reprStr e) "no stop"
    check (tag ++ " random") (stateOf t.rng) (nativeState (field row "after"))

private def rateRows (md wj : Json) (rows : Array Json) : IO Unit := do
  for row in rows do
    let w := world md wj (flag (field row "expert"))
    let p : Player := {
      whoAmI := 0, active := true, dead := false,
      position := (Float32.ofNat (60 * 16), Float32.ofNat (120 * 16 - 42)), luck := f32 (field row "luck"),
      townNPCs := jint (field row "towns"), nearbyActiveNPCs := f32 (field row "near") }
    let rng := seeded (jnat (field row "seed")) (jnat (field row "burn"))
    let (r, t) := ((spawnRates w p).run.run { rng })
    let tag := s!"GetSpawnRate {row.compress.take 120}"
    check (tag ++ " Spawner.luck = Player.luck") p.luck.toBits (jnat (field row "spawnerLuck")).toUInt32
    match r with
    | .ok (sr, ms, friendly) =>
      check (tag ++ " (spawnRate, maxSpawns, spawnFriendly)") (sr, ms, friendly)
        (jint (field row "spawnRate"), jint (field row "maxSpawns"), flag (field row "spawnFriendly"))
    | .error e => check (tag ++ " stopped") (reprStr e) "no stop"
    check (tag ++ " random") (stateOf t.rng) (nativeState (field row "after"))

def main (args : List String) : IO UInt32 := do
  let some path := args.head? | throw (IO.userError "usage: ReplayUnits native.json")
  let d ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let md := field d "meta"
  let wj := field d "world"
  let parts : List (String × (Array Json → IO Unit)) := [("luck", luckRows), ("recalc", recalcRows md),
    ("equip", equipRows), ("chosenTile", chosenRows md wj), ("spawnRate", rateRows md wj)]
  for (name, run) in parts do
    let before ← failures.get
    let rows := arr (field d name)
    run rows
    IO.println s!"{name}: {rows.size} rows, {(← failures.get) - before} mismatches"
  for msg in (← firstFailures.get) do IO.eprintln s!"MISMATCH {msg}"
  IO.println s!"TOTAL: {← checks.get} checks, {← failures.get} mismatches"
  return if (← failures.get) == 0 then 0 else 1
