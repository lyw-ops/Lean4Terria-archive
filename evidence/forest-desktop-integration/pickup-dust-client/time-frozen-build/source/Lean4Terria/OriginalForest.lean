import Lean4Terria.OriginalCombat
import Lean4Terria.OriginalForestAmbience
import Lean4Terria.OriginalForestClock
import Lean4Terria.OriginalTimeCaller
import Lean4Terria.OriginalForestSpawn
import Lean4Terria.OriginalSceneWaterStyle
import Lean4Terria.OriginalTileRules
import Lean4Terria.OriginalWallWork.Tables

/-! The open-world forest spawn phase, between players and NPC updates. -/

namespace Lean4Terria.OriginalForest

open OriginalCollision (Grid Vector)
open OriginalForestSpawn (Outcome Rng)
open OriginalPlayerCollision (Body)
open OriginalPlayerMovement (Controls)
open OriginalWorld (Terrain)

structure WeatherState where
  dry : OriginalForestClock.DryWeather
  random : UnifiedRandom
  ambience : OriginalForestAmbience.State
  skySpawn : Option OriginalForestAmbience.SkySpawn := none
  windyDay : Bool := false

structure State where
  clock : OriginalForestClock.Clock
  critters : OriginalForestClock.CritterChances
  spawnRandom : Rng
  timeRandom : UnifiedRandom
  slimeRainTime : Float
  fairyLog : Bool
  townNPCs : Nat := 0
  afkCounter : Nat := 0
  playerFlags : List (String × Bool) := []
  candleZones : OriginalCandleBuffs.Zones := {}
  sceneMetrics : Option OriginalSceneWaterStyle.Metrics := none
  zoneBeach : Bool := false
  tick : Nat := 0
  townSpawnCheckTicks : Nat := 0
  ranTownCensus : Bool := false
  /-- `Main.halloween`, `Main.xMas` as `Main.checkHalloween` / `checkXMas` last set them (at world load and
  at every dawn, `UpdateTime_StartDay`); `none` until the caller supplies the date, and again at dawn. -/
  season : Option (Bool × Bool) := none
  /-- The full `Main.UpdateTime` caller (`OriginalTimeCaller`) when the saved weather could be read; the
  legacy dry clock below runs only without it. -/
  timeCaller : Option OriginalTimeCaller.State := none
  starfallBoost : Float32 := 1
  anglerQuest : Option Nat := none
  loadedCloudBackground : Float32 := 0
  lastSpawn : Option Outcome := none
  /-- First unimplemented spawn, NPC, or clock phase. Later spawn attempts continue. -/
  stopped : Option String := none
  timeBoundary : Option OriginalForestClock.OpeningTimeBoundary := none
  weather : Option WeatherState := none
  weatherBoundary : Option OriginalForestClock.OpeningWeatherBoundary := none

def State.needsWindHash (state : State) : Bool :=
  state.weatherBoundary.isNone && state.weather.any (fun runtime => runtime.dry.windCounter ≤ 1)

/-- `UpdateWindyDayState` reads the existing target before `updateCloudLayer`
and `UpdateWeather` run in the same update. -/
def State.advanceWeather (state : State) (header : OriginalWorld.Header) (body : Body)
    (lifeMax : Nat) (windGuidHash : Option Int32) : State :=
  if header.raining || state.weatherBoundary.isSome then state else
  match state.weather with
  | none => state
  | some runtime =>
    let windyDay := OriginalForestAmbience.windyDayMusic state.clock 0 runtime.dry.windTarget runtime.windyDay
    let ambientWorld : OriginalForestAmbience.World := {
      time := state.clock.time, dayTime := state.clock.dayTime, worldSurface := header.surface
      underworldLayer := (header.height : Int) - 200, windTarget := runtime.dry.windTarget
      windyDayMusic := windyDay, butterflyChance := state.critters.butterflyChance
      tenthAnniversary := header.tenthAnniversary, eclipse := header.eclipse
      hardMode := header.hardMode, bloodMoon := header.bloodMoon }
    let zone := fun name => (state.playerFlags.lookup name).getD false
    let viewer : OriginalForestAmbience.Player := {
      slot := 0, positionY := body.position.y, desert := zone "ZoneDesert", hallow := zone "ZoneHallow"
      beach := state.zoneBeach, jungle := zone "ZoneJungle", corrupt := zone "ZoneCorrupt", crimson := zone "ZoneCrimson" }
    let ambience := OriginalForestAmbience.step runtime.ambience ambientWorld #[viewer] runtime.random
    let inputs : OriginalForestClock.DryWeatherInputs := { hasLifeCrystal := lifeMax ≥ 120, windGuidHash }
    match OriginalForestClock.advanceDryWeather runtime.dry ambience.random inputs with
    | .ok (dry, random) =>
      { state with weather := some { dry, random, ambience := ambience.state, skySpawn := ambience.spawn, windyDay } }
    | .error why => { state with weatherBoundary := some why }

