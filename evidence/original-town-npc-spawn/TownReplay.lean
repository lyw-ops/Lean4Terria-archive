import Lean.Data.Json
import Std.Data.HashMap
import Std.Data.HashSet
import Lean4Terria.OriginalTownNpcSpawn
import Lean4Terria.OriginalBestiaryProgress
open Lean Lean4Terria Lean4Terria.OriginalTownNpcSpawn

/-! Replays the native captures of `TownProbe.cs` against `OriginalTownNpcSpawn`.
usage: townreplay SURVEY_NATIVE SCENARIOS NATIVE [SCENARIOS NATIVE ...] -/

private def arr (j : Json) : Array Json := j.getArr?.toOption.getD #[]
private def int (j : Json) : Int := j.getInt?.toOption.getD 0
private def isT (j : Json) : Bool := j.getBool?.toOption.getD false
private def fld := Json.getObjValD
private def toFloat (j : Json) : Float :=
  match j with
  | .num n => let f := Float.ofScientific n.mantissa.natAbs true n.exponent; if n.mantissa < 0 then -f else f
  | _ => 0
private def f32 (j : Json) : Float32 := Float32.ofBits (int j).toNat.toUInt32
private def flag (o : Json) (name : String) : Bool := isT (fld o name)

private def rngHash (rng : UnifiedRandom) : UInt64 := Id.run do
  let (table, index) := rng.state
  let mut h : UInt64 := 14695981039346656037
  let mix (h : UInt64) (v : UInt32) : UInt64 := Id.run do
    let mut h := h
    for k in [:4] do
      h := (h ^^^ ((v >>> (8 * k.toUInt32)) &&& 255).toUInt64) * 1099511628211
    return h
  for v in table do h := mix h v.toUInt32
  h := mix h index.toUInt32
  return h

private structure Count where
  checks : Nat := 0
  births : Nat := 0
  moves : Nat := 0
  codes : Std.HashMap Int Nat := {}
private abbrev M := StateT Count (ExceptT String IO)
private def check (what : String) (ok : Bool) (detail : Unit → String := fun _ => "") : M Unit := do
  modify fun c => { c with checks := c.checks + 1 }
  unless ok do throw s!"{what}: {detail ()}"
private def load (path : String) : M Json := do
  match Json.parse (← IO.FS.readFile path) with | .ok d => pure d | .error e => throw s!"{path}: {e}"

private def mask (n : Nat) (ids : Array Json) : Array Bool :=
  ids.foldl (init := Array.replicate n false) fun a j => let i := int j; if 0 ≤ i && i < n then a.set! i.toNat true else a

/-- Static tables read natively by the survey capture. -/
private structure Survey where
  isTownPet : Array Bool
  searchReverse : Array Bool
  cannotSlot0 : Array Bool
  ammoBullet : Std.HashSet Int
  useAmmoBullet : Std.HashSet Int
  bombs : Std.HashSet Int
  dyes : Std.HashMap Int Nat
  maxWorldViewSize : Int × Int

private def survey (j : Json) : Survey :=
  let l := fld j "log"
  let set (k : String) : Std.HashSet Int := (arr (fld l k)).foldl (init := {}) fun s v => s.insert (int v)
  let mv := arr (fld l "maxWorldViewSize")
  { isTownPet := mask 697 (arr (fld l "isTownPet")), searchReverse := mask 697 (arr (fld l "searchReverse")),
    cannotSlot0 := mask 697 (arr (fld l "cannotSlot0")), ammoBullet := set "ammoBullet", useAmmoBullet := set "useAmmoBullet",
    bombs := set "bombs",
    dyes := (arr (fld l "dyes")).foldl (init := {}) fun m v => m.insert (int (arr v)[0]!) (int (arr v)[1]!).toNat,
    maxWorldViewSize := (int mv[0]!, int mv[1]!) }

private def tables : OriginalHousing.Tables :=
  { tileSolid := OriginalHousingTables.tileSolid, tileSolidTop := OriginalHousingTables.tileSolidTop,
    wallHouse := OriginalHousingTables.wallHouse, housingWalls := OriginalHousingTables.housingWalls,
    ignoredInHouseScore := OriginalHousingTables.ignoredInHouseScore, basicChest := OriginalHousingTables.basicChest,
    countsAsChairTypes := OriginalHousingTables.countsAsChairTypes, countsAsTableTypes := OriginalHousingTables.countsAsTableTypes,
    countsAsTorchTypes := OriginalHousingTables.countsAsTorchTypes, countsAsDoorTypes := OriginalHousingTables.countsAsDoorTypes,
    tileIdCount := OriginalHousingTables.tileCount }

