import Lean.Data.Json
import Lean4Terria.OriginalRecipeCatalog

/-!
`recipe-replay catalog CATALOG.json OUT.json` — compare the parsed `OriginalRecipeCatalog.catalog` (from
`Data.packed`) with the runtime export field by field, and its `quickLookup` with vanilla's
`requiredItemQuickLookup`.

`recipe-replay scenario VANILLA.json OUT.json` — rebuild the query inputs from a vanilla capture (carried slots,
`_recipeChests` in order as an `OriginalCrafting.Storage`, the `AdjTiles` region cells, the zone / seed / torch
flags, the guide item) and run `Catalog.envOfRegion`, `Catalog.owned`, `Catalog.query`.
-/

open Lean Lean4Terria Lean4Terria.OriginalRecipeCatalog

def arr (j : Json) : Array Json := (j.getArr?).toOption.getD #[]
def ints (j : Json) : Array Int := (arr j).map fun v => match v with
  | .bool b => if b then 1 else 0
  | v => (v.getInt?).toOption.getD 0
def field (j : Json) (k : String) : Json := (j.getObjVal? k).toOption.getD .null
def getB (j : Json) (k : String) : Bool := (j.getObjValAs? Bool k).toOption.getD false
def nat (j : Json) : Nat := ((j.getInt?).toOption.getD 0).toNat

def catalogCheck (path out : String) : IO UInt32 := do
  let j ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let c := catalog
  let mut bad : Array String := #[]
  let recs := arr (field j "recipes")
  if recs.size != c.recipes.size then bad := bad.push s!"recipe count {recs.size}/{c.recipes.size}"
  let conds := #["needWater", "needHoney", "needLava", "needSnowBiome", "needGraveyardBiome", "needMechdusa", "needTorchGodsFavor"]
  for h : i in [:recs.size] do
    let x := recs[i]
    let some r := c.recipes[i]? | continue
    let create := ints (field x "create")
    let ing := (arr (field x "ingredients")).map fun p => let v := ints p; Ingredient.mk v[0]!.toNat v[1]!.toNat
    let groups := (ints (field x "groups")).map (·.toNat)
    let tile := (field x "requiredTile").getInt?.toOption.getD (-1)
    let cs := (arr (field x "conditions")).filterMap (·.getStr?.toOption)
    let rc := r.conditions
    let lean := #[rc.needWater, rc.needHoney, rc.needLava, rc.needSnowBiome, rc.needGraveyardBiome, rc.needMechdusa, rc.needTorchGodsFavor]
    let ql := (arr (field x "quickLookup")).map fun p => let v := ints p; Entry.mk v[0]!.toNat v[1]!.toNat
    let dec := field x "decraft"
    let shimmer := (arr (field dec "customShimmerResults")).map fun p => let v := ints p; Ingredient.mk v[0]!.toNat v[1]!.toNat
    let ok := r.index == nat (field x "index") && r.create == create[0]!.toNat && r.createStack == create[1]!.toNat &&
      r.ingredients == ing && r.groups == groups &&
      r.requiredTile == (if tile < 0 then none else some tile.toNat) &&
      (conds.zip lean).all (fun (n, b) => cs.contains n == b) &&
      r.alchemy == getB dec "alchemy" && r.notDecraftable == getB dec "notDecraftable" &&
      r.crimson == getB dec "crimson" && r.corruption == getB dec "corruption" && r.customShimmerResults == shimmer
    if !ok then bad := bad.push s!"recipe {i} fields"
    if c.lookups[i]! != ql then bad := bad.push s!"recipe {i} quickLookup"
  let gs := arr (field j "groups")
  for g in gs do
    let id := nat (field g "id")
    match c.group? id with
    | none => bad := bad.push s!"group {id} missing"
    | some lg =>
      if lg.validItems != (ints (field g "validItems")).map (·.toNat) || lg.items != (ints (field g "items")).map (·.toNat) ||
          lg.placeholderItem != nat (field g "placeholderItem") || lg.decraftItemId != nat (field g "decraftItemId") then
        bad := bad.push s!"group {id}"
  if gs.size != c.groups.size then bad := bad.push "group count"
  if let .ok (.obj kvs) := j.getObjVal? "tileCountsAs" then
    for (k, v) in kvs.toArray do
      if (c.tileCountsAs.get? k.toNat!) != some ((ints v).map (·.toNat)) then bad := bad.push s!"countsAs {k}"
    if kvs.size != c.tileCountsAs.size then bad := bad.push "countsAs count"
  if c.waterTiles != (ints (field j "countsAsWaterForCrafting")).map (·.toNat) then bad := bad.push "water tiles"
  IO.FS.writeFile out (Json.compress (Json.mkObj [("recipes", toJson c.recipes.size), ("groups", toJson c.groups.size),
    ("lookups", toJson c.lookups.size), ("mismatches", toJson bad)]))
  return 0

