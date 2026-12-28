import Lean4Terria.OriginalPotionBuffs
import Std.Data.HashMap
import Lean4Terria.OriginalPlayerActions

/-! Replay of a PotionBuffProbe corpus (shipped Mono; real ResetEffects / UpdateBuffs / DelBuff / ItemCheck /
AddBuff) against `OriginalPotionBuffs`.

* `H` lines: the native tables the module encodes (Main.debuff, the BuffID.Sets entries of the in-scope buffs,
  BuffTimeIsExtendedByDeadCellsPotionStationBuff, the potion items' SetDefaults facts, the environment).
* frame cases (`drink`, `tick`): every frame compares the stats after UpdateBuffs, the light requests, the slots
  after UpdateBuffs, after the cleanup loops and after ItemCheck, the use state and the held item.
* `addbuff`: every real AddBuff call → slots.  `fulldrink`: one real ItemCheck on a (nearly) full buff bar.
Usage: `ReplayPotion CORPUS [MAX_FAILURE_LINES]`. -/

open Lean4Terria.OriginalPotionBuffs
open Lean4Terria.OriginalCandleBuffs (Slots)

def hexNat (s : String) : Nat :=
  s.foldl (fun acc c =>
    let d := if c.isDigit then c.toNat - '0'.toNat else if 'A' ≤ c ∧ c ≤ 'F' then c.toNat - 'A'.toNat + 10
      else c.toNat - 'a'.toNat + 10
    acc * 16 + d) 0
def f32h (s : String) : Float32 := Float32.ofBits (hexNat s).toUInt32
def strip (s : String) : String :=
  String.ofList ((s.toList.dropWhile (·.isWhitespace)).reverse.dropWhile (·.isWhitespace)).reverse
def int (s : String) : Int := s.toInt?.getD (-999999999)
def hex32 (f : Float32) : String :=
  let s := String.ofList (Nat.toDigits 16 f.toBits.toNat) |>.toUpper
  String.ofList (List.replicate (8 - s.length) '0') ++ s
def words (s : String) : List String := (s.splitOn " ").filter (· ≠ "")
def parts (line : String) : Array String := ((line.splitOn " | ").map strip).toArray

def parseSlots (s : String) : Slots := Id.run do
  let mut types : Array Nat := #[]
  let mut times : Array Int := #[]
  for e in s.splitOn "," do
    match e.splitOn ":" with
    | [a, b] => types := types.push a.toNat!; times := times.push (int b)
    | _ => pure ()
  return { types, times }
def showSlots (s : Slots) : String :=
  ",".intercalate ((List.range s.types.size).map fun i => s!"{s.types[i]!}:{s.times[i]!}")

def bit (s : String) (i : Nat) : Bool := (s.get? ⟨i⟩).getD '0' == '1'

/-- `Use()` of the probe: 12 fields. -/
def parseUse (ws : List String) : Use × Held :=
  let a := ws.toArray
  let n (i : Nat) := int a[i]!
  ({ itemAnimation := n 0, itemAnimationMax := n 1, itemTime := n 2, itemTimeMax := n 3, reuseDelay := n 4,
     controlUseItem := n 5 == 1, releaseUseItem := n 6 == 1, pendingItemReuse := n 7 == 1,
     lastItemUseAttemptSuccess := n 8 == 1, altFunctionUse := n 9 },
   { type := (n 10).toNat, stack := n 11 })
def showUse (u : Use) (h : Held) : String :=
  s!"{u.itemAnimation} {u.itemAnimationMax} {u.itemTime} {u.itemTimeMax} {u.reuseDelay} {if u.controlUseItem then 1 else 0} " ++
  s!"{if u.releaseUseItem then 1 else 0} {if u.pendingItemReuse then 1 else 0} {if u.lastItemUseAttemptSuccess then 1 else 0} " ++
  s!"{u.altFunctionUse} {h.type} {h.stack}"

/-- `Stats()` of the probe: ints, floats, a 19-char bool string, the immune list, oldLuckPotion, luckPotion. -/
def parseStats (ws : List String) : Stats :=
  let a := ws.toArray
  let b := a[8]!
  { statDefense := int a[0]!, lifeRegen := int a[1]!, moveSpeed := f32h a[2]!, magicDamage := f32h a[3]!,
    thorns := f32h a[4]!, arrowDamage := f32h a[5]!, pickSpeed := f32h a[6]!, lavaOpacity := f32h a[7]!,
    lavaImmune := bit b 0, fireWalk := bit b 1, gills := bit b 2, manaRegenBuff := bit b 3, slowFall := bit b 4,
    findTreasure := bit b 5, invis := bit b 6, nightVision := bit b 7, enemySpawns := bit b 8, waterWalk := bit b 9,
    archery := bit b 10, detectCreature := bit b 11, gravControl := bit b 12, ignoreWater := bit b 13,
    accFlipper := bit b 14, noItems := bit b 15, cursed := bit b 16, onFire := bit b 17, luckNeedsSync := bit b 18,
    immuneOnFire := a[9]! == "24;_", oldLuckPotion := (int a[10]!).toNat, luckPotion := (int a[11]!).toNat }
def bs (x : Bool) : String := if x then "1" else "0"
def showStats (s : Stats) : String :=
  s!"{s.statDefense} {s.lifeRegen} {hex32 s.moveSpeed} {hex32 s.magicDamage} {hex32 s.thorns} {hex32 s.arrowDamage} " ++
  s!"{hex32 s.pickSpeed} {hex32 s.lavaOpacity} " ++
  String.join ([s.lavaImmune, s.fireWalk, s.gills, s.manaRegenBuff, s.slowFall, s.findTreasure, s.invis, s.nightVision,
    s.enemySpawns, s.waterWalk, s.archery, s.detectCreature, s.gravControl, s.ignoreWater, s.accFlipper, s.noItems,
    s.cursed, s.onFire, s.luckNeedsSync].map bs) ++
  s!" {if s.immuneOnFire then "24;_" else "_"} {s.oldLuckPotion} {s.luckPotion}"
def showLights (ls : Array Light) : String :=
  " ".intercalate (toString ls.size :: ls.toList.map fun l => s!"{l.x}:{l.y}:{hex32 l.r}:{hex32 l.g}:{hex32 l.b}")

structure Coverage where
  frames : Nat := 0
  drinks : Nat := 0
  refreshes : Nat := 0
  inserts : Nat := 0
  evictions : Nat := 0
  expiries : Nat := 0
  immuneDeletes : Nat := 0
  consumptions : Nat := 0
  turnToAir : Nat := 0
  cursedBlocks : Nat := 0
  lights : Nat := 0
  pausedLights : Nat := 0
  potionStation : Nat := 0
  immuneIgnored : Nat := 0
  quiet : Nat := 0
  perBuff : Std.HashMap Nat Nat := {}
  deriving Inhabited

def liveCount (s : Slots) : Nat := (List.range s.types.size).countP fun i => s.types[i]! > 0 && s.times[i]! > 0

inductive CaseKind | frames | addbuff | fulldrink | none
  deriving BEq

structure St where
  kind : CaseKind := .none
  id : String := ""
  family : String := ""
  player : Player := { body := { positionX := 0, positionY := 0 } }
  slots : Slots := {}
  dead : Bool := false          -- failed / out of scope: skip the rest of the case
  header : String := ""

def main (args : List String) : IO UInt32 := do
  let lines ← IO.FS.lines args.head!
  let maxShow := (args.getD 1 "20").toNat!
  let mut st : St := {}
  let mut cov : Coverage := {}
  let mut fails := 0
  let mut shown := 0
  let mut checks : Std.HashMap String Nat := {}
  let mut cases : Std.HashMap String (Nat × Nat × Nat) := {}   -- family → (cases, failed cases, out of scope)
  let mut oos : Std.HashMap String Nat := {}
  let mut nativeErrors := 0
  let mut headerChecks := 0
  let mut item : Std.HashMap Nat (List String) := {}
  let bump (m : Std.HashMap String Nat) (k : String) (n : Nat := 1) := m.insert k (m.getD k 0 + n)
  for line in lines do
    let p := parts line
    let ws := words (p.getD 0 "")
    -- ### header facts
    if line.startsWith "H " then
      let key := ws.getD 1 ""
      let v := ws.getD 2 ""
      let mut bad : Option String := none
      if key == "main.debuff" then
        for t in [0:v.length] do if bit v t != isDebuff t then bad := some s!"debuff {t}"
      else if key == "sets.BuffTimeIsExtendedByDeadCellsPotionStationBuff" then
        for t in [0:v.length] do if bit v t != extendedByPotionStation t then bad := some s!"potion station {t}"
      else if ["main.lightPet", "main.vanityPet", "main.meleeBuff", "sets.IsFedState", "sets.TimeLeftDoesNotDecrease"].contains key then
        for t in addBuffTypes do if bit v t then bad := some s!"{key} {t}"
      else if key == "sets.AddBuffTimeAdditivelyToCap" then
        let a := (v.splitOn ",").toArray
        for t in addBuffTypes do if int a[t]! != 0 then bad := some s!"cap {t}"
      else if key == "sets.MountType" then
        let a := (v.splitOn ",").toArray
        for t in effectBuffs do if int a[t]! != -1 then bad := some s!"mount {t}"
      else if key == "env" then
        for w in ["netMode=0", "myPlayer=0", "maxBuffs=44", "expertMode=False", "dontStarveWorld=False", "ManaV2=True"] do
          unless ws.contains w do bad := some s!"env {w}"
      else if key == "item" then
        let t := v.toNat!
        let f := (ws.drop 3).toArray
        match potionItem? t with
        | none => bad := some s!"item {t} unknown"
        | some it =>
          -- buffType buffTime useTime useAnimation useStyle consumable autoReuse reuseDelay shoot mana potion healLife
          -- healMana hairDye melee summon ranged createTile createWall channel damage pick axe hammer mountType
          -- fishingPole tileWand useAmmo makeNPC maxStack ForceConsumption drinkColors
          let want := [toString it.buffType, toString it.buffTime, toString it.useTime, toString it.useAnimation, "9", "1", "0",
            "0", "0", "0", "0", "0", "0", "-1", "0", "0", "0", "-1", "-1", "0", "-1", "0", "0", "0", "-1", "0", "-1", "0", "0"]
          for i in [0:want.length] do
            if f.getD i "?" != want[i]! then bad := some s!"item {t} field {i}: {f.getD i "?"} ≠ {want[i]!}"
          if f.getD 30 "?" != "null" then bad := some s!"item {t} ForceConsumption"
          item := item.insert t (f.toList)
      headerChecks := headerChecks + 1
      if let some d := bad then fails := fails + 1; IO.println s!"FAIL header {key}: {d}"
      continue
    -- ### case start
    if line.startsWith "C " then
      let fam := ws.getD 2 ""
      let (c, f, o) := cases.getD fam (0, 0, 0)
      cases := cases.insert fam (c + 1, f, o)
      st := { id := ws.getD 1 "", family := fam, header := line }
      if fam == "addbuff" then
        st := { st with kind := .addbuff, slots := parseSlots (p.getD 2 "") }
      else
        let body := words (p.getD 1 "")
        let bodyA := body.toArray
        let (use, held) := parseUse (words (p.getD 3 ""))
        let bd : Body := { positionX := f32h bodyA[0]!, positionY := f32h bodyA[1]!, width := int bodyA[2]!,
                           height := int bodyA[3]!, gamePaused := bodyA[4]! == "1" }
        let pl : Player := { slots := parseSlots (p.getD 2 ""), stats := parseStats (words (p.getD 4 "")), body := bd }
        let pl := { pl with use := use, held := held }
        st := { st with kind := if fam == "fulldrink" then .fulldrink else .frames, player := pl }
      continue
    if line.startsWith "E " then
      nativeErrors := nativeErrors + 1; IO.println s!"NATIVE {line}"; continue
    if line.startsWith "Z " || line.startsWith "POTION" then continue
    if st.dead then continue
    let failCase (d : String) : IO Unit := do
      if shown < maxShow then IO.println s!"FAIL case {st.id} {st.family}: {d}"
    -- ### frame record
    if line.startsWith "F " && st.kind == .frames then
      let ctrl := ws.getD 3 "0" == "1"
      let before := st.player
      -- main B: the slice runs through OriginalPlayerActions (buffUpdate + useBuffPotion), and a held potion must
      -- dispatch as `.buffPotion` (air dispatches as `.none`)
      let dispatchOk := match Lean4Terria.OriginalPlayerActions.actionOf before.held.type with
        | .buffPotion _ => before.held.type != 0
        | .none => before.held.type == 0 || (potionItem? before.held.type).isNone
        | _ => false
      if !dispatchOk then
        failCase s!"actionOf {before.held.type} is not a buff potion dispatch"
        fails := fails + 1
      match Lean4Terria.OriginalPlayerActions.buffFrame before ctrl with
      | .error e =>
        let (c, f, o) := cases.getD st.family (0, 0, 0)
        cases := cases.insert st.family (c, f, o + 1); oos := bump oos (reprStr e); st := { st with dead := true }
      | .ok (after, tr) =>
        cov := { cov with frames := cov.frames + 1 }
        let (nu, nh) := parseUse (words (p.getD 5 ""))
        let mut diffs : Array String := #[]
        if showStats tr.stats != strip (p.getD 1 "") then diffs := diffs.push s!"stats lean {showStats tr.stats} native {p.getD 1 ""}"
        if showLights tr.lights != strip (p.getD 2 "") then diffs := diffs.push s!"lights lean {showLights tr.lights} native {p.getD 2 ""}"
        if showSlots tr.slotsAfterUpdate != p.getD 3 "" then diffs := diffs.push s!"slots after UpdateBuffs lean {showSlots tr.slotsAfterUpdate}"
        if showSlots tr.slotsAfterCleanup != p.getD 4 "" then diffs := diffs.push s!"slots after cleanup lean {showSlots tr.slotsAfterCleanup}"
        if showUse after.use after.held != showUse nu nh then diffs := diffs.push s!"use lean {showUse after.use after.held} native {p.getD 5 ""}"
        if showSlots after.slots != p.getD 6 "" then diffs := diffs.push s!"slots after ItemCheck lean {showSlots after.slots} native {p.getD 6 ""}"
        if p.getD 7 "" != "0" then diffs := diffs.push s!"ItemCheck light requests {p.getD 7 ""}"
        checks := bump checks "frame comparisons"
        if diffs.isEmpty then
          -- coverage from the Lean side
          if before.body.gamePaused && liveCount tr.slotsAfterUpdate > 0 && tr.slotsAfterUpdate.types.contains shine then
            cov := { cov with pausedLights := cov.pausedLights + 1 }
          cov := { cov with lights := cov.lights + tr.lights.size }
          if liveCount tr.slotsAfterUpdate > liveCount tr.slotsAfterCleanup then
            if tr.stats.immuneOnFire && tr.slotsAfterUpdate.types.contains onFire &&
               !tr.slotsAfterCleanup.types.contains onFire then cov := { cov with immuneDeletes := cov.immuneDeletes + 1 }
          if (List.range 44).any (fun i => tr.slotsAfterUpdate.types[i]! > 0 && tr.slotsAfterUpdate.times[i]! ≤ 0) then
            cov := { cov with expiries := cov.expiries + 1 }
          if after.held.stack < before.held.stack || (after.held.type == 0 && before.held.type != 0) then
            cov := { cov with consumptions := cov.consumptions + 1 }
          if after.held.type == 0 && before.held.type != 0 then cov := { cov with turnToAir := cov.turnToAir + 1 }
          if ctrl && tr.stats.noItems && before.use.itemAnimation == 0 then cov := { cov with cursedBlocks := cov.cursedBlocks + 1 }
          if showSlots after.slots != showSlots tr.slotsAfterCleanup then
            cov := { cov with drinks := cov.drinks + 1 }
            if let some it := potionItem? before.held.type then
              cov := { cov with perBuff := cov.perBuff.insert it.buffType (cov.perBuff.getD it.buffType 0 + 1) }
              if tr.slotsAfterCleanup.types.contains it.buffType then cov := { cov with refreshes := cov.refreshes + 1 }
              else if liveCount tr.slotsAfterCleanup == 44 then cov := { cov with evictions := cov.evictions + 1 }
              else cov := { cov with inserts := cov.inserts + 1 }
          for t in tr.slotsAfterUpdate.types do
            if t > 0 then cov := { cov with perBuff := cov.perBuff.insert (1000 + t) (cov.perBuff.getD (1000 + t) 0 + 1) }
          st := { st with player := after }
        else
          fails := fails + 1
          let (c, f, o) := cases.getD st.family (0, 0, 0)
          cases := cases.insert st.family (c, f + 1, o)
          if shown < maxShow then
            shown := shown + 1
            IO.println s!"FAIL case {st.id} {st.family} frame {ws.getD 2 ""}: {diffs[0]!}"
            IO.println s!"     native slots after ItemCheck {p.getD 6 ""}"
          st := { st with dead := true }
      continue
    -- ### direct AddBuff
    if line.startsWith "A " && st.kind == .addbuff then
      let type := (ws.getD 3 "0").toNat!
      let time := int (ws.getD 4 "0")
      let quiet := ws.getD 5 "" == "1"
      let dc := ws.getD 6 "" == "1"
      let im := ws.getD 7 "" == "1"
      let ctx : AddContext := { buffImmune := fun t => im && t == type, deadCellsPotionStation := dc }
      checks := bump checks "addbuff calls"
      if p.getD 1 "" != "ok" then nativeErrors := nativeErrors + 1; IO.println s!"NATIVE {line}"; st := { st with dead := true }; continue
      match addBuff ctx st.slots type time quiet with
      | .error e =>
        let (c, f, o) := cases.getD st.family (0, 0, 0)
        cases := cases.insert st.family (c, f, o + 1); oos := bump oos (reprStr e); st := { st with dead := true }
      | .ok s =>
        if showSlots s == p.getD 2 "" then
          if quiet then cov := { cov with quiet := cov.quiet + 1 }
          if im then cov := { cov with immuneIgnored := cov.immuneIgnored + 1 }
          if dc && extendedByPotionStation type && !quiet && !im then cov := { cov with potionStation := cov.potionStation + 1 }
          if !im then
            if st.slots.types.contains type then cov := { cov with refreshes := cov.refreshes + 1 }
            else if (List.range 44).all (fun i => st.slots.types[i]! != 0 && st.slots.times[i]! != 0) then
              cov := { cov with evictions := cov.evictions + 1 }
            else cov := { cov with inserts := cov.inserts + 1 }
          st := { st with slots := s }
        else
          fails := fails + 1
          let (c, f, o) := cases.getD st.family (0, 0, 0)
          cases := cases.insert st.family (c, f + 1, o)
          if shown < maxShow then
            shown := shown + 1
            IO.println s!"FAIL case {st.id} addbuff {line.take 60}\n  before {showSlots st.slots}\n  lean   {showSlots s}\n  native {p.getD 2 ""}"
          st := { st with dead := true }
      continue
    -- ### full-bar drink (one ItemCheck, no frame)
    if line.startsWith "D " && st.kind == .fulldrink then
      let dc := ws.getD 2 "" == "1"
      let pl := st.player
      checks := bump checks "fulldrink itemchecks"
      match itemCheck { deadCellsPotionStation := dc } false { pl.use with controlUseItem := true } pl.held pl.slots with
      | .error e =>
        let (c, f, o) := cases.getD st.family (0, 0, 0)
        cases := cases.insert st.family (c, f, o + 1); oos := bump oos (reprStr e)
      | .ok (u, h, s) =>
        let (nu, nh) := parseUse (words (p.getD 1 ""))
        if showUse u h == showUse nu nh && showSlots s == p.getD 2 "" && p.getD 3 "" == "0" then
          if liveCount pl.slots == 44 then cov := { cov with evictions := cov.evictions + 1 }
          else cov := { cov with inserts := cov.inserts + 1 }
          if dc then cov := { cov with potionStation := cov.potionStation + 1 }
        else
          fails := fails + 1
          let (c, f, o) := cases.getD st.family (0, 0, 0)
          cases := cases.insert st.family (c, f + 1, o)
          if shown < maxShow then
            shown := shown + 1
            IO.println s!"FAIL case {st.id} fulldrink\n  use lean {showUse u h} native {p.getD 1 ""}\n  before {showSlots pl.slots}\n  lean   {showSlots s}\n  native {p.getD 2 ""}"
      continue
  IO.println s!"header facts checked: {headerChecks}"
  for (k, (c, f, o)) in cases.toList.mergeSort (fun x y => x.1 ≤ y.1) do
    IO.println s!"{k}: cases {c} failed {f} outOfScope {o}"
  for (k, n) in checks.toList do IO.println s!"  {k}: {n}"
  for (k, n) in oos.toList do IO.println s!"  outOfScope {k}: {n}"
  IO.println s!"coverage: frames {cov.frames} drinks {cov.drinks} (insert {cov.inserts} refresh {cov.refreshes} full-bar eviction {cov.evictions}) expiryFrames {cov.expiries} immuneDeletes {cov.immuneDeletes} consumptions {cov.consumptions} turnToAir {cov.turnToAir} cursedBlockedPresses {cov.cursedBlocks} lights {cov.lights} pausedShineFrames {cov.pausedLights} potionStation {cov.potionStation} immuneIgnored {cov.immuneIgnored} quiet {cov.quiet}"
  let drunk := (cov.perBuff.toList.filter (·.1 < 1000)).mergeSort (fun x y => x.1 ≤ y.1)
  let live := (cov.perBuff.toList.filter (·.1 ≥ 1000)).mergeSort (fun x y => x.1 ≤ y.1)
  IO.println s!"drinks per buff: {drunk}"
  IO.println s!"live-slot frames per buff: {live.map fun (k, n) => (k - 1000, n)}"
  IO.println s!"native errors: {nativeErrors}"
  IO.println s!"TOTAL failures {fails}"
  return if fails == 0 && nativeErrors == 0 then 0 else 1
