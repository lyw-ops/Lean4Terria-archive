import Lean.Data.Json
import Lean4Terria.OriginalMerchantShop
open Lean Lean4Terria.OriginalMerchantShop

/-! Replay of the native captures against `OriginalMerchantShop` (stage A).
usage: shopreplay SURVEY STOCK_SCEN STOCK_NATIVE ADD_SCEN ADD_NATIVE PRICE_SCEN PRICE_NATIVE
Stops at the first difference (exit 1, `FIRST DIFFERENCE`). -/

private def arr (j : Json) : Array Json := j.getArr?.toOption.getD #[]
private def int (j : Json) : Int := j.getInt?.toOption.getD 0
private def isT (j : Json) : Bool := j.getBool?.toOption.getD false
private def fld := Json.getObjValD
private def bitsOf (j : Json) : UInt32 := (int j).toNat.toUInt32
private def float32 (j : Json) : Float32 := Float32.ofBits (bitsOf j)
private def toFloat (j : Json) : Float :=
  match j with
  | .num n => let f := Float.ofScientific n.mantissa.natAbs true n.exponent; if n.mantissa < 0 then -f else f
  | _ => 0

private structure Count where
  checks : Nat := 0
private abbrev M := StateT Count (ExceptT String IO)
private def check (what : String) (ok : Bool) (detail : Unit → String := fun _ => "") : M Unit := do
  modify fun c => { c with checks := c.checks + 1 }
  unless ok do throw s!"{what}: {detail ()}"

private def row (item : ShopItem) : Array String :=
  #[toString item.type.toNat, toString item.stack, toString item.isAShopItem, toString item.buyOnce, toString item.value,
    toString item.prefixId.toNat, toString item.favorited]
private def nativeRow (j : Json) : Array String :=
  (arr j).map fun x => match x.getBool? with | .ok b => toString b | .error _ => toString (int x)

private def load (path : String) : M Json := do
  match Json.parse (← IO.FS.readFile path) with | .ok d => pure d | .error e => throw s!"{path}: {e}"

private def survey (path : String) : M Unit := do
  let doc ← load path
  for r in arr (fld doc "items") do
    let cells := arr r
    let id := (int cells[0]!).toNat
    let some item := ShopItem.ofId id | throw s!"no item {id}"
    check s!"item {id}" (item.type.toNat == (int cells[1]!).toNat && item.value == int cells[2]! && item.maxStack == int cells[3]! && item.stack == 1)
      fun _ => s!"{repr item} vs {r.compress}"

private def stock (scen native : String) : M Unit := do
  let sc ← load scen
  let nat ← load native
  let rows := arr (fld nat "rows")
  let mut i := 0
  for c in arr (fld sc "cases") do
    let w := fld c "world"
    let z := fld c "zones"
    let world : World := {
      hardMode := isT (fld w "hardMode"), bloodMoon := isT (fld w "bloodMoon"), dayTime := isT (fld w "dayTime"),
      notTheBeesWorld := isT (fld w "notTheBeesWorld"), remixWorld := isT (fld w "remixWorld"),
      tenthAnniversaryWorld := isT (fld w "tenth"), windy := isT (fld w "windy"), party := isT (fld w "party"),
      downedBoss2 := isT (fld w "downedBoss2"), downedBoss3 := isT (fld w "downedBoss3"),
      worldSurface := toFloat (fld w "worldSurface"), rockLayer := toFloat (fld w "rockLayer"),
      maxTilesX := int (fld w "maxTilesX"), maxTilesY := int (fld w "maxTilesY") }
    let zones : Zones := {
      corrupt := isT (fld z "ZoneCorrupt"), crimson := isT (fld z "ZoneCrimson"), snow := isT (fld z "ZoneSnow"),
      desert := isT (fld z "ZoneDesert"), beach := isT (fld z "ZoneBeach"), jungle := isT (fld z "ZoneJungle"),
      hallow := isT (fld z "ZoneHallow"), glowshroom := isT (fld z "ZoneGlowshroom"), underworldHeight := isT (fld z "ZoneUnderworldHeight") }
    let inventory := (Array.replicate 59 ((0 : UInt16), (0 : Int))).mapIdx fun k d =>
      match (arr (fld c "inventory")).reverse.find? fun e => (int (arr e)[0]!).toNat == k with
      | some e => ((int (arr e)[1]!).toNat.toUInt16, (1 : Int))
      | none => d
    let viewer : Viewer := {
      zones, x := float32 (fld c "x"), y := float32 (fld c "y"), inventory, pylonNpcs := (int (fld c "npcs")) ≥ 2 }
    let mine := (merchantShop world viewer).filter (·.type != 0) |>.map row
    let natRows := arr (fld (rows[i]!) "items") |>.map nativeRow
    check s!"stock case {i} ({(fld c "name").compress})" (fld (rows[i]!) "failure" == Json.null && mine == natRows)
      fun _ => s!"{mine.map (·[0]!)} vs {natRows.map (·[0]!)}; case {c.compress}"
    i := i + 1
  check "stock count" (i == rows.size) fun _ => s!"{i} vs {rows.size}"