private def scanLogs (terrain : Terrain) : Bool := Id.run do
  let header := terrain.header
  let top := if header.remixWorld then header.height - 350 else header.surface.toUInt64.toNat - 10
  let bottom := if header.remixWorld then header.rockLayer.toUInt64.toNat else 100
  if top < bottom then return false
  for i in [:(header.width - 200 + 2) / 3] do
    for j in [:(top - bottom) / 2 + 1] do
      if (terrain.tile? (100 + 3 * i) (top - 2 * j)).any (fun t => t.id == some 488 && t.liquid.isNone) then
        return true
  return false

/-- Refresh the spawn inputs read by Player.UpdateBiomes on the next tick.

This is one `SceneMetrics.Scan` of the shared `_playerSceneMetrics`. The defaults are
`Player.UpdateSceneMetrics` (no visual area, no PerspectivePlayer when `selectedItem` is 0),
which the headless host calls once per update. The desktop client instead reaches
`Main.UpdateSceneMetrics` from Lighting state 1 and supplies the visual area, the held item
type and the real `GameUpdateCount`. -/
def State.scanScene (state : State) (terrain : Terrain) (body : Body)
    (combat : OriginalCombat.State) (selectedItem : Nat := 0)
    (visualArea : Option OriginalSceneWaterStyle.Rect := none) (skyblockLowTiles : Bool := false)
    (gameUpdateCount : Option Nat := none) : State :=
  let header := terrain.header
  let world := OriginalSceneWaterStyle.World.ofTerrain terrain header.infectedSeed skyblockLowTiles
  let center := OriginalSceneWaterStyle.playerCenter (body.position.x, body.position.y) body.width body.height
  let count := gameUpdateCount.getD state.tick
  let cached := state.sceneMetrics.any fun m =>
    m.lastScanTime == count && m.center.1 == center.1 && m.center.2 == center.2
  let m := OriginalSceneWaterStyle.scan world state.sceneMetrics count center visualArea
  -- Scan's same-tick/center early return precedes AddPlayerEffects too.
  let m := if cached then m else { m with candleZones := m.candleZones.withHeld selectedItem }
  let (_, graveyard) := OriginalRecipeCatalog.biomeFlagsAt terrain body
  let dungeonWall := (terrain.tile? m.tileCenter.1.toNat m.tileCenter.2.toNat).any
    (fun tile => OriginalWallWork.Tables.wallDungeon tile.wall)
  let dungeonDepth := if header.drunkWorld then max header.surface (Float.ofInt (header.dungeon.2 + 40))
    else header.surface
  let flags := [
    ("ZoneCorrupt", m.zoneCorrupt), ("ZoneCrimson", m.zoneCrimson), ("ZoneHallow", m.zoneHallow),
    ("ZoneJungle", m.zoneJungle), ("ZoneSnow", m.zoneSnow), ("ZoneDesert", m.zoneDesert),
    ("ZoneGlowshroom", m.zoneGlowshroom), ("ZoneGraveyard", graveyard),
    ("ZoneMeteor", m.meteorTileCount ≥ 75),
    ("ZoneDungeon", dungeonWall && Float.ofInt m.tileCenter.2 > dungeonDepth && m.dungeonTileCount ≥ 250),
    -- `CalculateZones` IL_01d2..01dd: the centre tile's wall is the Lihzahrd brick wall.
    ("ZoneLihzhardTemple", (terrain.tile? m.tileCenter.1.toNat m.tileCenter.2.toNat).any (·.wall == 87)) ]
  let townNPCs := OriginalForestGuide.townCount ⟨center.1, center.2⟩ combat.residents
  { state with
    townNPCs, playerFlags := flags, zoneBeach := m.zoneBeach
    candleZones := m.candleZones, sceneMetrics := some m }

def start (terrain : Terrain) (combat : OriginalCombat.State) (body : Body)
    (critters : OriginalForestClock.CritterChances) : State :=
  let h := terrain.header
  let seed := OriginalWorld.numericSeed h.seed
  let state : State := {
    clock := ⟨h.time, h.dayTime, h.moonPhase⟩
    critters, spawnRandom := Rng.seed seed, timeRandom := UnifiedRandom.seed seed
    slimeRainTime := h.slimeRainTime
    fairyLog := scanLogs terrain }
  state.scanScene terrain body combat

