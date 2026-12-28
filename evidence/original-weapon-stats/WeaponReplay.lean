import Lean.Data.Json
import Lean4Terria.OriginalWeaponStats
open Lean Lean4Terria OriginalWeaponStats OriginalPlayerEquipment

/-! Replay of the native captures against `OriginalWeaponStats`.
usage: weaponreplay SURVEY SWEEP_SCEN SWEEP_NATIVE PREFIX_SCEN PREFIX_NATIVE STATS_SCEN STATS_NATIVE
Stops at the first difference (exit 1, line `FIRST DIFFERENCE`); prints counters otherwise. -/

private def arr (j : Json) : Array Json := j.getArr?.toOption.getD #[]
private def int (j : Json) : Int := j.getInt?.toOption.getD 0
private def isT (j : Json) : Bool := j.getBool?.toOption.getD false
private def str (j : Json) : String := j.getStr?.toOption.getD ""
private def fld := Json.getObjValD
/-- Native `f32:<bits>` text or plain number -> raw bits. -/
private def bits (j : Json) : UInt32 :=
  match j.getStr? with
  | .ok t => (t.drop 4).toNat!.toUInt32
  | .error _ => (int j).toNat.toUInt32

private structure Count where
  checks : Nat := 0

private abbrev M := StateT Count (ExceptT String IO)

private def check (what : String) (ok : Bool) (detail : Unit → String := fun _ => "") : M Unit := do
  modify fun c => { c with checks := c.checks + 1 }
  unless ok do throw s!"{what}: {detail ()}"

private def fb (x : Float32) : String := s!"f32:{x.toBits}"

private def rngHash (rng : UnifiedRandom) : UInt64 := Id.run do
  let (table, index) := rng.state
  let mut h : UInt64 := 14695981039346656037
  let mix (h : UInt64) (v : UInt32) : UInt64 := Id.run do
    let mut h := h
    for k in [:4] do
      h := (h ^^^ ((v >>> (8 * k.toUInt32)) &&& 255).toUInt64) * 1099511628211
    return h
  for v in table do
    h := mix h v.toUInt32
  h := mix h index.toUInt32
  return h

/-- The fields the original's `GetRollablePrefixes`-based tables and the item records share. -/
private def itemRow (item : Item) : Array String := #[
  toString item.type.toNat, toString item.damage, toString item.useAnimation, toString item.useTime, toString item.reuseDelay,
  toString item.mana, fb item.knockBack, fb item.scale, fb item.shootSpeed, toString item.crit, toString item.bonusTagDamage,
  toString item.armorPenetration, toString item.rare, toString item.value, toString item.prefixId.toNat]

private def nativeRow (row : Array Json) : Array String :=
  row.map fun j => match j.getStr? with | .ok t => t | .error _ => toString (int j)

private def withOverrides (item : Item) (set : Json) : Item :=
  (set.getObj?.toOption.map (fun obj => obj.toList.foldl (init := item) fun item (key, value) =>
    match key with
    | "damage" => { item with damage := int value }
    | "useAnimation" => { item with useAnimation := int value }
    | "useTime" => { item with useTime := int value }
    | "reuseDelay" => { item with reuseDelay := int value }
    | "mana" => { item with mana := int value }
    | "knockBack" => { item with knockBack := Float32.ofBits (bits value) }
    | "value" => { item with value := int value }
    | "rare" => { item with rare := int value }
    | "crit" => { item with crit := int value }
    | "bonusTagDamage" => { item with bonusTagDamage := int value }
    | "armorPenetration" => { item with armorPenetration := int value }
    | _ => item)).getD item

/-- The probe stats of the survey: nine floats by name. -/
private def probeStats (probe : Json) : Stats :=
  let g := fun name => Float32.ofBits (bits (fld probe name))
  {
    rangedDamage := g "rangedDamage", meleeDamage := g "meleeDamage", magicDamage := g "magicDamage", minionDamage := g "minionDamage",
    rangedMultDamage := g "rangedMultDamage", arrowDamageAdditiveStack := g "arrowDamageAdditiveStack", arrowDamage := g "arrowDamage",
    bulletDamage := g "bulletDamage", rocketDamage := g "rocketDamage" }