private def addReplay (scen native : String) : M Unit := do
  let sc ← load scen
  let nat ← load native
  let rows := arr (fld nat "rows")
  let mut i := 0
  for c in arr (fld sc "cases") do
    let mut slots : Array ShopItem := Array.replicate 40 {}
    for e in arr (fld c "initial") do
      let cells := arr e
      let some base := ShopItem.ofId (int cells[1]!).toNat | throw "initial item"
      slots := slots.set! (int cells[0]!).toNat { base with stack := int cells[2]!, buyOnce := isT cells[3]!, favorited := isT cells[4]! }
    let log := arr (fld (rows[i]!) "log")
    let mut k := 0
    for op in arr (fld c "ops") do
      let cells := arr op
      let some base := ShopItem.ofId (int cells[0]!).toNat | throw "op item"
      slots := addItemToShop slots { base with stack := int cells[1]!, favorited := isT cells[2]! }
      let natSlots := (arr log[k]!).map nativeRow
      check s!"add case {i} op {k}" (slots.map row == natSlots) fun _ => s!"{slots.map row} vs {natSlots}"
      k := k + 1
    i := i + 1

private def prices (scen native : String) : M Unit := do
  let sc ← load scen
  let nat ← load native
  let rows := arr (fld nat "rows")
  let mut i := 0
  for c in arr (fld sc "cases") do
    let cells := arr c
    let some base := ShopItem.ofId (int cells[0]!).toNat | throw "price item"
    let custom := int cells[4]!
    let item : ShopItem := { base with
      value := int cells[1]!, buyOnce := isT cells[2]!, isAShopItem := isT cells[3]!,
      shopCustomPrice := if custom ≥ 0 then some custom else none }
    let (sell, buy) := expectedPrice item (isT cells[5]!) (float32 cells[6]!)
    let n := arr rows[i]!
    check s!"price case {i}" (sell == int n[0]! && buy == int n[1]!) fun _ => s!"{sell},{buy} vs {(rows[i]!).compress} for {c.compress}"
    i := i + 1

