import Lean.Data.Json
import Std.Data.HashSet
import Lean4Terria.OriginalTravelMerchant
open Lean Lean4Terria Lean4Terria.OriginalTravelMerchant

/-! Replay of the native captures against `OriginalTravelMerchant`. usage: travelreplay SHOP_SCEN SHOP_NATIVE. Stops at the first difference. -/

private def arr (j : Json) : Array Json := j.getArr?.toOption.getD #[]
private def int (j : Json) : Int := j.getInt?.toOption.getD 0
private def isT (j : Json) : Bool := j.getBool?.toOption.getD false
private def fld := Json.getObjValD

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

private def shopReplay (scen native : String) : M Unit := do
  let sc ← load scen
  let nat ← load native
  let rows := arr (fld nat "rows")
  let mut i := 0
  for c in arr (fld sc "cases") do
    let f := fld c "flags"
    let g := fun n => isT (fld f n)
    let flags : Flags := {
      dontStarveWorld := g "dontStarveWorld", downedBoss1 := g "downedBoss1", downedBoss2 := g "downedBoss2",
      downedBoss3 := g "downedBoss3", downedDeerclops := g "downedDeerclops", downedFrost := g "downedFrost",
      downedMartians := g "downedMartians", downedMechBoss1 := g "downedMechBoss1", downedMechBoss2 := g "downedMechBoss2",
      downedMechBoss3 := g "downedMechBoss3", downedMechBossAny := g "downedMechBossAny", downedMoonlord := g "downedMoonlord",
      downedQueenBee := g "downedQueenBee", downedSlimeKing := g "downedSlimeKing", getGoodWorld := g "getGoodWorld",
      hardMode := g "hardMode", peddlersSatchelWasUsed := g "peddlersSatchelWasUsed", shadowOrbSmashed := g "shadowOrbSmashed",
      tenthAnniversaryWorld := g "tenthAnniversaryWorld" }
    -- players by index 0..7: only the declared ones are active
    let mut players : Array PlayerLuck := Array.replicate 8 { active := false }
    for e in arr (fld c "players") do
      let cells := arr e
      players := players.set! (int cells[0]!).toNat { active := true, luck := Float32.ofBits (int cells[1]!).toNat.toUInt32 }
    let ctx : ShopContext := { flags, expertMode := isT (fld c "expert"), players }
    let r := setupTravelShop ctx (UnifiedRandom.seed (int (fld c "seed")))
    let n := rows[i]!
    let natShop := (arr (fld n "shop")).map int
    check s!"shop case {i}" (fld n "failure" == Json.null && r.shop == natShop && toString (rngHash r.rng) == (fld n "rng").getStr?.toOption.getD "")
      fun _ => s!"{r.shop} vs {natShop}; rng {rngHash r.rng} vs {(fld n "rng").compress}; case {c.compress}"
    i := i + 1
  check "count" (i == rows.size) fun _ => s!"{i} vs {rows.size}"

private def toFloat (j : Json) : Float :=
  match j with
  | .num n => let f := Float.ofScientific n.mantissa.natAbs true n.exponent; if n.mantissa < 0 then -f else f
  | _ => 0

private def f32 (j : Json) : Float32 := Float32.ofBits (int j).toNat.toUInt32

private def flagsOf (f : Json) : Flags :=
  let g := fun n => isT (fld f n)
  { dontStarveWorld := g "dontStarveWorld", downedBoss1 := g "downedBoss1", downedBoss2 := g "downedBoss2",
    downedBoss3 := g "downedBoss3", downedDeerclops := g "downedDeerclops", downedFrost := g "downedFrost",
    downedMartians := g "downedMartians", downedMechBoss1 := g "downedMechBoss1", downedMechBoss2 := g "downedMechBoss2",
    downedMechBoss3 := g "downedMechBoss3", downedMechBossAny := g "downedMechBossAny", downedMoonlord := g "downedMoonlord",
    downedQueenBee := g "downedQueenBee", downedSlimeKing := g "downedSlimeKing", getGoodWorld := g "getGoodWorld",
    hardMode := g "hardMode", peddlersSatchelWasUsed := g "peddlersSatchelWasUsed", shadowOrbSmashed := g "shadowOrbSmashed",
    tenthAnniversaryWorld := g "tenthAnniversaryWorld" }

/-- Common decoding of a spawn / unspawn scenario. -/
private def decode (c : Json) : SpawnWorld × Array Npc × Rooms × Array PlayerBox × TileMap := Id.run do
  let w := fld c "world"
  let world : SpawnWorld := {
    eclipse := isT (fld w "eclipse"), dayTime := isT (fld w "dayTime"), invasionType := int (fld w "invasionType"),
    invasionDelay := int (fld w "invasionDelay"), invasionSize := int (fld w "invasionSize"),
    worldSurface := toFloat (fld w "worldSurface"), maxTilesX := int (fld w "maxTilesX"), maxTilesY := int (fld w "maxTilesY"),
    flags := flagsOf w }
  let mut npcs : Array Npc := #[]
  let mut rooms : Rooms := #[]
  for e in arr (fld c "npcs") do
    let cells := arr e
    let t := (int cells[0]!).toNat
    npcs := npcs.push {
      type := t, active := isT cells[1]!, townNPC := isT cells[9]!, homeless := isT cells[2]!,
      homeX := int cells[3]!, homeY := int cells[4]!, cx := f32 cells[5]!, cy := f32 cells[6]! }
    if int cells[7]! ≥ 0 then rooms := rooms.push (t, int cells[7]!, int cells[8]!)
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
  let tiles : TileMap := { window := (int win[0]!, int win[1]!, int win[2]!, int win[3]!), overrides, nulls }
  return (world, npcs, rooms, players, tiles)