private def survey (path : String) : M Unit := do
  let doc ← match Json.parse (← IO.FS.readFile path) with | .ok d => pure d | .error e => throw s!"survey json: {e}"
  let probes := (arr (fld doc "probeVals")).map probeStats
  for entry in arr (fld doc "items") do
    let id := (int (fld entry "id")).toNat
    let row := fld entry "row"
    let some item := Item.base id.toUInt16 | throw s!"no base item {id}"
    check s!"item {id}" (itemRow item == nativeRow #[fld row "type", fld row "damage", fld row "useAnimation", fld row "useTime",
        fld row "reuseDelay", fld row "mana", fld row "knockBack", fld row "scale", fld row "shootSpeed", fld row "crit",
        fld row "bonusTagDamage", fld row "armorPenetration", fld row "rare", fld row "value", fld row "prefix"])
      fun _ => s!"{itemRow item} vs {row.compress}"
    check s!"item {id} flags" (item.melee == isT (fld row "melee") && item.ranged == isT (fld row "ranged") &&
        item.magic == isT (fld row "magic") && item.summon == isT (fld row "summon") && item.accessory == isT (fld row "accessory") &&
        item.vanity == isT (fld row "vanity") && item.useAmmo == int (fld row "useAmmo") && item.ammo == int (fld row "ammo")) fun _ => "flags"
    check s!"item {id} pool" (item.pool == (let p := int (fld entry "pool"); if p < 0 then none else some p.toNat)) fun _ => "pool"
    -- the damage factor under two distinctive players, read from the original's own method
    for (stats, native) in probes.zip (arr (fld entry "mults")) do
      check s!"item {id} multiplier" (fb (weaponDamageMultiplier stats item) == str native) fun _ => s!"{fb (weaponDamageMultiplier stats item)} vs {native}"
  -- prefix pools
  for (pool, native) in (arr (fld doc "pools")).zipIdx.map (fun (p, i) => (Tables.pools[i]!, p)) do
    check "pool" (pool.map toString == (arr (fld native "ids")).map fun j => toString (int j)) fun _ => s!"{pool}"
  -- TryGetPrefixStatMultipliersForItem on a heavy item: every id from -3 to 300
  let some heavy := Item.base 3507 | throw "no sword"
  let heavy := { heavy with damage := 1000, useAnimation := 1000, mana := 1000, knockBack := Float32.ofBits (bits (Json.str "f32:1148846080")) }
  for row in arr (fld doc "table") do
    let pre := int (fld row "pre")
    let outs := arr (fld row "o")
    match tryMultipliers heavy pre with
    | none => check s!"try {pre}" (!isT (fld row "ok")) fun _ => "rejected here, accepted natively"
    | some (m, value) =>
      check s!"try {pre} ok" (isT (fld row "ok")) fun _ => "accepted here, rejected natively"
      let mine := #[fb m.dmg, fb m.kb, fb m.useTime, fb m.scale, fb m.shootSpeed, fb m.mana, toString m.crit, toString m.tag, toString m.armorPen, fb value]
      check s!"try {pre} outputs" (mine == nativeRow outs) fun _ => s!"{mine} vs {outs.map (·.compress)}"

