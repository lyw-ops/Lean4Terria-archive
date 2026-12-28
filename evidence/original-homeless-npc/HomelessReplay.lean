import Lean.Data.Json
import Std.Data.HashSet
import Lean4Terria.OriginalHomelessNpc
import Lean4Terria.OriginalTownNpcSpawn
open Lean Lean4Terria Lean4Terria.OriginalTravelMerchant Lean4Terria.OriginalHomelessNpc

/-! Replay of the native captures against `OriginalHomelessNpc`. usage: homelessreplay SURVEY SPAWN SPAWN_N SPAWN2 SPAWN2_N UNSPAWN UNSPAWN_N SPAWN3 SPAWN3_N SPAWN4 SPAWN4_N SPAWN5 SPAWN5_N -/

private def arr (j : Json) : Array Json := j.getArr?.toOption.getD #[]
private def int (j : Json) : Int := j.getInt?.toOption.getD 0
private def isT (j : Json) : Bool := j.getBool?.toOption.getD false
private def fld := Json.getObjValD
private def toFloat (j : Json) : Float :=
  match j with
  | .num n => let f := Float.ofScientific n.mantissa.natAbs true n.exponent; if n.mantissa < 0 then -f else f
  | _ => 0
private def f32 (j : Json) : Float32 := Float32.ofBits (int j).toNat.toUInt32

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
private abbrev M := StateT Count (ExceptT String IO)
private def check (what : String) (ok : Bool) (detail : Unit → String := fun _ => "") : M Unit := do
  modify fun c => { c with checks := c.checks + 1 }
  unless ok do throw s!"{what}: {detail ()}"
private def load (path : String) : M Json := do
  match Json.parse (← IO.FS.readFile path) with | .ok d => pure d | .error e => throw s!"{path}: {e}"

private def decode (c : Json) : HWorld × Array HNpc × Array PlayerBox × TileMap := Id.run do
  let w := fld c "world"
  let world : HWorld := {
    eclipse := isT (fld w "eclipse"), dayTime := isT (fld w "dayTime"), invasionType := int (fld w "invasionType"),
    invasionDelay := int (fld w "invasionDelay"), invasionSize := int (fld w "invasionSize"),
    worldSurface := toFloat (fld w "worldSurface"), maxTilesX := int (fld w "maxTilesX"), maxTilesY := int (fld w "maxTilesY"),
    getGoodWorld := isT (fld w "getGoodWorld"), prioritizedTownNPCType := (int (fld w "prioritized")).toNat,
    homelessSpawnTimeout := int (fld w "timeout") }
  let npcs := (arr (fld c "npcs")).map fun e =>
    let cells := arr e
    { type := (int cells[0]!).toNat, active := isT cells[1]!, townNPC := isT cells[9]!, homeless := isT cells[2]!,
      homelessDespawn := cells.size > 10 && isT cells[10]!, homeX := int cells[3]!, homeY := int cells[4]!,
      cx := f32 cells[5]!, cy := f32 cells[6]! : HNpc }
  let players := (arr (fld c "players")).map fun e =>
    let cells := arr e
    { active := true, x := f32 cells[1]!, y := f32 cells[2]!, width := int cells[3]!, height := int cells[4]!,
      luck := f32 cells[5]! : PlayerBox }
  let win := arr (fld c "window")
  let mut overrides : Std.HashMap (Int × Int) Tile := {}
  let ground := arr (fld c "ground")
  for xi in [:ground.size] do
    let g := int ground[xi]!
    if g ≥ 0 then
      for y in [:12] do
        overrides := overrides.insert (xi, g + y) { type := 0, active := true }
  let mut nulls : Std.HashSet (Int × Int) := {}
  for t in arr (fld c "tiles") do
    let cells := arr t
    if int cells[2]! < 0 then nulls := nulls.insert (int cells[0]!, int cells[1]!)
    else
      overrides := overrides.insert (int cells[0]!, int cells[1]!) {
        type := (int cells[2]!).toNat, active := isT cells[3]!, inactive := isT cells[4]!, liquid := (int cells[5]!).toNat,
        halfBrick := isT cells[6]!, slope := (int cells[7]!).toNat }
  for t in arr (fld c "house") do
    let cells := arr t
    let ty := int cells[2]!
    overrides := overrides.insert (int cells[0]!, int cells[1]!)
      { type := if ty < 0 then 0 else ty.toNat, active := ty ≥ 0, inactive := isT cells[6]! }
  let tiles : TileMap := { window := (int win[0]!, int win[1]!, int win[2]!, int win[3]!), overrides, nulls }
  return (world, npcs, players, tiles)


