import Lean.Data.Json
import Lean4Terria.OriginalWorld
import Lean4Terria.OriginalForestSpawn
import Lean4Terria.OriginalUndergroundSpawn

/-! The night_surface_spawn birth that Main A's replay stopped on (update 49, `IL_462b: tile below the
surface`), reproduced from declared inputs only:

* the run's world file, with the scenario's declared tile fixture applied the way the death-client
  replay applies it, then checked cell by cell against the native start dump;
* the player row of that update (position, afk counter, luck), the NPCs active at the end of the
  previous update, the SpawnNPC stream at the end of the previous update;
* the original's static tables (`Main.tileSolid`, `tileSolidTop`, `wallHouse`,
  `TileID.Sets.InheritTypeOfTileBelowForNPCSpawning`, `WallID.Sets.AllowsUndergroundDesertEnemiesToSpawn`)
  and `NPCID.FromNetId`, read from the running original by `UndergroundProbe`.

The FROZEN released `OriginalForestSpawn` (55676f1a…) runs the attempt up to IL_45d5, where at night it
stops with `IL_4635: night` and its trace holds the stream, the chosen tile and the tile flags. The new
leaf then runs from that state. Compared: the net ID born this update (the original's new slot), and the
SpawnNPC stream at the end of the update (table and cursor). Usage: Update49 WORLD NATIVE PROBE [TICK]. -/

open Lean Lean4Terria
open OriginalUndergroundSpawn
open OriginalSurfaceNightSpawn (Birth Stop Outcome)
open OriginalForestSpawn (Rng)

private def field (j : Json) (k : String) := j.getObjValD k
private def jint (j : Json) : Int := j.getInt?.toOption.getD 0
private def jnat (j : Json) : Nat := (jint j).toNat
private def flag (j : Json) : Bool := j.getBool?.toOption.getD false
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def f32 (j : Json) : Float32 := Float32.ofBits (jnat j).toUInt32
private def has (j : Json) (k : String) : Bool := (j.getObjVal? k).isOk

initialize failures : IO.Ref Nat ← IO.mkRef 0
initialize checks : IO.Ref Nat ← IO.mkRef 0

private def check [BEq α] [Repr α] (tag : String) (model native : α) : IO Unit := do
  checks.modify (· + 1)
  if model == native then IO.println s!"ok   {tag}: {reprStr model}"
  else
    failures.modify (· + 1)
    IO.println s!"FAIL {tag}: model {reprStr model} native {reprStr native}"

private def rngOf (j : Json) : Rng := ⟨(arr (field j "table")).map (fun v => Int32.ofInt (jint v)), jnat (field j "index")⟩
private def stateOf (r : Rng) : Array Int × Nat := (r.table.map (·.toInt), r.inext)

/-- The death-client replay's `tileOf` (SETTILE): a typed cell is a fresh tile; a `null` type clears the
ground (`OriginalMining.clearGround`); `wall` / `liquid` overwrite. -/
private def tileOf (base : OriginalWorld.Tile) (j : Json) : OriginalWorld.Tile := Id.run do
  let mut tile := base
  if has j "type" then
    tile := if field j "type" == Json.null then
        { base with id := none, frame := none, shape := .full, tilePaint := 0, actuated := false
                    invisibleBlock := false, fullbrightBlock := false }
      else
        { (default : OriginalWorld.Tile) with
          id := some (jnat (field j "type")).toUInt16
          frame := if has j "frameX" then some (jint (field j "frameX"), jint (field j "frameY")) else none
          shape := if flag (field j "half") then .halfBlock
            else if jnat (field j "slope") != 0 then .slope (jnat (field j "slope")).toUInt8 else .full
          actuated := flag (field j "inActive") }
  if has j "wall" then tile := { tile with wall := (jnat (field j "wall")).toUInt16 }
  if has j "liquid" then
    let kind : OriginalWorld.LiquidKind := match jnat (field j "liquidType") with
      | 1 => .lava | 2 => .honey | 3 => .shimmer | _ => .water
    tile := { tile with liquid := if jnat (field j "liquid") == 0 then none
                                  else some { kind, amount := (jnat (field j "liquid")).toUInt8 } }
  return tile

private def spawnTile (terrain : OriginalWorld.Terrain) (x y : Int) : Option OriginalForestSpawn.Tile := do
  if x < 0 || y < 0 then none else
  let tile ← terrain.tile? x.toNat y.toNat
  let liquidType := match tile.liquid.map (·.kind) with
    | some .lava => 1 | some .honey => 2 | some .shimmer => 3 | _ => 0
  return { type := (tile.id.getD 0).toNat, active := tile.id.isSome, inActive := tile.actuated
           liquid := (tile.liquid.map (·.amount.toNat)).getD 0, liquidType, wall := tile.wall.toNat }

/-- `MysticLogFairiesEvent` world scan as the forest session does it (`Spawner.fairyLog`). -/
private def scanLogs (terrain : OriginalWorld.Terrain) : Bool := Id.run do
  let header := terrain.header
  let top := if header.remixWorld then header.height - 350 else header.surface.toUInt64.toNat - 10
  let bottom := if header.remixWorld then header.rockLayer.toUInt64.toNat else 100
  if top < bottom then return false
  for i in [:(header.width - 200 + 2) / 3] do
    for j in [:(top - bottom) / 2 + 1] do
      if (terrain.tile? (100 + 3 * i) (top - 2 * j)).any (fun t => t.id == some 488 && t.liquid.isNone) then
        return true
  return false

/-- `SetSpawnFlagsForChosenTile` IL_006f … IL_02d1 (marble / granite) recomputed from the draw VALUES the
frozen `OriginalForestSpawn` recorded for that scan (same order, same sites): the frozen trace stops at
IL_0319 without returning its flags. -/
private def marbleGranite (tileAt : Int → Int → Nat) (maxX maxY x y pX pY : Int)
    (draws : Array OriginalForestSpawn.Draw) : Bool × Bool := Id.run do
  if tileAt x y == 367 then return (true, false)
  if tileAt x y == 368 then return (false, true)
  if tileAt pX pY == 367 then return (true, false)
  if tileAt pX pY == 368 then return (false, true)
  let vals := (draws.filter fun d => d.site.startsWith "Spawner::SetSpawnFlagsForChosenTile IL_0").map (·.result)
  let mut k := 0
  let mut nm := false
  let mut ng := false
  let mut r := vals[k]!
  k := k + 1
  let step := vals[k]!
  k := k + 1
  if x - r < 0 then r := x
  if y - r < 0 then r := y
  if x + r ≥ maxX then r := maxX - x - 1
  if y + r ≥ maxY then r := maxY - y - 1
  let mut i := x - r
  while i ≤ x + r do
    let stepY := vals[k]!
    k := k + 1
    let mut j := y - r
    while j ≤ y + r do
      if tileAt i j == 367 then nm := true
      if tileAt i j == 368 then ng := true
      j := j + stepY
    i := i + step
  let mut r2 := vals[k]!
  k := k + 1
  let step2 := vals[k]!
  k := k + 1
  if pX - r2 < 0 then r2 := pX
  if pY - r2 < 0 then r2 := pY
  if pX + r2 ≥ maxX then r2 := maxX - pX - 2
  if pY + r2 ≥ maxY then r2 := maxY - pY - 2
  let mut i2 := pX - r2
  while i2 ≤ pX + r2 do
    let stepY := vals[k]!
    k := k + 1
    let mut j := pY - r2
    while j ≤ pY + r2 do
      if tileAt i2 j == 367 then nm := true
      if tileAt i2 j == 368 then ng := true
      j := j + stepY
    i2 := i2 + step2
  return (nm, ng)

structure Births where
  births : Array (Int × Birth) := #[]

abbrev N := StateT Births OriginalForestSpawn.M

def main (args : List String) : IO UInt32 := do
  let [worldPath, nativePath, probePath] := args.take 3 | throw (IO.userError "usage: Update49 WORLD NATIVE PROBE [TICK]")
  let tick := (args[3]?.bind String.toNat?).getD 49
  let native ← IO.ofExcept (Json.parse (← IO.FS.readFile nativePath))
  let probe ← IO.ofExcept (Json.parse (← IO.FS.readFile probePath))
  let mut terrain ← IO.ofExcept (OriginalWorld.decode (← IO.FS.readBinFile worldPath))
  for j in arr (field native "tiles") do
    let x := jnat (field j "x")
    let y := jnat (field j "y")
    if let some base := terrain.tile? x y then
      terrain := (terrain.replaceTile x y (tileOf base j)).getD terrain
  -- the fixture against the original's start dump [x, y, type, active, half, slope, inActive, fx, fy, wall, liquid, liquidType]
  let mut cellFails := 0
  let cells := arr (field (field native "start") "tiles")
  for c in cells do
    let v := (arr c).map jint
    let t := (terrain.tile? v[0]!.toNat v[1]!.toNat).getD default
    let ok := t.id.isSome == (v[3]! != 0) && (!t.id.isSome || (t.id.getD 0).toNat == v[2]!.toNat) &&
      t.wall.toNat == v[9]!.toNat && ((t.liquid.map (·.amount.toNat)).getD 0) == v[10]!.toNat
    if !ok then cellFails := cellFails + 1
  check s!"declared fixture equals the native start dump ({cells.size} cells, failing)" cellFails 0
  let h := terrain.header
  let st := field probe "statics"
  let boolArr := fun (k : String) => (arr (field st k)).map (fun b => flag b)
  let rows := arr (field native "rows")
  let row := rows[tick - 1]!
  let prev := rows[tick - 2]!
  let pl := field row "player"
  let pos := arr (field pl "position")
  let activePrev := (arr (field prev "slots")).filter (fun s => flag (field s "active"))
  let w : OriginalForestSpawn.World := {
    tile := spawnTile terrain, maxTilesX := h.width, maxTilesY := h.height,
    worldSurface := h.surface, rockLayer := h.rockLayer, underworldLayer := (h.height : Int) - 200
    spawnTileX := h.spawnX, sWidth := 1920, sHeight := 1200
    dayTime := false, time := 1000.0 + Float.ofNat tick, windSpeedTarget := h.windSpeedTarget
    oceanDistance := 250, beachDistance := 380, savedAngler := h.savedAngler, savedMechanic := h.savedMechanic
    downedSkeletron := h.downedSkeletron, unlockedSlimeOldSpawn := h.unlockedSlimeOldSpawn
    stinkBugChance := 1, butterflyChance := 1, goldCritterChance := 400, fairyLog := scanLogs terrain
    readyToFindBartender := false, isThereAWorldSurface := true, expertMode := h.gameMode == 1
    activeNPCTypes := activePrev.toList.map (fun s => jint (field s "type"))
    tileSolid := boolArr "tileSolid", tileSolidTop := boolArr "tileSolidTop", wallHouse := boolArr "wallHouse"
    inheritTypeOfTileBelow := boolArr "inheritBelow", desertWalls := boolArr "desertWalls"
    offFlags := [("bloodMoon", h.bloodMoon), ("eclipse", h.eclipse), ("hardMode", h.hardMode),
      ("raining", h.raining), ("remixWorld", h.remixWorld), ("tenthAnniversaryWorld", h.tenthAnniversary),
      ("invasionType!=0", h.invasionType != 0), ("gameMode!=Classic", h.gameMode != 0)] }
  -- nearbyActiveNPCs: the npcSlots of the NPCs in the active range after the previous update (the zombie)
  let p : OriginalForestSpawn.Player := {
    whoAmI := 0, active := true, dead := flag (field pl "dead"), position := (f32 pos[0]!, f32 pos[1]!)
    luck := f32 (field pl "luck"), nearbyActiveNPCs := Float32.ofNat activePrev.size
    heldItem := jnat (field pl "heldType"), afkCounter := jint (field pl "afkCounter") }
  let start := rngOf (field (field prev "rng") "SpawnNPC")
  let (res, trace) := OriginalForestSpawn.attempt w p start
  IO.println s!"frozen ForestSpawn: {reprStr res}; chosen {reprStr trace.chosen} ground {reprStr trace.groundY} tile {reprStr trace.tileType} wall {reprStr trace.wallType} water {reprStr trace.waterTile}; {trace.draws.size} draws"
  let some (x, y, _) := trace.chosen | do IO.println "no tile chosen"; return 1
  let stopWhy := match res with | .error (.unsupported why) => why | _ => ""
  let night := stopWhy.endsWith "IL_4635: night"
  let below := stopWhy.endsWith "IL_0319: spawn tile below the rock layer"
  unless night || below do
    check "frozen pre-part stop" stopWhy "IL_4635: night | IL_0319: below the rock layer"
    return 1
  let tileType := trace.tileType.getD 0
  let tileWall := fun (i j : Int) => ((spawnTile terrain i j).map (·.wall)).getD 0
  let tileKind := fun (i j : Int) => ((spawnTile terrain i j).map (·.type)).getD 0
  let wallAtTile := tileWall x y
  -- SetSpawnFlags: pX / pY = player.Center / 16
  let pX := (p.center.1.toFloat / 16).floor.toInt64.toInt
  let pY := (p.center.2.toFloat / 16).floor.toInt64.toInt
  let pWall := tileWall pX pY
  let (nearMarble, nearGranite) := marbleGranite tileKind h.width h.height x y pX pY trace.draws
  let fromNet := field probe "fromNetId"
  let isOne : Int → Bool := fun t => jint (field fromNet (toString t)) == 1
  let waterTile := trace.waterTile.getD false
  let ctx : Context := {
    x, y, tileType, wallType := trace.wallType.getD 0, wallAtTile
    worldSurface := h.surface, rockLayer := h.rockLayer, maxTilesY := h.height, dayTime := false
    waterTile, livingTree := pWall == 244
    -- no town NPC is near (none active): a house wall at the player's tile or AFK ≥ 300
    noWorms := (boolArr "wallHouse").getD pWall false || p.afkCounter ≥ 300
    underGround := !(Float.ofInt y > h.rockLayer), nearMarble, nearGranite
    fairyLog := w.fairyLog, expertMode := w.expertMode, goldCritterChance := 400
    -- this world's table is not declared here: a cavern-monster birth shows as -999999 and fails
    cavernMonsterType := fun _ _ => -999999 }
  let spider : SpiderContext := {
    x, y, wallAt := tileWall, pX, pY, rockLayer := h.rockLayer, maxTilesX := h.width, maxTilesY := h.height
    underworldLayer := (h.height : Int) - 200, deeperThanRockLayer := !(Float.ofInt y < h.rockLayer), waterTile }
  let ops : Ops N := {
    next := fun s n => OriginalForestSpawn.nextN s n
    nextRange := fun s a b => OriginalForestSpawn.nextR s a b
    rollLuck := fun s r => OriginalForestSpawn.rollLuck s p.luck r
    rollOnlyBadLuck := fun s r => OriginalForestSpawn.rollOnlyBadLuck s p.luck r
    countNPCs := fun t => do return Int.ofNat ((activePrev.filter (fun s => jint (field s "netID") == t)).size + ((← get).births.filter (·.1 == t)).size)
    anyHelpfulFairies := pure false
    anyNPCs := fun t => do return activePrev.any (fun s => jint (field s "netID") == t) || (← get).births.any (·.1 == t)
    spawn := fun _ b => do
      let mut t := b.typeId
      if isOne t then
        if (← OriginalForestSpawn.rollLuck "Spawner::SpawnNPC IL_000f" p.luck 180) == 0 then t := -4
      modify fun s => { s with births := s.births.push (t, b) } }
  let desert := boolArr "desertWalls"
  -- From the frozen stop: at IL_4635 the leaf starts at once. At IL_0319 the bridge first runs the new
  -- `spiderScan`, then (driver code, in the frozen `spawnAnNPC`'s order) SpawnAnNPC IL_0000 … IL_45d4:
  -- Next(7), the living-tree wall, the new `spiderBranch`, desert walls, water, the Old Shaking Chest.
  let act : N (Except Stop Outcome) := do
    if below then
      let spawnSpider ← spiderScan ops spider
      let _ ← OriginalForestSpawn.nextN "Spawner::GetZombieSettings IL_0016" 7
      if ctx.wallType == 244 then return .error (.boundary "bridge IL_0c36" "living-tree wall")
      if let some out ← spiderBranch ops spider spawnSpider then return .ok out
      if desert.getD (tileWall x y) false || desert.getD (tileWall x (y - 1)) false then
        return .error (.boundary "bridge IL_11d6" "desert wall")
      if waterTile then return .error (.boundary "bridge IL_1cd1" "deep water")
      if h.downedSkeletron then
        if (← ops.rollLuck "Spawner::SpawnAnNPC IL_2539" 20) == 0 && !waterTile && y < (h.height : Int) - 210 &&
            !h.unlockedSlimeOldSpawn then
          if !(← ops.anyNPCs 685) then
            let b : Birth := { typeId := 685, x := x * 16 + 8, y := y * 16 }
            ops.spawn "Spawner::SpawnAnNPC IL_2569" b
            return .ok (.spawned [b])
    underground ops ctx
  let (res2, trace2) := ((act.run {}).run).run { rng := trace.rng }
  IO.println s!"frozen stop: {stopWhy}; nearMarble {nearMarble} nearGranite {nearGranite}; player tile ({pX}, {pY}) wall {pWall}"
  match res2 with
  | .error e => check "leaf" (reprStr e) "no stop"; return 1
  | .ok (.error stop, _) => check "leaf" (reprStr stop) "a selection"; return 1
  | .ok (.ok out, births) =>
    IO.println s!"leaf: tile ({x}, {y}) type {tileType} wall {wallAtTile} wallType {ctx.wallType} underGround {ctx.underGround} worldSurface {h.surface} rockLayer {h.rockLayer}; {reprStr out}"
    for d in trace2.draws do IO.println s!"  draw {d.site} {d.call} = {d.result}"
    let before := (arr (field prev "slots")).map (fun s => flag (field s "active"))
    let slots := arr (field row "slots")
    let nativeBorn := (List.range slots.size).filterMap fun i =>
      if flag (field slots[i]! "active") && !(before[i]?.getD false) then some (jint (field slots[i]! "netID")) else none
    check s!"update {tick}: net IDs born (leaf vs the original's new slots)" (births.births.toList.map (·.1)) nativeBorn
    for i in [:slots.size] do
      if flag (field slots[i]! "active") && !(before[i]?.getD false) then
        let q := arr (field slots[i]! "position")
        IO.println s!"  native slot {i}: position after its first update ({(f32 q[0]!).toFloat}, {(f32 q[1]!).toFloat}); leaf Bottom ({x * 16 + 8}, {y * 16})"
    check s!"update {tick}: SpawnNPC stream at the end of the update" (stateOf trace2.rng)
      ((arr (field (field (field row "rng") "SpawnNPC") "table")).map jint, jnat (field (field (field row "rng") "SpawnNPC") "index"))
  IO.println s!"TOTAL: {← checks.get} checks, {← failures.get} mismatches"
  return if (← failures.get) == 0 then 0 else 1