private def buyReplay (scen native : String) : M Unit := do
  let sc ← load scen
  let nat ← load native
  let rows := arr (fld nat "rows")
  let mut i := 0
  for c in arr (fld sc "cases") do
    let mut lists : Array (Array ShopItem) := #[Array.replicate 59 {}] ++ Array.replicate 4 (Array.replicate 40 {})
    for e in arr (fld c "slots") do
      let cells := arr e
      let some base := ShopItem.ofId (int cells[2]!).toNat | throw "buy item"
      lists := lists.modify (int cells[0]!).toNat fun l =>
        l.set! (int cells[1]!).toNat { base with stack := int cells[3]!, prefixId := (int cells[4]!).toNat.toUInt8, favorited := isT cells[5]! }
    let (ok, w) := buyItem { inventory := lists[0]!, banks := lists.extract 1 5 } (int (fld c "price"))
    let after := (#[w.inventory] ++ w.banks)
    let mut mine : Array (Array String) := #[]
    for b in [:after.size] do
      for j in [:after[b]!.size] do
        let it := after[b]![j]!
        if it.type != 0 || it.stack != 0 then
          mine := mine.push #[toString b, toString j, toString it.type.toNat, toString it.stack, toString it.prefixId.toNat, toString it.favorited]
    let r := rows[i]!
    let natRows := (arr (fld r "after")).map nativeRow
    check s!"buy case {i}" (fld r "failure" == Json.null && ok == isT (fld r "ok") && mine == natRows)
      fun _ => s!"ok {ok} vs {(fld r "ok").compress}; {mine} vs {natRows}; case {c.compress}"
    i := i + 1

private def sellReplay (scen native : String) : M Unit := do
  let sc ← load scen
  let nat ← load native
  let rows := arr (fld nat "rows")
  let mut i := 0
  for c in arr (fld sc "cases") do
    let airMax : Int := int (fld c "airMax")
    let mut inv : Array ShopItem := Array.replicate 59 { maxStack := airMax }
    for e in arr (fld c "slots") do
      let cells := arr e
      let some base := ShopItem.ofId (int cells[1]!).toNat | throw "sell slot item"
      inv := inv.set! (int cells[0]!).toNat { base with stack := int cells[2]!, prefixId := (int cells[3]!).toNat.toUInt8, favorited := isT cells[4]! }
    let mut memos : Array Memo := #[]
    for m in arr (fld c "memos") do
      let cells := arr m
      let some base := ShopItem.ofId (int cells[0]!).toNat | throw "memo item"
      memos := memoAdd memos { base with stack := int cells[2]!, prefixId := (int cells[1]!).toNat.toUInt8 }
    let it := arr (fld c "item")
    let some base := ShopItem.ofId (int it[0]!).toNat | throw "sold item"
    let sold : ShopItem := { base with stack := int it[1]!, prefixId := (int it[2]!).toNat.toUInt8, value := int it[3]! }
    let (ok, after) := sellItem inv memos sold (int (fld c "stack")) (isT (fld c "discount")) (float32 (fld c "adj"))
    let mut mine : Array (Array String) := #[]
    for j in [:after.size] do
      let x := after[j]!
      if x.type != 0 || x.stack != 0 then
        mine := mine.push #[toString j, toString x.type.toNat, toString x.stack, toString x.prefixId.toNat, toString x.favorited]
    let r := rows[i]!
    let natRows := (arr (fld r "after")).map nativeRow
    check s!"sell case {i}" (fld r "failure" == Json.null && ok == isT (fld r "ok") && mine == natRows)
      fun _ => s!"ok {ok} vs {(fld r "ok").compress}; {mine} vs {natRows}; case {c.compress}"
    i := i + 1

private def moodReplay (scen native info : String) : M Unit := do
  let sc ← load scen
  let nat ← load native
  let inf ← load info
  let rows := arr (fld nat "rows")
  let infoRows := arr (fld inf "rows")
  let mut i := 0
  for c in arr (fld sc "cases") do
    let z := fld c "zones"
    let zones : MoodZones := {
      dungeon := isT (fld z "ZoneDungeon"), corrupt := isT (fld z "ZoneCorrupt"), crimson := isT (fld z "ZoneCrimson"),
      glowshroom := isT (fld z "ZoneGlowshroom"), hallow := isT (fld z "ZoneHallow"), jungle := isT (fld z "ZoneJungle"),
      snow := isT (fld z "ZoneSnow"), beach := isT (fld z "ZoneBeach"), desert := isT (fld z "ZoneDesert") }
    let w := fld c "world"
    let worldSurface := toFloat (fld w "worldSurface")
    let py := float32 (fld c "py")
    -- Player.ShoppingZone_BelowSurface: (int)(Center.Y / 16) > worldSurface, Center.Y = position.Y + 21
    let belowSurface := (Float32.toInt32 ((py + 21) / 16)).toInt.toFloat > worldSurface
    let residents := (arr (fld c "npcs")).map fun e =>
      let cells := arr e
      let t := (int cells[0]!).toNat
      let info := (infoRows.find? fun r => (int (arr r)[0]!).toNat == t).getD Json.null
      { type := t, active := isT cells[1]!, townNPC := isT (arr info)[1]!, housingCategory := (int (arr info)[2]!).toNat,
        homeless := isT cells[2]!, homeTileX := int cells[3]!, homeTileY := int cells[4]!, cx := float32 cells[5]!, cy := float32 cells[6]!,
        loveStruck := isT cells[7]! : Resident }
    let mine := (merchantPriceAdjustment (isT (fld w "remix")) zones belowSurface residents).toBits
    let r := rows[i]!
    check s!"mood case {i}" (fld r "failure" == Json.null && mine.toNat == (int (fld r "adj")).toNat)
      fun _ => s!"{mine} vs {(fld r "adj").compress}; case {c.compress}"
    i := i + 1

private def coinsReplay (scen native : String) : M Unit := do
  let sc ← load scen
  let nat ← load native
  let rows := arr (fld nat "rows")
  let mut i := 0
  for c in arr (fld sc "cases") do
    let mut slots : Array ShopItem := #[]
    for e in arr (fld c "slots") do
      let cells := arr e
      let some base := ShopItem.ofId (int cells[0]!).toNat | throw "coin item"
      slots := slots.push { base with stack := int cells[1]! }
    let skip := (arr (fld c "skip")).toList.map fun j => (int j).toNat
    let (over, total) := coinsCombine ((arr (fld c "counts")).map int)
    let r := arr rows[i]!
    check s!"coins case {i}" (coinsCount slots skip == int r[0]! && total == int r[2]! && over == isT r[3]!)
      fun _ => s!"{coinsCount slots skip},{total},{over} vs {(rows[i]!).compress}"
    i := i + 1

private def sortReplay (scen native : String) : M Unit := do
  let sc ← load scen
  let nat ← load native
  let rows := arr (fld nat "rows")
  let mut i := 0
  let mut heap := 0
  for c in arr (fld sc "cases") do
    let input : Array Pt := (arr c).map fun e => ((int (arr e)[0]!).toNat, (int (arr e)[1]!).toNat)
    let (mine, usedHeap) := sortYInstrumented input
    if usedHeap then heap := heap + 1
    let natList : Array Pt := (arr rows[i]!).map fun e => ((int (arr e)[0]!).toNat, (int (arr e)[1]!).toNat)
    check s!"sort case {i}" (mine == natList) fun _ => s!"{mine} vs {natList} for {input}"
    i := i + 1
  check s!"heap sort reached in {heap} cases" (heap > 0) fun _ => "no case reached the heap-sort fallback"

def main (args : List String) : IO UInt32 := do
  match args with
  | [s, ss, sn, as_, an, ps, pn, bs, bn, sls, sln, ms, mn, mi, cs, cn, sos, son] =>
    let sections : List (String × M Unit) := [("survey", survey s), ("stock", stock ss sn), ("add", addReplay as_ an), ("price", prices ps pn), ("buy", buyReplay bs bn), ("sell", sellReplay sls sln), ("mood", moodReplay ms mn mi), ("coins", coinsReplay cs cn), ("sort", sortReplay sos son)]
    for (name, action) in sections do
      match ← (action.run {}).run with
      | .ok ((), count) => IO.println s!"{name}: {count.checks} comparisons, all equal"
      | .error e => IO.println s!"FIRST DIFFERENCE in {name}: {e}"; return 1
    return 0
  | _ => IO.eprintln "usage: shopreplay SURVEY STOCK_SCEN STOCK_NATIVE ADD_SCEN ADD_NATIVE PRICE_SCEN PRICE_NATIVE BUY_SCEN BUY_NATIVE SELL_SCEN SELL_NATIVE MOOD_SCEN MOOD_NATIVE NPCINFO_NATIVE COINS_SCEN COINS_NATIVE SORT_SCEN SORT_NATIVE"; return 2