/-! ### The housing view of a declared world (as `TownReplay.world`) and the survey tables -/

private def mask (n : Nat) (ids : Array Json) : Array Bool :=
  ids.foldl (init := Array.replicate n false) fun a j => let i := int j; if 0 ≤ i && i < n then a.set! i.toNat true else a

private structure Survey where
  isTownPet : Array Bool
  searchReverse : Array Bool
  cannotSlot0 : Array Bool

private def survey (j : Json) : Survey :=
  let l := fld j "log"
  { isTownPet := mask 697 (arr (fld l "isTownPet")), searchReverse := mask 697 (arr (fld l "searchReverse")),
    cannotSlot0 := mask 697 (arr (fld l "cannotSlot0")) }

private def tables : OriginalHousing.Tables :=
  { tileSolid := OriginalHousingTables.tileSolid, tileSolidTop := OriginalHousingTables.tileSolidTop,
    wallHouse := OriginalHousingTables.wallHouse, housingWalls := OriginalHousingTables.housingWalls,
    ignoredInHouseScore := OriginalHousingTables.ignoredInHouseScore, basicChest := OriginalHousingTables.basicChest,
    countsAsChairTypes := OriginalHousingTables.countsAsChairTypes, countsAsTableTypes := OriginalHousingTables.countsAsTableTypes,
    countsAsTorchTypes := OriginalHousingTables.countsAsTorchTypes, countsAsDoorTypes := OriginalHousingTables.countsAsDoorTypes,
    tileIdCount := OriginalHousingTables.tileCount }

/-- Tiles as the probe builds them: air everywhere in the window, solid ground from `ground[x]` down (`thick` rows), the
`tiles` list (type < 0: no `Tile` object), then the `house` list. Outside the window: no `Tile` object. -/
private def housingWorld (c : Json) : OriginalHousing.World := Id.run do
  let w := fld c "world"
  let wd := int (fld w "maxTilesX")
  let ht := int (fld w "maxTilesY")
  let win := arr (fld c "window")
  let (wx0, wx1, wy0, wy1) := (int win[0]!, int win[1]!, int win[2]!, int win[3]!)
  let ground := (arr (fld c "ground")).map int
  let thick := match fld c "thick" with | .null => 12 | j => int j
  let mut over : Std.HashMap (Int × Int) OriginalWorld.Tile := {}
  let mut nulls : Std.HashSet (Int × Int) := {}
  for t in arr (fld c "tiles") do
    let e := arr t
    if int e[2]! < 0 then nulls := nulls.insert (int e[0]!, int e[1]!)
    else
      over := over.insert (int e[0]!, int e[1]!)
        { id := if isT e[3]! then some (int e[2]!).toNat.toUInt16 else none, frame := some (0, 0), actuated := isT e[4]! }
  for t in arr (fld c "house") do
    let e := arr t
    let ty := int e[2]!
    over := over.insert (int e[0]!, int e[1]!)
      { id := if ty < 0 then none else some ty.toNat.toUInt16, frame := some (int e[3]!, int e[4]!),
        wall := (int e[5]!).toNat.toUInt16, actuated := isT e[6]! }
  let tileAt : Int → Int → Option OriginalWorld.Tile := fun x y =>
    if nulls.contains (x, y) then none else
    match over.get? (x, y) with
    | some t => some t
    | none =>
      if x < wx0 || x > wx1 || y < wy0 || y > wy1 || x < 0 || y < 0 || x ≥ wd || y ≥ ht then none else
      let g := if 0 ≤ x && x < ground.size then ground[x.toNat]! else -1
      if g ≥ 0 && y ≥ g && y < g + thick then some { id := some 0, frame := some (0, 0) } else some { frame := some (0, 0) }
  return { tileArrayWidth := wd, tileArrayHeight := ht, maxTilesX := wd, maxTilesY := ht, lastMaxTilesY := ht, tileAt,
           worldSurface := toFloat (fld w "worldSurface"), unlockedTruffleSpawn := false,
           mushroomTileThreshold := OriginalHousingTables.mushroomTileThreshold, maxNPCs := OriginalHousingTables.maxNPCs,
           maxRoomTiles := OriginalHousingTables.maxRoomTiles, maxRoomSize := OriginalHousingTables.maxRoomSize,
           npcSampleHousingCategory := OriginalHousingTables.housingCategory, tables }