private def tileSolid : Array Bool := Array.ofFn (n := 754) fun id =>
  id.val != 379 && (OriginalTileRules.collision id.val.toUInt16).solid

private def tileSolidTop : Array Bool := Array.ofFn (n := 754) fun id =>
  (OriginalTileRules.collision id.val.toUInt16).solidTop

private def wallHouse : Array Bool := Array.ofFn (n := OriginalWallWork.Tables.wallCount) fun id =>
  OriginalWallWork.Tables.wallHouse id.val.toUInt16

private def inheritBelow : Array Bool :=
  ((Array.replicate 754 false).set! 421 true).set! 422 true

private def desertWalls : Array Bool := Array.ofFn (n := OriginalWallWork.Tables.wallCount) fun id =>
  id.val == 187 || (216 ≤ id.val && id.val ≤ 223)

private def spawnTile (terrain : Terrain) (x y : Int) : Option OriginalForestSpawn.Tile := do
  if x < 0 || y < 0 then none else
  let tile ← terrain.tile? x.toNat y.toNat
  let liquidType := match tile.liquid.map (·.kind) with
    | some .lava => 1
    | some .honey => 2
    | some .shimmer => 3
    | _ => 0
  return { type := (tile.id.getD 0).toNat, active := tile.id.isSome, inActive := tile.actuated
           liquid := (tile.liquid.map (·.amount.toNat)).getD 0, liquidType, wall := tile.wall.toNat }