private def world (c : Json) (truffle : Bool) : OriginalHousing.World := Id.run do
  let w := fld c "world"
  let wd := int (fld w "W")
  let ht := int (fld w "H")
  let ground := (arr (fld c "ground")).map int
  let mut over : Std.HashMap (Int × Int) OriginalWorld.Tile := {}
  for t in arr (fld c "tiles") do
    let e := arr t
    let ty := int e[2]!
    over := over.insert (int e[0]!, int e[1]!)
      { id := if ty < 0 then none else some ty.toNat.toUInt16, frame := some (int e[3]!, int e[4]!),
        wall := (int e[5]!).toNat.toUInt16, actuated := isT e[6]! }
  let nulls : Std.HashSet (Int × Int) := (arr (fld c "nulls")).foldl (init := {}) fun s v => s.insert (int (arr v)[0]!, int (arr v)[1]!)
  let tileAt : Int → Int → Option OriginalWorld.Tile := fun x y =>
    if nulls.contains (x, y) then none else
    match over.get? (x, y) with
    | some t => some t
    | none =>
      let g := if 0 ≤ x && x < ground.size then ground[x.toNat]! else -1
      if g ≥ 0 && y ≥ g then some { id := some 0, frame := some (0, 0) } else some { frame := some (0, 0) }
  return { tileArrayWidth := wd, tileArrayHeight := ht, tileAt, maxTilesX := wd, maxTilesY := ht, lastMaxTilesY := ht,
           worldSurface := toFloat (fld w "worldSurface"), unlockedTruffleSpawn := truffle,
           mushroomTileThreshold := OriginalHousingTables.mushroomTileThreshold, maxNPCs := OriginalHousingTables.maxNPCs,
           maxRoomTiles := OriginalHousingTables.maxRoomTiles, maxRoomSize := OriginalHousingTables.maxRoomSize,
           npcSampleHousingCategory := OriginalHousingTables.housingCategory, tables }

/-- A declared player after `TownProbe.Setup`: entries naming the same slot write into the same `Player`
(position and life replaced, inventory / misc-dye entries set one by one). -/
private structure DeclPlayer where
  slot : Int
  x : Json
  y : Json
  lifeMax : Int
  inv : Std.HashMap Nat (Int × Int × Option Int) := {}
  misc : Std.HashMap Nat (Int × Option Int) := {}

private def declPlayers (c : Json) : Array DeclPlayer := Id.run do
  let mut m : Std.HashMap Int DeclPlayer := {}
  for p in arr (fld c "players") do
    let slot := int (fld p "slot")
    let mut d : DeclPlayer := (m.get? slot).getD { slot, x := fld p "x", y := fld p "y", lifeMax := 0 }
    d := { d with x := fld p "x", y := fld p "y", lifeMax := int (fld p "lifeMax") }
    for e in arr (fld p "inv") do
      let e := arr e
      d := { d with inv := d.inv.insert (int e[0]!).toNat (int e[1]!, int e[2]!, if e.size > 3 then some (int e[3]!) else none) }
    for e in arr (fld p "misc") do
      let e := arr e
      d := { d with misc := d.misc.insert (int e[0]!).toNat (int e[1]!, if e.size > 2 then some (int e[2]!) else none) }
    m := m.insert slot d
  return (m.toArray.map (·.2)).qsort (fun a b => a.slot < b.slot)

private def players (c : Json) : Array PlayerBox :=
  (declPlayers c).map fun p => { x := f32 p.x, y := f32 p.y }

private def unlockNames : Array String := #["unlockedMerchantSpawn", "unlockedNurseSpawn", "unlockedArmsDealerSpawn",
  "unlockedDyeTraderSpawn", "unlockedDemolitionistSpawn", "unlockedPartyGirlSpawn", "unlockedPrincessSpawn",
  "unlockedSlimeGreenSpawn", "unlockedTruffleSpawn"]
private def unlockValues (u : Unlocks) : Array Bool :=
  #[u.merchant, u.nurse, u.armsDealer, u.dyeTrader, u.demolitionist, u.partyGirl, u.princess, u.slimeGreen, u.truffle]