private def roomFields (r : OriginalHousing.RoomState) : List (String × Json) :=
  [("canSpawn", toJson r.canSpawn), ("roomX1", toJson r.roomX1), ("roomX2", toJson r.roomX2), ("roomY1", toJson r.roomY1),
   ("roomY2", toJson r.roomY2), ("numRoomTiles", toJson r.numRoomTiles), ("hiScore", toJson r.hiScore), ("bestX", toJson r.bestX),
   ("bestY", toJson r.bestY), ("sharedRoomX", toJson r.sharedRoomX), ("roomCheckFailureReason", toJson r.roomCheckFailureReason),
   ("roomChair", toJson r.roomChair), ("roomDoor", toJson r.roomDoor), ("roomTable", toJson r.roomTable), ("roomTorch", toJson r.roomTorch),
   ("roomOccupied", toJson r.roomOccupied), ("roomHasStandingSpace", toJson r.roomHasStandingSpace), ("roomEvil", toJson r.roomEvil),
   ("roomHasStinkbug", toJson r.roomHasStinkbug), ("roomHasEchoStinkbug", toJson r.roomHasEchoStinkbug)]

private def bitsOf (i : Int) : Int := (Float32.ofInt i).toBits.toNat

/-- `WorldGen.SpawnTownNPC(LastFoundHouse, true)` by `OriginalTownNpcSpawn.spawnTownNPC` on the declared world; the result code,
the simulation afterwards. -/
private def townCall (sv : Survey) (c : Json) (world : HWorld) (npcs : Array HNpc) (players : Array PlayerBox) (house : OriginalHousing.World)
    (hx hy : Int) : Except String (Int × OriginalTownNpcSpawn.Sim × OriginalTownNpcSpawn.Context) := do
  let slots0 := Array.replicate OriginalHousingTables.maxNPCs.toNat OriginalTownNpcSpawn.Slot.empty
  let mut slots := slots0
  let mut rooms : Array (Int × Int × Int) := #[]
  let decl := arr (fld c "npcs")
  for i in [:npcs.size] do
    let n := npcs[i]!
    let npc : OriginalHousing.Npc :=
      { active := n.active, type := n.type, townNPC := n.townNPC, homeless := n.homeless,
        homelessDespawn := n.homelessDespawn, homeTileX := n.homeX, homeTileY := n.homeY,
        housingCategory := (OriginalHousingTables.housingCategory n.type).getD 0 }
    slots := slots.set! i { npc }
    let cells := arr decl[i]!
    if int cells[7]! ≥ 0 then rooms := rooms.push (n.type, int cells[7]!, int cells[8]!)
  let mut can := Array.replicate 697 false
  for v in arr (fld c "canSpawn") do can := can.set! (int v).toNat true
  let statics : OriginalTownNpcSpawn.Statics :=
    { room := OriginalHousing.RoomState.afterCctor OriginalHousingTables.tileCount, townNPCCanSpawn := can,
      prioritizedTownNPCType := world.prioritizedTownNPCType, lastFoundHouse := (hx, hy),
      rng := UnifiedRandom.seed (int (fld c "seed")) }
  let ctx : OriginalTownNpcSpawn.Context :=
    { world := house, invasionType := world.invasionType, eclipse := world.eclipse, rooms,
      isTownPet := sv.isTownPet, searchSpawnSlotsInReverse := sv.searchReverse, cannotSpawnInSlot0 := sv.cannotSlot0,
      getGoodWorld := world.getGoodWorld,
      players := players.map fun p => { x := p.x, y := p.y, width := p.width, height := p.height } }
  let (code, sim) ← (OriginalTownNpcSpawn.spawnTownNPC ctx hx hy true).run { st := statics, slots }
  return (code, sim, ctx)