private def sweep (scen native : String) : M Unit := do
  let sc ← match Json.parse (← IO.FS.readFile scen) with | .ok d => pure d | .error e => throw s!"sweep scenarios: {e}"
  let nat ← match Json.parse (← IO.FS.readFile native) with | .ok d => pure d | .error e => throw s!"sweep native: {e}"
  let distractors := (arr (fld sc "distractors")).map fun j => Float32.ofBits (bits j)
  let d := fun k => distractors[k]!
  let some base := Item.base 3507 | throw "no sword"
  let natDamage := arr (fld nat "damage")
  let mut index := 0
  for c in arr (fld sc "damage") do
    let cls := str (c.getArrVal? 0 |>.toOption.getD Json.null)
    let cells := arr c
    let damage := int cells[2]!
    let a := Float32.ofBits (bits cells[3]!)
    let b := Float32.ofBits (bits cells[4]!)
    let cc := Float32.ofBits (bits cells[5]!)
    let e := Float32.ofBits (bits cells[6]!)
    let stats : Stats := { meleeDamage := (d 0), rangedDamage := (d 1), magicDamage := (d 2), minionDamage := (d 3) }
    let stats := { stats with rangedMultDamage := (d 0), arrowDamageAdditiveStack := (d 1), arrowDamage := (d 2) }
    let stats := { stats with bulletDamage := (d 3), rocketDamage := (d 0) }
    let item : Item := { base with
      damage, melee := cls == "melee", ranged := ["plain", "bow", "gun", "spec"].contains cls,
      magic := cls == "magic", summon := cls == "summon", useAmmo := int cells[1]!,
      rangedKind := match cls with | "bow" => .arrow | "gun" => .bullet | "spec" => .specialist | _ => .plain }
    let stats := match cls with
      | "melee" => { stats with meleeDamage := a }
      | "magic" => { stats with magicDamage := a }
      | "summon" => { stats with minionDamage := a }
      | "plain" => { stats with rangedDamage := a }
      | "gun" => { stats with rangedDamage := a, bulletDamage := b }
      | "spec" => { stats with rangedDamage := a, rocketDamage := b }
      | "bow" => { stats with rangedDamage := a, rangedMultDamage := b, arrowDamageAdditiveStack := cc, arrowDamage := e }
      | _ => stats
    let mine := weaponDamage stats item
    let natD := int natDamage[index]!
    check "damage case" (mine == natD) fun _ => s!"case {index} {c.compress}: {mine} vs {natD}"
    index := index + 1
  check "damage count" (index == natDamage.size) fun _ => s!"{index} vs {natDamage.size}"
  let natKb := arr (fld nat "kb")
  let mut k := 0
  for c in arr (fld sc "kb") do
    let cells := arr c
    let item : Item := { base with melee := isT cells[0]!, ranged := isT cells[1]!, summon := isT cells[2]! }
    let stats : Stats := {
      minionKB := Float32.ofBits (bits cells[3]!), kbGlove := isT cells[4]!, kbBuff := isT cells[5]!,
      shroomiteStealth := isT cells[6]!, setVortex := isT cells[7]!, stealth := Float32.ofBits (bits cells[8]!) }
    let mine := (weaponKnockback stats item (Float32.ofBits (bits cells[9]!))).toBits
    check s!"knockback case {k}" (mine.toNat == (int natKb[k]!).toNat) fun _ => s!"{mine} vs {natKb[k]!.compress} for {c.compress}"
    k := k + 1
  check "knockback count" (k == natKb.size) fun _ => s!"{k} vs {natKb.size}"
  let natCrit := arr (fld nat "crit")
  let stats : Stats := { meleeCrit := 11, rangedCrit := 22, magicCrit := 33 }
  let mut q := 0
  for c in arr (fld sc "crit") do
    let cells := arr c
    let item : Item := { base with melee := isT cells[0]!, ranged := isT cells[1]!, magic := isT cells[2]! }
    check s!"crit case {q}" (weaponCrit stats item == int natCrit[q]!) fun _ => "crit"
    q := q + 1

private def prefixReplay (scen native : String) : M Unit := do
  let sc ← match Json.parse (← IO.FS.readFile scen) with | .ok d => pure d | .error e => throw s!"prefix scenarios: {e}"
  let nat ← match Json.parse (← IO.FS.readFile native) with | .ok d => pure d | .error e => throw s!"prefix native: {e}"
  let natTimelines := arr (fld nat "timelines")
  let timelines := arr (fld sc "timelines")
  check "timeline count" (timelines.size == natTimelines.size) fun _ => s!"{timelines.size} vs {natTimelines.size}"
  for (tl, ntl) in timelines.zip natTimelines do
    let name := str (fld tl "name")
    let mut rng := UnifiedRandom.seed (int (fld tl "seed"))
    let nrows := arr (fld ntl "rows")
    let steps := arr (fld tl "steps")
    check s!"{name} rows" (steps.size == nrows.size) fun _ => "row count"
    let mut i := 0
    for step in steps do
      let row := nrows[i]!
      i := i + 1
      let type := (int (fld step "type")).toNat.toUInt16
      let pre := int (fld step "pre")
      let some base := Item.base type | throw s!"{name}: no base item {type}"
      let item := withOverrides base (fld step "set")
      let some r := item.prefix? pre rng | throw s!"{name} step {i}: prefix? answered none for {pre}"
      rng := r.rng
      let where_ := s!"{name} step {i} (type {type}, prefix {pre})"
      check s!"{where_} return" (r.ok == isT (fld row "ok")) fun _ => s!"{r.ok} vs {isT (fld row "ok")}"
      check s!"{where_} fields" (itemRow r.item == nativeRow (arr (fld row "after"))) fun _ => s!"{itemRow r.item} vs {(arr (fld row "after")).map (·.compress)}"
      check s!"{where_} other fields" ((arr (fld row "extra")).isEmpty) fun _ => s!"native moved {(fld row "extra").compress}"
      check s!"{where_} rng" (toString (rngHash rng) == str (fld row "rng")) fun _ => s!"{rngHash rng} vs {str (fld row "rng")}"