private def spawnReplay (scen native : String) : M Unit := do
  let sc ← load scen
  let nat ← load native
  let rows := arr (fld nat "rows")
  let mut i := 0
  let mut births := 0
  for c in arr (fld sc "cases") do
    let (world, npcs, rooms, players, tiles) := decode c
    let r := spawnTravelNPC world npcs rooms players tiles (UnifiedRandom.seed (int (fld c "seed")))
    let n := rows[i]!
    let natBirth := fld n "birth"
    let who := s!"spawn case {i}"
    check s!"{who} native" (fld n "failure" == Json.null) fun _ => s!"native failed: {(fld n "failure").compress}"
    check s!"{who} shop touched" (r.shop.isSome == isT (fld n "shopTouched")) fun _ => "shop"
    match r.shop with
    | some shop => check s!"{who} shop" (shop == (arr (fld n "shop")).map int) fun _ => s!"{shop} vs {(fld n "shop").compress}"
    | none => pure ()
    match r.birth with
    | none => check s!"{who} no birth" (natBirth == Json.null) fun _ => s!"native birth {natBirth.compress}"
    | some b =>
      births := births + 1
      check s!"{who} birth" (natBirth != Json.null) fun _ => "no native birth"
      check s!"{who} birth fields" ((Float32.ofInt b.x).toBits.toNat == (int (fld natBirth "x")).toNat && (Float32.ofInt b.y).toBits.toNat == (int (fld natBirth "y")).toNat &&
        b.homeTileX == int (fld natBirth "homeX") && b.homeTileY == int (fld natBirth "homeY") && isT (fld natBirth "homeless") &&
        b.direction == int (fld natBirth "direction") && isT (fld natBirth "netUpdate"))
        fun _ => s!"{repr b} vs {natBirth.compress}; case {c.compress}"
    check s!"{who} stream" (toString (rngHash r.rng) == (fld n "rng").getStr?.toOption.getD "")
      fun _ => s!"rng {rngHash r.rng} vs {(fld n "rng").compress}; case {c.compress.take 300}"
    i := i + 1
  check "count" (i == rows.size) fun _ => s!"{i} vs {rows.size}"
  check s!"births {births}" (births > 0) fun _ => "no case reached the birth"

private def unspawnReplay (scen native : String) : M Unit := do
  let sc ← load scen
  let nat ← load native
  let rows := arr (fld nat "rows")
  let mut i := 0
  let mut removed := 0
  for c in arr (fld sc "cases") do
    let (_, npcs, _, players, _) := decode c
    let r := unspawnTravelNPC npcs players
    let n := rows[i]!
    check s!"unspawn case {i} native" (fld n "failure" == Json.null) fun _ => s!"native failed: {(fld n "failure").compress}"
    let after := arr (fld n "after")
    for k in [:npcs.size] do
      let wasRemoved := r.removed == some k
      let natActive := isT (arr after[k]!)[0]!
      let mineActive := npcs[k]!.active && !wasRemoved
      check s!"unspawn case {i} npc {k}" (natActive == mineActive) fun _ => s!"{mineActive} vs {natActive}; case {c.compress}"
      if wasRemoved then removed := removed + 1
    i := i + 1
  check s!"removals {removed}" (removed > 0) fun _ => "no case removed the merchant"

private def canAddReplay (scen native : String) : M Unit := do
  let sc ← load scen
  let nat ← load native
  let mut i := 0
  for c in arr (fld sc "canAdd") do
    let shop := (arr (arr c)[0]!).map int
    let item := int (arr c)[1]!
    check s!"canAdd case {i}" (canAdd shop item == isT (arr (fld nat "canAdd"))[i]!) fun _ => s!"{shop} {item}"
    i := i + 1
  let mut k := 0
  for c in arr (fld sc "adjust") do
    let slot := int (arr c)[0]!
    let rar := (arr (arr c)[1]!).map int
    let nr := (arr (arr (fld nat "adjust"))[k]!).map int
    check s!"adjust case {k}" (adjustSlotRarities slot rar == nr) fun _ => s!"{slot} {rar} vs {nr}"
    k := k + 1

def main (args : List String) : IO UInt32 := do
  match args with
  | [ss, sn, sps, spn, uns, unn, s2s, s2n, cas, can] =>
    for (name, action) in [("shop", shopReplay ss sn), ("spawn", spawnReplay sps spn), ("spawn2", spawnReplay s2s s2n),
        ("unspawn", unspawnReplay uns unn), ("canadd", canAddReplay cas can)] do
      match ← (action.run {}).run with
      | .ok ((), count) => IO.println s!"{name}: {count.checks} comparisons, all equal"
      | .error e => IO.println s!"FIRST DIFFERENCE in {name}: {e}"; return 1
    return 0
  | _ => IO.eprintln "usage: travelreplay SHOP_SCEN SHOP_NATIVE SPAWN_SCEN SPAWN_NATIVE UNSPAWN_SCEN UNSPAWN_NATIVE SPAWN2_SCEN SPAWN2_NATIVE CANADD_SCEN CANADD_NATIVE"; return 2