private def spawnReplay (sv : Survey) (label scen native : String) : M Unit := do
  let sc ← load scen
  let nat ← load native
  let rows := arr (fld nat "rows")
  let cases := arr (fld sc "cases")
  check s!"{label} row count" (rows.size == cases.size) fun _ => s!"{rows.size} rows for {cases.size} cases"
  let mut i := 0
  let mut births := 0
  let mut spawned := 0
  let mut homed := 0
  let mut refusals := 0
  for c in cases do
    let (world, npcs, players, tiles) := decode c
    let house := housingWorld c
    let wj := fld c "world"
    let seed := UnifiedRandom.seed (int (fld c "seed"))
    let n := rows[i]!
    let who := s!"{label} case {i}"
    let nativeFail := (fld n "failure").getStr?.toOption
    -- a native NullReferenceException inside the room check (a flood reaching a tile without a `Tile` object) must be a Lean refusal
    let mut townSpawn : TownSpawn := .notSpawned
    let mut room := OriginalHousing.RoomState.afterCctor OriginalHousingTables.tileCount
    let mut slotFn : Nat → Except String Nat := fun _ => .error "no SpawnTownNPC call"
    let mut arrival : Option (OriginalTownNpcSpawn.Birth × OriginalTownNpcSpawn.Slot) := none
    if gatesOpen world npcs then
      match townCall sv c world npcs players house (int (fld wj "houseX")) (int (fld wj "houseY")) with
      | .error e =>
        match nativeFail with
        | some f =>
          check s!"{who} both refuse (native null tile in the room check, Lean: {e})" (f.startsWith "NullReferenceException" && e.contains "null") fun _ => s!"native {f}"
          refusals := refusals + 1
          i := i + 1
          continue
        | none => throw s!"{who}: SpawnTownNPC (Lean): {e}"
      | .ok (code, sim, ctx) =>
        room := sim.st.room
        slotFn := fun type => match (OriginalTownNpcSpawn.getAvailableNPCSlot ctx type 1).run sim with
          | .ok (i, _) => if i < 0 then .error "NewNPC: no free slot" else .ok i.toNat
          | .error e => .error e
        if code == 1 then
          townSpawn := .spawned sim.st.rng
          match sim.births.back? with
          | some b => arrival := some (b, sim.slots[b.slot]!)
          | none => throw s!"{who}: SpawnTownNPC returned 1 without a birth"
        else
          check s!"{who} SpawnTownNPC result {code} (only 0 and 1 are inside the module)" (code == 0) fun _ => s!"code {code}; case {c.compress.take 300}"
          check s!"{who} SpawnTownNPC drew nothing" (sim.births.isEmpty && rngHash sim.st.rng == rngHash seed) fun _ => "a refusing SpawnTownNPC touched the stream"
    let (r, room') ← match spawnHomelessNPCHoused world npcs players tiles townSpawn seed house room slotFn with
      | .ok v =>
        check s!"{who} native" nativeFail.isNone fun _ => s!"native failed, Lean did not: {nativeFail}"
        pure v
      | .error e =>
        match nativeFail with
        | some f =>
          check s!"{who} both refuse (native null tile in the room check, Lean: {e})" (f.startsWith "NullReferenceException" && e.contains "null") fun _ => s!"native {f}"
          refusals := refusals + 1
          i := i + 1
          continue
        | none => throw s!"{who}: {e}"
    let natBirth := fld n "birth"
    check s!"{who} timeout" (r.timeout == int (fld n "timeout")) fun _ => s!"{r.timeout} vs {(fld n "timeout").compress}; case {c.compress.take 300}"
    for (k, v) in roomFields room' do
      check s!"{who} room {k}" (v == fld (fld n "room") k) fun _ => s!"lean {v.compress} native {(fld (fld n "room") k).compress}; lean room {(Json.mkObj (roomFields room')).compress}; lean birth {repr r.birth}; native room {(fld n "room").compress}; native birth {(fld n "birth").compress}"
    if let some (b, sl) := arrival then
      spawned := spawned + 1
      check s!"{who} arrival" (r.birth.isNone && r.timeout == 54000 && natBirth != Json.null) fun _ => "spawned branch result"
      check s!"{who} arrival fields" (bitsOf b.x == int (fld natBirth "x") && bitsOf b.y == int (fld natBirth "y") && b.type == int (fld natBirth "type") &&
          b.homeTileX == int (fld natBirth "homeX") && b.homeTileY == int (fld natBirth "homeY") &&
          sl.npc.homeless == isT (fld natBirth "homeless") && sl.npc.homelessDespawn == isT (fld natBirth "homelessDespawn") &&
          sl.direction == int (fld natBirth "direction"))
        fun _ => s!"{repr b} vs {natBirth.compress}; case {c.compress.take 300}"
    else
      match r.birth with
      | none => check s!"{who} no birth" (natBirth == Json.null) fun _ => s!"native birth {natBirth.compress}; case {c.compress.take 400}"
      | some b =>
        births := births + 1
        if !b.homeless then homed := homed + 1
        check s!"{who} birth" (natBirth != Json.null) fun _ => "no native birth"
        check s!"{who} birth fields" ((Float32.ofInt b.x).toBits.toNat == (int (fld natBirth "x")).toNat &&
            (Float32.ofInt b.y).toBits.toNat == (int (fld natBirth "y")).toNat && b.type == (int (fld natBirth "type")).toNat && b.slot == some (int (fld natBirth "slot")).toNat &&
            b.homeTileX == int (fld natBirth "homeX") && b.homeTileY == int (fld natBirth "homeY") && b.homeless == isT (fld natBirth "homeless") &&
            b.homelessDespawn == isT (fld natBirth "homelessDespawn") && b.direction == int (fld natBirth "direction") && isT (fld natBirth "netUpdate"))
          fun _ => s!"{repr b} vs {natBirth.compress}; case {c.compress.take 300}"
    check s!"{who} stream" (toString (rngHash r.rng) == (fld n "rng").getStr?.toOption.getD "")
      fun _ => s!"rng {rngHash r.rng} vs {(fld n "rng").compress}; case {c.compress.take 300}"
    i := i + 1
  check s!"{label} births {births}" (births + spawned > 0) fun _ => "no case reached the birth"
  IO.println s!"  {label}: births {births} (QuickFindHome gave a home: {homed}), SpawnTownNPC arrivals {spawned}, both refuse {refusals}"

private def unspawnReplay (scen native : String) : M Unit := do
  let sc ← load scen
  let nat ← load native
  let rows := arr (fld nat "rows")
  let mut i := 0
  let mut removed := 0
  let mut cleared := 0
  for c in arr (fld sc "cases") do
    let (_, npcs, players, _) := decode c
    let r := unspawnHomelessNPC npcs players
    let n := rows[i]!
    check s!"unspawn case {i} native" (fld n "failure" == Json.null) fun _ => s!"native failed: {(fld n "failure").compress}"
    let post := arr (fld n "postFull")
    for k in [:npcs.size] do
      let wasRemoved := r.removed == some k
      let mineActive := npcs[k]!.active && !wasRemoved
      let mineDespawn := npcs[k]!.homelessDespawn && r.cleared != some k
      match post.find? fun p => (int (arr p)[0]!).toNat == k with
      | none => check s!"unspawn case {i} npc {k} inactive" (!mineActive) fun _ => s!"mine active; case {c.compress.take 300}"
      | some p =>
        check s!"unspawn case {i} npc {k}" (mineActive && isT (arr p)[5]! == mineDespawn)
          fun _ => s!"mine active {mineActive} despawn {mineDespawn} vs {p.compress}; case {c.compress.take 300}"
    if r.removed.isSome then removed := removed + 1
    if r.cleared.isSome then cleared := cleared + 1
    i := i + 1
  check s!"removals {removed}, clears {cleared}" (removed > 0 && cleared > 0) fun _ => "no case removed or cleared"

def main (args : List String) : IO UInt32 := do
  match args with
  | [svp, a, an, b, bn, u, un, c3, c3n, c4, c4n, c5, c5n] =>
    let sv ← match Json.parse (← IO.FS.readFile svp) with | .ok d => pure (survey d) | .error e => do IO.eprintln s!"{svp}: {e}"; return 2
    for (name, action) in [("spawn", spawnReplay sv "spawn" a an), ("spawn2", spawnReplay sv "spawn2" b bn), ("spawn3", spawnReplay sv "spawn3" c3 c3n),
        ("spawn4", spawnReplay sv "spawn4" c4 c4n), ("spawn5", spawnReplay sv "spawn5" c5 c5n), ("unspawn", unspawnReplay u un)] do
      match ← (action.run {}).run with
      | .ok ((), count) => IO.println s!"{name}: {count.checks} comparisons, all equal"
      | .error e => IO.println s!"FIRST DIFFERENCE in {name}: {e}"; return 1
    return 0
  | _ => IO.eprintln "usage: homelessreplay SURVEY SPAWN SPAWN_N SPAWN2 SPAWN2_N UNSPAWN UNSPAWN_N SPAWN3 SPAWN3_N SPAWN4 SPAWN4_N SPAWN5 SPAWN5_N"; return 2