private def phaseContext (c : Json) (sv : Survey) (sim : Sim) : OriginalWorldTimePhase.Context := Id.run do
  let w := fld c "world"
  let fl := fld w "flags"
  let u := sim.st.unlocks
  let mut unlocked : Array Nat := #[]
  for (b, t) in [(u.merchant, 17), (u.nurse, 18), (u.armsDealer, 19), (u.demolitionist, 38), (u.dyeTrader, 207),
      (u.partyGirl, 208), (u.princess, 663), (u.slimeGreen, 678)] do
    if b then unlocked := unlocked.push t
  for (n, t) in [("unlockedSlimeBlueSpawn", 670), ("unlockedSlimeOldSpawn", 679), ("unlockedSlimePurpleSpawn", 680),
      ("unlockedSlimeRainbowSpawn", 681), ("unlockedSlimeRedSpawn", 682), ("unlockedSlimeYellowSpawn", 683),
      ("unlockedSlimeCopperSpawn", 684)] do
    if flag fl n then unlocked := unlocked.push t
  let item (type stack : Int) (dye : Option Int) : OriginalWorldTimePhase.Item :=
    { typeId := type, stack, ammo := if sv.ammoBullet.contains type then 97 else 0,
      useAmmo := if sv.useAmmoBullet.contains type then 97 else 0,
      dye := (dye.map Int.toNat).getD (sv.dyes.getD type 0), countsAsBomb := sv.bombs.contains type }
  let ps := (declPlayers c).map fun p => Id.run do
    let mut inv := Array.replicate 58 (item 0 0 none)
    for (k, (t, n, dye)) in p.inv.toList do
      if k < 58 then inv := inv.set! k (item t n dye)
    let mut misc := Array.replicate 5 (item 0 0 none)
    for (k, (t, dye)) in p.misc.toList do
      if k < 5 then misc := misc.set! k (item t 1 dye)
    return ({ index := p.slot.toNat, active := true, dead := false, lifeMax := p.lifeMax, lifeMax2 := p.lifeMax, defense := 0, y := f32 p.y, zoneSnow := false, townNPCs := 0, canSpawnEnemiesNear := false, inventory := inv, effectiveDyes := #[], miscDyes := misc } : OriginalWorldTimePhase.Player)
  let npcs := (List.range maxNPCs).toArray.map fun i =>
    let n := (sim.slots[i]?.getD Slot.empty).npc
    ({ index := i, typeId := n.type.toNat, active := n.active, town := n.townNPC, boss := false, homeless := n.homeless,
       aiStyle := 7, townPet := sv.isTownPet[n.type.toNat]?.getD false } : OriginalWorldTimePhase.Npc)
  let progress : OriginalWorldTimePhase.Progress := { eye := flag fl "downedBoss1", evil := flag fl "downedBoss2", skeletron := flag fl "downedBoss3", queenBee := flag fl "downedQueenBee", mechAny := flag fl "downedMechBossAny", plant := flag fl "downedPlantBoss", pirates := flag fl "downedPirates", frost := flag fl "downedFrost", savedStylist := flag fl "savedStylist", savedAngler := flag fl "savedAngler", savedGoblin := flag fl "savedGoblin", savedTaxCollector := flag fl "savedTaxCollector", savedWizard := flag fl "savedWizard", savedMech := flag fl "savedMech", savedBartender := flag fl "savedBartender", savedGolfer := flag fl "savedGolfer", unlocked, boughtCat := flag fl "boughtCat", boughtDog := flag fl "boughtDog", boughtBunny := flag fl "boughtBunny" }
  return { netMode := 0, worldUpdateRate := min (int (fld w "updateRate")) 24, worldWidth := (int (fld w "W")).toNat, worldSurface := toFloat (fld w "worldSurface"), rockLayer := toFloat (fld w "worldSurface") + 100, spawnTileY := 0, dungeonX := int (fld w "dungeonX"), dungeonY := int (fld w "dungeonY"), players := ps, npcs, progress, hardMode := flag fl "hardMode", anniversary := flag fl "tenthAnniversaryWorld", good := flag fl "getGoodWorld", remix := false, drunk := false, crimson := false, surface := true, lowTiles := false, noAltars := false, altarCount := 0, shadowOrbSmashed := false, bossesKeepSpawning := false, mechdusa := false, dd2 := false, lunarApocalypse := false, moonLordCountdown := 0, anyDanger := false, infected := flag fl "infectedSeed", vampire := flag fl "vampireSeed", forceHalloweenForever := false, forceXmasForever := false, npcTypeCount := 697 }

private def context (c : Json) (sv : Survey) (sim : Sim) : Context :=
  let w := fld c "world"
  { world := world c sim.st.unlocks.truffle, invasionType := int (fld w "invasionType"), eclipse := flag (fld w "flags") "eclipse",
    npcSpawnPeriod := int (fld w "npcSpawnPeriod"), rooms := (arr (fld c "rooms")).map fun r => let r := arr r; (int r[0]!, int r[1]!, int r[2]!),
    isTownPet := sv.isTownPet, searchSpawnSlotsInReverse := sv.searchReverse, cannotSpawnInSlot0 := sv.cannotSlot0,
    getGoodWorld := flag (fld w "flags") "getGoodWorld", players := players c }

private def roomFields (r : OriginalHousing.RoomState) : List (String × Json) :=
  [("canSpawn", toJson r.canSpawn), ("roomX1", toJson r.roomX1), ("roomX2", toJson r.roomX2), ("roomY1", toJson r.roomY1),
   ("roomY2", toJson r.roomY2), ("numRoomTiles", toJson r.numRoomTiles), ("hiScore", toJson r.hiScore), ("bestX", toJson r.bestX),
   ("bestY", toJson r.bestY), ("sharedRoomX", toJson r.sharedRoomX), ("roomCheckFailureReason", toJson r.roomCheckFailureReason),
   ("roomChair", toJson r.roomChair), ("roomDoor", toJson r.roomDoor), ("roomTable", toJson r.roomTable), ("roomTorch", toJson r.roomTorch),
   ("roomOccupied", toJson r.roomOccupied), ("roomHasStandingSpace", toJson r.roomHasStandingSpace), ("roomEvil", toJson r.roomEvil),
   ("roomHasStinkbug", toJson r.roomHasStinkbug), ("roomHasEchoStinkbug", toJson r.roomHasEchoStinkbug)]

private def bits (i : Int) : Int := (Float32.ofInt i).toBits.toNat

/-- Compare one native snapshot with the Lean state. `pos` holds the (center x, bottom) bits of every slot. -/
private def compare (who : String) (s : Json) (sim : Sim) (phase : OriginalWorldTimePhase.State) (pos : Std.HashMap Nat (Int × Int))
    (completion : Float32) : M Unit := do
  check s!"{who} rng" (toString (rngHash sim.st.rng) == (fld s "rng").getStr?.toOption.getD "") fun _ => s!"lean {rngHash sim.st.rng} native {(fld s "rng").compress}"
  check s!"{who} checkForSpawns" (phase.checkForSpawns == int (fld s "checkForSpawns")) fun _ => s!"lean {phase.checkForSpawns} native {(fld s "checkForSpawns").compress}"
  check s!"{who} npcSpawnDelay" (sim.st.npcSpawnDelay == int (fld s "npcSpawnDelay")) fun _ => s!"lean {sim.st.npcSpawnDelay} native {(fld s "npcSpawnDelay").compress}"
  check s!"{who} prioritized" (sim.st.prioritizedTownNPCType == int (fld s "prioritized")) fun _ => s!"lean {sim.st.prioritizedTownNPCType} native {(fld s "prioritized").compress}"
  let can := (List.range sim.st.townNPCCanSpawn.size).filter (fun i => sim.st.townNPCCanSpawn[i]!) |>.toArray.map (Int.ofNat)
  check s!"{who} townNPCCanSpawn" (can == (arr (fld s "canSpawn")).map int) fun _ => s!"lean {can} native {(fld s "canSpawn").compress}"
  let room := fld s "room"
  for (k, v) in roomFields sim.st.room do
    check s!"{who} {k}" (v == fld room k) fun _ => s!"lean {v.compress} native {(fld room k).compress}"
  let unl := fld s "unlocked"
  for (n, v) in unlockNames.zip (unlockValues sim.st.unlocks) do
    check s!"{who} {n}" (v == flag unl n) fun _ => s!"lean {v}"
  let lfh := arr (fld s "lastFoundHouse")
  check s!"{who} LastFoundHouse" (sim.st.lastFoundHouse == (int lfh[0]!, int lfh[1]!)) fun _ => s!"lean {sim.st.lastFoundHouse} native {(fld s "lastFoundHouse").compress}"
  check s!"{who} alternate flag" (sim.st.currentlyTryingToUseAlternateHousingSpot == flag s "alt") fun _ => ""
  check s!"{who} tileSolid[379] restored" (flag s "solid379" == OriginalHousingTables.tileSolid[379]!) fun _ => "differs from the table"
  check s!"{who} bestiary" (completion.toBits.toNat == (int (fld s "bestiary")).toNat) fun _ => s!"lean {completion.toBits} native {(fld s "bestiary").compress}"
  -- NPC slots that are active or protected
  let mut mine : Array Json := #[]
  for i in [:maxNPCs] do
    let sl := sim.slots[i]!
    if !sl.npc.active && sl.spawnSlotProtected == 0 then continue
    let n := sl.npc
    let (cx, by_) := pos.getD i (0, 0)
    mine := mine.push (Json.arr #[toJson i, toJson n.type, toJson n.active, toJson n.homeless, toJson n.homeTileX, toJson n.homeTileY,
      toJson sl.direction, toJson sl.netUpdate, toJson n.homelessDespawn, toJson cx, toJson by_, toJson sl.spawnSlotProtected, toJson n.townNPC])
  let nat := arr (fld s "npcs")
  check s!"{who} npc count" (mine.size == nat.size) fun _ => s!"lean {mine.size} native {nat.size}"
  for (a, b) in mine.zip nat do
    check s!"{who} npc" (a == b) fun _ => s!"lean {a.compress} native {b.compress}"

private def replayCase (sv : Survey) (c : Json) (row : Json) (ci : Nat) : M Unit := do
  let name := (fld c "name").getStr?.toOption.getD s!"case {ci}"
  check s!"{name} native setup" (fld row "fail" == Json.null) fun _ => s!"native: {(fld row "fail").compress}"
  let steps := arr (fld row "steps")
  let init := fld steps[0]! "s"
  -- declared state; the SetDefaults-derived fields of the declared NPCs (townNPC, direction, netUpdate, position) are read
  -- from the native snapshot taken right after the declaration
  let w := fld c "world"
  let un := fld w "unlocked"
  let unlocks : Unlocks := { merchant := flag un "unlockedMerchantSpawn", nurse := flag un "unlockedNurseSpawn", armsDealer := flag un "unlockedArmsDealerSpawn", dyeTrader := flag un "unlockedDyeTraderSpawn", demolitionist := flag un "unlockedDemolitionistSpawn", partyGirl := flag un "unlockedPartyGirlSpawn", princess := flag un "unlockedPrincessSpawn", slimeGreen := flag un "unlockedSlimeGreenSpawn", truffle := flag un "unlockedTruffleSpawn" }
  let initNpcs : Std.HashMap Nat (Array Json) := (arr (fld init "npcs")).foldl (init := {}) fun m e => m.insert (int (arr e)[0]!).toNat (arr e)
  let mut slots := Array.replicate maxNPCs Slot.empty
  let mut pos : Std.HashMap Nat (Int × Int) := {}
  for e in arr (fld c "npcs") do
    let e := arr e
    let k := (int e[0]!).toNat
    let n := initNpcs.getD k #[]
    let type := int e[1]!
    slots := slots.set! k { npc := { active := isT e[2]!, type, townNPC := n.size > 12 && isT n[12]!, homeless := isT e[3]!, homelessDespawn := false, homeTileX := int e[4]!, homeTileY := int e[5]!, housingCategory := (OriginalHousingTables.housingCategory type).getD 0 }, lookForHomeTimeout := int e[6]!, direction := if n.size > 6 then int n[6]! else 0, netUpdate := n.size > 7 && isT n[7]! }
    if n.size > 10 then pos := pos.insert k (int n[9]!, int n[10]!)
  for e in arr (fld c "protected") do
    let e := arr e
    slots := slots.modify (int e[0]!).toNat fun sl => { sl with spawnSlotProtected := int e[1]! }
  let st := fld c "statics"
  let mut can := Array.replicate 697 false
  for v in arr (fld st "canSpawn") do can := can.set! (int v).toNat true
  let room0 := OriginalHousing.RoomState.afterCctor OriginalHousingTables.tileCount
  let statics : Statics := { room := { room0 with canSpawn := flag st "canSpawnStatic" }, townNPCCanSpawn := can, prioritizedTownNPCType := int (fld st "prioritized"), npcSpawnDelay := int (fld st "npcSpawnDelay"), unlocks, rng := UnifiedRandom.seed (int (fld c "seed")) }
  let mut sim : Sim := { st := statics, slots }
  let fl := fld w "flags"
  let mut phase : OriginalWorldTimePhase.State := { world := { clock := { time := 0, dayTime := true, moonPhase := 0 }, rain := {}, slime := {}, sandstorm := {}, random := statics.rng }, critters := { fireFlyChance := 0, fireFlyFriendly := 0, fireFlyMultiple := 0, stinkBugChance := 0, butterflyChance := 0 }, checkForSpawns := int (fld st "checkForSpawns"), xmas := flag fl "xMas", party := { genuine := flag fl "genuineParty" } }
  let completion := (OriginalBestiaryProgress.progressReport {} 0).percent
  compare s!"{name} init" init sim phase pos completion
  let ops := arr (fld c "ops")
  for i in [1:steps.size] do
    let step := steps[i]!
    let op := arr ops[i - 1]!
    let kind := (op[0]!).getStr?.toOption.getD ""
    let who := s!"{name} step {i} {kind}"
    check s!"{who} native" (fld step "fail" == Json.null) fun _ => s!"native: {(fld step "fail").compress}"
    let ctx := context c sv sim
    let before := sim.births.size
    let mut ret : Option Int := none
    match kind with
    | "census" =>
      let r := (runCensus ctx phase (phaseContext c sv sim) { bestiaryCompletion := completion, dungeonX := int (fld w "dungeonX"), dungeonY := int (fld w "dungeonY") }).run sim
      match r with
      | .ok (ph, s) => phase := ph; sim := s
      | .error e => throw s!"{who}: lean error {e}"
    | "try" =>
      match (trySpawningTownNPC ctx (int op[1]!) (int op[2]!)).run sim with
      | .ok (_, s) => sim := s
      | .error e => throw s!"{who}: lean error {e}"
    | "spawn" =>
      match (spawnTownNPC ctx (int op[1]!) (int op[2]!) (isT op[3]!)).run sim with
      | .ok (r, s) => sim := s; ret := some r
      | .error e => throw s!"{who}: lean error {e}"
    | "setDelay" => sim := { sim with st := { sim.st with npcSpawnDelay := int op[1]! } }
    | "prio" =>
      match updatePrioritizedTownNPC.run sim with
      | .ok (_, s) => sim := s
      | .error e => throw s!"{who}: lean error {e}"
    | "houses" =>
      match (checkForHousesNearAPlayer ctx { gameUpdateCount := (int op[1]!).toNat, activePlayersCount := int op[2]!, maxWorldViewSize := sv.maxWorldViewSize }).run sim with
      | .ok (r, s) => sim := s; if let some (_, _, code) := r then ret := some code
      | .error e => throw s!"{who}: lean error {e}"
    | other => throw s!"{who}: unknown op {other}"
    for b in sim.births.extract before sim.births.size do
      pos := pos.insert b.slot (bits b.x, bits b.y)
      modify fun c => { c with births := c.births + 1 }
    if kind == "spawn" then
      check s!"{who} result" (ret == some (int (fld step "ret"))) fun _ => s!"lean {ret} native {(fld step "ret").compress}"
    if let some r := ret then modify fun c => { c with codes := c.codes.insert r (c.codes.getD r 0 + 1) }
    compare who (fld step "s") sim phase pos completion

def main (args : List String) : IO UInt32 := do
  match args with
  | surveyPath :: rest =>
    let run : M Unit := do
      let sv := survey (← load surveyPath)
      let mut pairs := rest
      while pairs.length ≥ 2 do
        let scen ← load pairs[0]!
        let nat ← load pairs[1]!
        let rows := arr (fld nat "rows")
        let cases := arr (fld scen "cases")
        check s!"{pairs[0]!} row count" (rows.size == cases.size) fun _ => s!"{rows.size} rows for {cases.size} cases"
        for i in [:cases.size] do
          replayCase sv cases[i]! rows[i]! i
        pairs := pairs.drop 2
    match ← (run.run {}).run with
    | .ok ((), c) =>
      let codes := c.codes.toList.map (fun (k, v) => s!"{k}:{v}") |> String.intercalate " "
      IO.println s!"{c.checks} comparisons, all equal; births {c.births}; SpawnTownNPC results seen [{codes}]"
      return 0
    | .error e => IO.println s!"FIRST DIFFERENCE: {e}"; return 1
  | _ => IO.eprintln "usage: townreplay SURVEY SCENARIOS NATIVE [SCENARIOS NATIVE ...]"; return 2