/-- Month and day of a local `DateTime` given as .NET ticks (proleptic Gregorian, H. Hinnant). -/
def civilDate (ticks : Int) : Nat × Nat :=
  let z := ticks / 864000000000 - 719162 + 719468
  let era := (if z ≥ 0 then z else z - 146096) / 146097
  let doe := z - era * 146097
  let yoe := (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365
  let doy := doe - (365 * yoe + yoe / 4 - yoe / 100)
  let mp := (5 * doy + 2) / 153
  let day := doy - (153 * mp + 2) / 5 + 1
  let month := if mp < 10 then mp + 3 else mp - 9
  (month.toNat, day.toNat)

/-- `Main.checkHalloween` / `checkXMas` for a local `DateTime.Now` given as .NET ticks
(IL `.lake/forest-desktop-integration/death-runtime/il/Main.{isHalloweenDateNow,checkHalloween,checkXMas}.il`):
Halloween from 10 October through 1 November, Christmas from 15 to 31 December, or forced by the world
flags `LoadWorldFlags` read. -/
def seasonAt (ticks : Int) (header : OriginalWorld.Header) : Bool × Bool :=
  -- days since 0001-01-01, then the proleptic Gregorian civil date (days from 1970-01-01, H. Hinnant)
  let z := ticks / 864000000000 - 719162 + 719468
  let era := (if z ≥ 0 then z else z - 146096) / 146097
  let doe := z - era * 146097
  let yoe := (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365
  let doy := doe - (365 * yoe + yoe / 4 - yoe / 100)
  let mp := (5 * doy + 2) / 153
  let day := doy - (153 * mp + 2) / 5 + 1
  let month := if mp < 10 then mp + 3 else mp - 9
  let halloweenDate := (day ≥ 10 && month == 10) || (day ≤ 1 && month == 11)
  let xMasDate := day ≥ 15 && month == 12
  (halloweenDate || header.forceHalloweenForToday || header.forceHalloweenForever,
   xMasDate || header.forceXMasForToday || header.forceXMasForever)

private def World.ofTerrain (state : State) (terrain : Terrain)
    (combat : OriginalCombat.State) (statLifeMax : Option Int := none) : OriginalForestSpawn.World :=
  let h := terrain.header
  let flags := [
    ("bloodMoon", h.bloodMoon), ("downedGoblins", h.downedGoblins),
    ("drunkWorld", h.drunkWorld), ("eclipse", h.eclipse), ("getGoodWorld", h.forTheWorthy),
    ("dontStarveWorld", h.dontStarveWorld), ("hardMode", h.hardMode), ("infectedSeed", h.infectedSeed),
    ("skyblock", h.skyblock), ("raining", h.raining), ("remixWorld", h.remixWorld),
    ("slimeRain", state.slimeRainTime > 0), ("tenthAnniversaryWorld", h.tenthAnniversary),
    ("zenithWorld", h.zenithWorld), ("invasionType!=0", h.invasionType != 0),
    ("gameMode!=Classic", h.gameMode != 0) ]
  { tile := spawnTile terrain, maxTilesX := h.width, maxTilesY := h.height,
    worldSurface := h.surface, rockLayer := h.rockLayer, underworldLayer := (h.height : Int) - 200
    spawnTileX := h.spawnX, sWidth := 1920, sHeight := 1200
    dayTime := state.clock.dayTime, time := state.clock.time,
    windSpeedTarget := (state.weather.map (·.dry.windTarget)).getD h.windSpeedTarget
    windyDay := state.weather.any (·.windyDay)
    cloudCount := (state.weather.map (·.dry.clouds)).getD h.cloudCount
    cloudBackground := (state.weather.map (·.dry.cloudBackground.active)).getD state.loadedCloudBackground
    starfallBoost := state.starfallBoost
    oceanDistance := 250, beachDistance := 380, savedAngler := h.savedAngler
    savedMechanic := h.savedMechanic || combat.mechanicRescued
    downedSkeletron := h.downedSkeletron || combat.skeletronDefeated
    unlockedSlimeOldSpawn := h.unlockedSlimeOldSpawn
    stinkBugChance := state.critters.stinkBugChance, butterflyChance := state.critters.butterflyChance
    fireFlyFriendly := state.critters.fireFlyFriendly, fireFlyMultiple := state.critters.fireFlyMultiple
    goldCritterChance := OriginalForestClock.goldCritterChance, fairyLog := state.fairyLog
    readyToFindBartender := false, isThereAWorldSurface := true, expertMode := false
    activeNPCTypes := (combat.actors.filter (·.active)).toList.map (·.typeId)
    nearSpikeBall := fun x y => OriginalDungeonSpikeBall.nearSpikeBall x y
      (combat.actors.filterMap (·.dungeonSpikeBall?))
    noSpawnCycle := combat.noSpawnCycle, tileSolid, tileSolidTop, wallHouse
    inheritTypeOfTileBelow := inheritBelow, desertWalls, offFlags := flags
    night := do
      let (halloween, xMas) ← state.season
      let lifeMax ← statLifeMax
      return { moonPhase := state.clock.moonPhase, fireFlyChance := state.critters.fireFlyChance
               halloween, xMas, playerStatLifeMax := lifeMax } }

def critterWorld (world : OriginalGreenSlime.World) (header : OriginalWorld.Header) :
    OriginalForestCritter.World :=
  { grid := world.grid, worldSurface := world.worldSurface, bottomWorld := (header.height * 16).toFloat32
    dayTime := world.dayTime, raining := header.raining, eclipse := header.eclipse,
    slimeRain := header.slimeRainTime > 0, expertMode := header.gameMode == 1,
    masterMode := header.gameMode == 2, frameHeight := 40 }

private def State.applySpawns (state : State) (combat : OriginalCombat.State)
    (world : OriginalGreenSlime.World) (header : OriginalWorld.Header) (spawns : List (Int × Int × Int)) :
    State × OriginalCombat.State := Id.run do
  let mut combat := combat
  for (id, x, y) in spawns do
    let some slot := combat.firstSpawnSlot | continue
    match id with
    | -3 | 1 | -7 | -8 | -9 =>
      combat := combat.setActor slot (.greenSlime (OriginalGreenSlime.spawn world x y (netId := id)))
    | 32 =>
      if let some enemy := OriginalDarkCaster.spawn id x y then
        combat := combat.setActor slot (.darkCaster enemy)
    | 71 => combat := combat.setActor slot (.dungeonSlime (OriginalDungeonSlime.spawn x y))
    | 70 => combat := combat.setActor slot (.dungeonSpikeBall (OriginalDungeonSpikeBall.spawn x y))
    | 34 =>
      if let some enemy := OriginalCursedSkull.spawn id x y then
        combat := combat.setActor slot (.cursedSkull enemy)
    | 46 => combat := combat.setActor slot (.forestBunny (OriginalForestCritter.spawn (critterWorld world header) slot x y))
    | 359 => combat := combat.setActor slot (.forestSnail (OriginalForestSnail.spawn (critterWorld world header) slot x y))
    | 68 => combat := combat.setActor slot (.skeletronPart (OriginalSkeletron.spawnGuardian slot x y world.activeTime.toNat))
    | 123 => combat := combat.setActor slot (.boundMechanic (OriginalDungeonMechanic.spawn world x y))
    | 685 => combat := combat.setActor slot (.oldShakingChest (OriginalOldSlime.spawn x y))
    -- Base Zombie / Demon Eye only; variants (other net IDs) stop below.
    | 3 | 2 =>
      if let some enemy := OriginalNightEnemies.spawn world.grid id x y then
        combat := combat.setActor slot (.nightEnemy enemy)
    | _ =>
      if let some enemy := OriginalAngryBones.spawn id x y then
        combat := combat.setActor slot (.angryBones enemy)
      else if let some kind := OriginalForestBird.Kind.ofTypeId id then
        combat := combat.setActor slot (.forestBird (OriginalForestBird.spawn world kind x y))
      else
        return ({ state with stopped := state.stopped.or (some s!"NPC {id} at ({x},{y}) has no opening update") }, combat)
  return (state, combat)

def State.trackAfk (state : State) (body : Body) (dead : Bool) (itemAnimation : Nat)
    (input : Controls) : State :=
  let afkCounter := if !dead && body.isConsideredStandingStill && itemAnimation == 0 &&
    !(input.left || input.right || input.jump || input.down) then state.afkCounter + 1
    else if dead then state.afkCounter else 0
  { state with afkCounter }

def State.spawn (state : State) (terrain : Terrain) (world : OriginalGreenSlime.World)
    (body : Body) (dead : Bool) (heldItem : UInt16)
    (combat : OriginalCombat.State) (luck : Float32 := 0) (statLifeMax : Option Int := none) :
    State × OriginalCombat.State :=
  let previous := combat
  let combat := { combat with noSpawnCycle := false }
  let state := { state with
    tick := state.tick + 1, lastSpawn := none
    stopped := state.stopped.or (combat.npcBoundary.map fun (slot, why) => s!"NPC update at slot {slot}: {why}") }
  let player : OriginalForestSpawn.Player := {
    whoAmI := 0, active := true, dead, position := (body.position.x, body.position.y)
    width := body.width, height := body.height, nearbyActiveNPCs := combat.nearbyActiveNPCs
    townNPCs := state.townNPCs, heldItem := heldItem.toNat, afkCounter := state.afkCounter, luck
    candleZones := state.candleZones
    offFlags := state.playerFlags }
  let (result, trace) := OriginalForestSpawn.attempt (World.ofTerrain state terrain previous statLifeMax) player state.spawnRandom
  let state := { state with spawnRandom := trace.rng }
  match result with
  | .error why => ({ state with stopped := state.stopped.or (some (reprStr why)) }, combat)
  | .ok outcome =>
    let state := { state with lastSpawn := some outcome }
    match outcome with
    | .spawned spawns => state.applySpawns combat world terrain.header spawns
    | _ => (state, combat)

def State.advanceTime (state : State) (header : OriginalWorld.Header)
    (lifeMax travelTownCount : Nat) : State :=
  let (clock, transition) := OriginalForestClock.advance state.clock
  -- UpdateTime_SpawnTownNPCs runs on the daytime branch, including the tick
  -- that starts night. The supported opening uses a world update rate of one.
  let townSpawnCheckTicks := match transition with
    | .dawn => 0
    | .dusk => 1
    | .none => state.townSpawnCheckTicks + (if state.clock.dayTime then 1 else 0)
  let checkTownSpawns := townSpawnCheckTicks == 7200
  let state := { state with
    townSpawnCheckTicks := if checkTownSpawns then 0 else townSpawnCheckTicks
    ranTownCensus := false
    -- `UpdateTime_StartDay` calls `checkHalloween` / `checkXMas` again with the date of this update
    season := if transition == OriginalForestClock.Transition.dawn then none else state.season }
  if state.timeBoundary.isSome then { state with clock }
  else
    let windCurrent := (state.weather.map (·.dry.windCurrent)).getD header.windSpeedTarget
    let input : OriginalForestClock.DryTimeInputs := { lifeMax, windCurrent, slimeRainTime := state.slimeRainTime, travelTownCount }
    let advance := if header.raining then .error .weather
      else OriginalForestClock.advanceForestTime header state.clock input state.timeRandom
    match advance with
    | .ok step =>
      -- The census rolls for Party Girl even when the population is below 20.
      let timeRandom := if checkTownSpawns then (step.random.next 0 40).2 else step.random
      { state with
        clock := step.clock, slimeRainTime := step.slimeRainTime, timeRandom
        ranTownCensus := checkTownSpawns
        critters := step.duskCritters.getD state.critters
        starfallBoost := step.starfallBoost.getD state.starfallBoost
        anglerQuest := step.anglerQuest.or state.anglerQuest }
    | .error why =>
      { state with
        clock, timeBoundary := some why
        stopped := state.stopped.or (some s!"UpdateTime: {reprStr why}") }

end Lean4Terria.OriginalForest