def bankKind : Int → Option OriginalBanks.Kind
  | -2 => some .piggyBank
  | -3 => some .safe
  | -4 => some .defendersForge
  | -5 => some .voidVault
  | _ => none

def scenario (path out : String) (world : Option String := none) : IO UInt32 := do
  let j ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let c := catalog
  let slot (v : Array Int) : Option OriginalItems.Stack :=
    if v[0]! == 0 then none else some (.ofItem v[0]!.toNat.toUInt16 v[1]!.toNat)
  let carried : OriginalItems.Inventory := ((arr (field j "inventory")).extract 0 58).map fun p => slot (ints p)
  -- `_recipeChests`, in order, as the shared crafting storage
  let mut storage : OriginalCrafting.Storage := {}
  for ch in arr (field j "recipeChests") do
    let idx := (field ch "index").getInt?.toOption.getD 0
    let items := (arr (field ch "items")).map fun p => ints p
    match bankKind idx with
    | some kind =>
      storage := { storage with banks := storage.banks.replace kind (items.map slot),
                                order := storage.order.push (.bank kind) }
    | none =>
      let cx := (field ch "x").getInt?.toOption.getD 0
      let cy := (field ch "y").getInt?.toOption.getD 0
      let chestItems : Array (Option OriginalWorld.ChestItem) := items.map fun v =>
        if v[0]! == 0 then none else some { typeId := v[0]!, count := v[1]!.toNat, prefixId := v[2]!.toNat.toUInt8 }
      let chest : OriginalWorld.Chest := { x := cx, y := cy, name := "", items := chestItems }
      storage := { storage with chests := storage.chests.push chest,
                                order := storage.order.push (.chest storage.chests.size) }
  let flags := field j "flags"
  let base : Env := { zoneSnow := getB flags "ZoneSnow", zoneGraveyard := getB flags "ZoneGraveyard",
                      mechdusa := getB flags "Mechdusa", unlockedBiomeTorches := getB flags "unlockedBiomeTorches" }
  let cells := (arr (field j "regionCells")).map fun p =>
    let v := ints p
    ({ tile := if v[2]! < 0 then none else some v[2]!.toNat, liquid := v[3]!.toNat, liquidType := v[4]!.toNat } : RegionCell)
  let env := c.envOfRegion cells base
  let guide := match (field j "guideItem").getArr? with
    | .ok g => if g.size > 0 then nat g[0]! else 0
    | .error _ => 0
  let owned := c.owned carried storage
  let available := c.query env carried storage (if guide != 0 then some guide else none)
  let adj := (env.adjTile.toArray.qsort (· < ·))
  let pos := arr (field j "position")
  let fl (v : Json) : Float32 := match v.getNum? with
    | .ok n => n.toFloat.toFloat32
    | .error _ => 0
  let (rl, rt, rr, rb) := reachRegion (fl pos[0]!) (fl pos[1]!) 20 42
  let ownedJ := Json.mkObj (owned.toList.map fun (k, v) => (toString k, toJson v))
  -- the same environment straight from the decoded world (scenarios that edit no tile or liquid)
  let worldAdj ← match world with
    | some w => do
      let terrain ← IO.ofExcept (OriginalWorld.decode (← IO.FS.readBinFile w))
      let e := c.envAt terrain (fl pos[0]!) (fl pos[1]!) 20 42 base
      pure (toJson #[toJson (e.adjTile.toArray.qsort (· < ·)), toJson #[e.adjWaterSource, e.adjHoney, e.adjLava]])
    | none => pure Json.null
  IO.FS.writeFile out (Json.compress (Json.mkObj [
    ("available", toJson available), ("owned", ownedJ), ("adjTile", toJson adj), ("region", toJson #[rl, rt, rr, rb]), ("worldEnv", worldAdj),
    ("flags", Json.mkObj [("adjWaterSource", toJson env.adjWaterSource), ("adjHoney", toJson env.adjHoney),
      ("adjLava", toJson env.adjLava), ("alchemyTable", toJson env.alchemyTable)])]))
  return 0

def main (args : List String) : IO UInt32 := do
  match args with
  | ["catalog", p, o] => catalogCheck p o
  | ["scenario", p, o] => scenario p o
  | ["scenario", p, o, w] => scenario p o (some w)
  | _ => IO.eprintln "usage: recipe-replay catalog|scenario IN.json OUT.json"; return 2