private def statsReplay (scen native : String) : M Unit := do
  let sc ← match Json.parse (← IO.FS.readFile scen) with | .ok d => pure d | .error e => throw s!"stats scenarios: {e}"
  let nat ← match Json.parse (← IO.FS.readFile native) with | .ok d => pure d | .error e => throw s!"stats native: {e}"
  let tl := (arr (fld sc "timelines"))[0]!
  let rows := arr (fld ((arr (fld nat "timelines"))[0]!) "rows")
  let mut skipped := 0
  let mut i := 0
  for tick in arr (fld tl "ticks") do
    let row := rows[i]!
    i := i + 1
    let where_ := s!"stats tick {i}"
    check s!"{where_} native update" (fld row "stepFailure" == Json.null) fun _ => s!"native threw {(fld row "stepFailure").compress}"
    let mut rng := UnifiedRandom.seed (int (fld tick "seed"))
    let mut armor : Array Slot := Array.replicate 20 {}
    for e in arr (fld tick "armor") do
      let cells := arr e
      let slot := (int cells[0]!).toNat
      let type := (int cells[1]!).toNat.toUInt16
      let pre := int cells[2]!
      let some base := Item.base type | throw s!"{where_}: no base item {type}"
      let some r := (if pre == 0 then some { ok := false, item := base, rng : PrefixResult } else base.prefix? pre rng) | throw s!"{where_}: none"
      rng := r.rng
      armor := armor.set! slot (Slot.ofItem type r.item.prefixId)
    let worn := armor.map fun slot => #[toString slot.item.toNat, toString slot.prefixId.toNat]
    check s!"{where_} worn items" (worn == (arr (fld row "worn")).map fun w => (arr w).map fun x => toString (int x)) fun _ => s!"{worn} vs {(fld row "worn").compress}"
    -- the weapon
    let wcells := arr (fld tick "weapon")
    let wtype := (int wcells[0]!).toNat.toUInt16
    let wpre := int wcells[1]!
    let some wbase := Item.base wtype | throw s!"{where_}: no weapon"
    let some wr := (if wpre == 0 then some { ok := false, item := wbase, rng : PrefixResult } else wbase.prefix? wpre rng) | throw s!"{where_}: weapon none"
    let weapon := wr.item
    check s!"{where_} weapon return" (wr.ok == isT (fld row "weaponOk")) fun _ => "weaponOk"
    let wn := fld row "weapon"
    check s!"{where_} weapon fields" (itemRow weapon == nativeRow #[fld wn "type", fld wn "damage", fld wn "useAnimation", fld wn "useTime",
        fld wn "reuseDelay", fld wn "mana", fld wn "knockBack", fld wn "scale", fld wn "shootSpeed", fld wn "crit", fld wn "bonusTagDamage",
        fld wn "armorPenetration", fld wn "rare", fld wn "value", fld wn "prefix"]) fun _ => s!"{itemRow weapon} vs {wn.compress}"
    -- equipment -> effects -> stats
    let equipment : Equipment := { armor }
    let effects := update equipment
    if !effects.unsupported.isEmpty then
      let parts := arr (fld tick "parts")
      if parts.isEmpty then
        skipped := skipped + 1
        continue
      -- unsupported pieces keep their own, untranslated effects. The crit fields of the whole must equal the
      -- native sum of the pieces worn alone (over the base of 4) plus what this module adds (set bonus).
      let pv := fld row "player"
      let base : Int := 4
      let lean := Stats.ofEffects effects
      let sum := fun (name : String) => parts.foldl (init := (0 : Int)) fun acc k => acc + (int (fld (fld rows[(int k).toNat]! "player") name) - base)
      check s!"{where_} melee crit parts" (lean.meleeCrit - base + sum "meleeCrit" + base == int (fld pv "meleeCrit")) fun _ => s!"{lean.meleeCrit} + {sum "meleeCrit"} vs {(fld pv "meleeCrit").compress}"
      check s!"{where_} ranged crit parts" (lean.rangedCrit - base + sum "rangedCrit" + base == int (fld pv "rangedCrit")) fun _ => s!"{lean.rangedCrit} + {sum "rangedCrit"} vs {(fld pv "rangedCrit").compress}"
      check s!"{where_} magic crit parts" (lean.magicCrit - base + sum "magicCrit" + base == int (fld pv "magicCrit")) fun _ => s!"{lean.magicCrit} + {sum "magicCrit"} vs {(fld pv "magicCrit").compress}"
      continue
    let mut stats := Stats.ofEffects effects
    for (key, value) in ((fld tick "over").getObj?.toOption.map (·.toList)).getD [] do
      let g := Float32.ofBits (bits value)
      stats := match key with
        | "rangedMultDamage" => { stats with rangedMultDamage := g }
        | "arrowDamageAdditiveStack" => { stats with arrowDamageAdditiveStack := g }
        | "arrowDamage" => { stats with arrowDamage := g }
        | "bulletDamage" => { stats with bulletDamage := g }
        | "rocketDamage" => { stats with rocketDamage := g }
        | "minionKB" => { stats with minionKB := g }
        | "stealth" => { stats with stealth := g }
        | "kbGlove" => { stats with kbGlove := isT value }
        | "kbBuff" => { stats with kbBuff := isT value }
        | "shroomiteStealth" => { stats with shroomiteStealth := isT value }
        | "setVortex" => { stats with setVortex := isT value }
        | _ => stats
    let pv := fld row "player"
    let mine := #[("meleeDamage", fb stats.meleeDamage), ("rangedDamage", fb stats.rangedDamage), ("magicDamage", fb stats.magicDamage),
      ("minionDamage", fb stats.minionDamage), ("meleeCrit", toString stats.meleeCrit), ("rangedCrit", toString stats.rangedCrit),
      ("magicCrit", toString stats.magicCrit), ("rangedMultDamage", fb stats.rangedMultDamage),
      ("arrowDamage", fb stats.arrowDamage), ("arrowDamageAdditiveStack", fb stats.arrowDamageAdditiveStack),
      ("bulletDamage", fb stats.bulletDamage), ("rocketDamage", fb stats.rocketDamage), ("minionKB", fb stats.minionKB),
      ("kbGlove", toString stats.kbGlove), ("kbBuff", toString stats.kbBuff), ("shroomiteStealth", toString stats.shroomiteStealth),
      ("setVortex", toString stats.setVortex), ("stealth", fb stats.stealth)]
    for (key, text) in mine do
      let n := fld pv key
      let natText := match n.getStr?, n.getBool? with | .ok t, _ => t | _, .ok b => toString b | _, _ => toString (int n)
      check s!"{where_} player {key}" (natText == text) fun _ => s!"{text} vs {natText}"
    check s!"{where_} damage" (weaponDamage stats weapon == int (fld row "damage")) fun _ => s!"{weaponDamage stats weapon} vs {(fld row "damage").compress}"
    check s!"{where_} crit" (weaponCrit stats weapon == int (fld row "crit")) fun _ => "crit"
    check s!"{where_} multiplier" (fb (weaponDamageMultiplier stats weapon) == str (fld row "mult")) fun _ => "mult"
    for (arg, out) in (arr (fld tick "kb")).zip (arr (fld row "kb")) do
      let o := arr out
      let mineKb := weaponKnockback stats weapon (Float32.ofBits (bits arg))
      check s!"{where_} knockback" (fb mineKb == str o[1]!) fun _ => s!"{fb mineKb} vs {o[1]!.compress}"
  IO.println s!"stats ticks: {i}, unsupported equipment skipped: {skipped}"

def main (args : List String) : IO UInt32 := do
  match args with
  | [surveyPath, sweepScen, sweepNative, prefixScen, prefixNative, statsScen, statsNative] =>
    let sections : List (String × M Unit) := [
      ("survey", survey surveyPath), ("sweep", sweep sweepScen sweepNative),
      ("prefix", prefixReplay prefixScen prefixNative), ("stats", statsReplay statsScen statsNative)]
    for (name, action) in sections do
      match ← (action.run {}).run with
      | .ok ((), count) => IO.println s!"{name}: {count.checks} comparisons, all equal"
      | .error e =>
        IO.println s!"FIRST DIFFERENCE in {name}: {e}"
        return 1
    return 0
  | _ => IO.eprintln "usage: weaponreplay SURVEY SWEEP_SCEN SWEEP_NATIVE PREFIX_SCEN PREFIX_NATIVE STATS_SCEN STATS_NATIVE"; return 2
