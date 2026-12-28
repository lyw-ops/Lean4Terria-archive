import Lean.Data.Json
import Lean4Terria.OriginalPlayerEquipment
open Lean Lean4Terria OriginalPlayerEquipment
private def a (j : Json) := j.getArr?.toOption.getD #[]
private def n (j : Json) := j.getNat?.toOption.getD 0
private def b (j : Json) := j.getBool?.toOption.getD false
private def s (j : Json) := j.getStr?.toOption.getD ""
private def f := Json.getObjValD

/-- A native primitive as text: integers in decimal, booleans, floats as `f32:<bits>`. -/
private def canon (j : Json) : String :=
  match j with
  | .bool v => toString v
  | .str v => v
  | .num v => toString v.mantissa
  | other => other.compress

private def fb (x : Float32) : String := s!"f32:{x.toBits}"

/-- Every modelled field under its `Terraria.Player` name. -/
private def fields (e : Effects) : Array (String × String) := #[
  ("statDefense", toString e.statDefense), ("lifeRegen", toString e.lifeRegen), ("statLifeMax2", toString e.statLifeMax2),
  ("statManaMax2", toString e.statManaMax2), ("moveSpeed", fb e.moveSpeed), ("meleeSpeed", fb e.meleeSpeed),
  ("meleeDamage", fb e.meleeDamage), ("rangedDamage", fb e.rangedDamage), ("magicDamage", fb e.magicDamage),
  ("minionDamage", fb e.minionDamage), ("meleeCrit", toString e.meleeCrit), ("rangedCrit", toString e.rangedCrit),
  ("magicCrit", toString e.magicCrit), ("manaCost", fb e.manaCost), ("pickSpeed", fb e.pickSpeed),
  ("accRunSpeed", fb e.accRunSpeed), ("jumpSpeedBoost", fb e.jumpSpeedBoost), ("extraFall", toString e.extraFall),
  ("spikedBoots", toString e.spikedBoots), ("rocketBoots", toString e.rocketBoots),
  ("equipmentBasedLuckBonus", fb e.equipmentBasedLuckBonus), ("noKnockback", toString e.noKnockback),
  ("fireWalk", toString e.fireWalk), ("noFallDmg", toString e.noFallDmg), ("hasRaisableShield", toString e.hasRaisableShield),
  ("hasJumpOption_Cloud", toString e.hasJumpOption_Cloud), ("hasJumpOption_Blizzard", toString e.hasJumpOption_Blizzard),
  ("hasJumpOption_Sandstorm", toString e.hasJumpOption_Sandstorm), ("autoJump", toString e.autoJump),
  ("jumpBoost", toString e.jumpBoost), ("accFlipper", toString e.accFlipper), ("autoReuseGlove", toString e.autoReuseGlove),
  ("accDivingHelm", toString e.accDivingHelm), ("hasLuck_LuckyHorseshoe", toString e.hasLuck_LuckyHorseshoe),
  ("cactusThorns", toString e.cactusThorns), ("ashWoodBonus", toString e.ashWoodBonus), ("ammoCost80", toString e.ammoCost80),
  ("spaceGun", toString e.spaceGun), ("shadowArmor", toString e.shadowArmor), ("crimsonRegen", toString e.crimsonRegen),
  ("anglerSetSpawnReduction", toString e.anglerSetSpawnReduction), ("extraAccessorySlots", toString e.extraAccessorySlots)]

/-- Native fields that may change without being outputs of the module: the declared inputs, the
network bookkeeping of the luck bonus, and the purely visual copy of the rocket boots. -/
private def notOutputs : Array String :=
  #["hideVisibleAccessory", "extraAccessory", "luckNeedsSync", "lastEquipmentBasedLuckBonus", "vanityRocketBoots"]

private def equipmentOf (tick row : Json) : IO Equipment := do
  let mut armor : Array Slot := Array.replicate 20 {}
  for e in a (f tick "armor") do
    armor := armor.set! (n (a e)[0]!) (Slot.ofItem (n (a e)[1]!).toUInt16 (n (a e)[2]!).toUInt8)
  -- the original's own view of the slots before the update: type and prefix of every `armor` item
  let worn := (a (f row "worn")).map fun w => ((n (a w)[0]!), (n (a w)[1]!))
  unless worn == armor.map (fun slot => (slot.item.toNat, slot.prefixId.toNat)) do
    throw (IO.userError "the original realised other items than declared")
  let mut loadouts : Array Loadout := Array.replicate 3 {}
  for e in a (f tick "loadouts") do
    let k := n (a e)[0]!
    let slot : Slot := { item := (n (a e)[2]!).toUInt16, stack := 1, favorited := b (a e)[3]! }
    loadouts := loadouts.set! k { loadouts[k]! with armor := loadouts[k]!.armor.set! (n (a e)[1]!) slot }
  let hide := (a (f tick "hide")).foldl (fun flags e => flags.set! (n e) true) (Array.replicate 10 false)
  return { armor, loadouts, hideVisibleAccessory := hide, extraAccessory := b (f tick "extraAccessory") }

def main (args : List String) : IO Unit := do
  let [scenarios, native] := args | throw (IO.userError "usage: SCENARIOS.json NATIVE.json")
  let sc ← IO.ofExcept (Json.parse (← IO.FS.readFile scenarios))
  let d ← IO.ofExcept (Json.parse (← IO.FS.readFile native))
  unless s (f d "desktopSha256") == "d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0" do
    throw (IO.userError "not the desktop executable")
  let declared := a (f sc "timelines")
  let timelines := a (f d "timelines")
  unless declared.size == timelines.size do throw (IO.userError "timeline count")
  let mut exact := 0
  let mut flagged := 0
  let mut threw := 0
  let mut compared := 0
  let mut failed := 0
  for k in [:declared.size] do
    let spec := declared[k]!
    let tl := timelines[k]!
    let name := s (f spec "name")
    try
      unless s (f tl "name") == name do throw (IO.userError "timeline order")
      unless f tl "bareFailure" == Json.null do throw (IO.userError "the original threw on the empty player")
      let mode := n (f spec "gameMode")
      let context : Context := {
        expertMode := mode ≥ 1, masterMode := mode == 2, gameMenu := b (f spec "gameMenu")
        localPlayer := n (f spec "myPlayer") == 0
        statLifeMax := n (f spec "statLifeMax"), statManaMax := n (f spec "statManaMax") }
      unless (b (f tl "expertMode"), b (f tl "masterMode"), b (f tl "gameMenu")) == (context.expertMode, context.masterMode, context.gameMenu) do
        throw (IO.userError "the original's world mode is not the declared one")
      let bare := f tl "bare"
      let ticks := a (f spec "ticks")
      let rows := a (f tl "rows")
      unless ticks.size == rows.size do throw (IO.userError "tick count")
      for t in [:ticks.size] do
        let row := rows[t]!
        let tag := s!"{name} update {t}"
        let equipment ← equipmentOf ticks[t]! row
        -- declared values the buff step left between ResetEffects and UpdateEquips
        let pre := fun (field : String) => (f spec "pre").getObjVal? field |>.toOption
        let int := fun (field : String) (v : Int) => ((pre field).map fun j => (j.getInt?.toOption.getD 0)).getD v
        let flt := fun (field : String) (v : Float32) => ((pre field).map fun j => Float32.ofBits (n j).toUInt32).getD v
        let r := reset equipment context
        let start := { r with
          statDefense := int "statDefense" r.statDefense, lifeRegen := int "lifeRegen" r.lifeRegen
          meleeCrit := int "meleeCrit" r.meleeCrit, moveSpeed := flt "moveSpeed" r.moveSpeed
          meleeSpeed := flt "meleeSpeed" r.meleeSpeed, meleeDamage := flt "meleeDamage" r.meleeDamage
          rangedDamage := flt "rangedDamage" r.rangedDamage, magicDamage := flt "magicDamage" r.magicDamage
          minionDamage := flt "minionDamage" r.minionDamage, manaCost := flt "manaCost" r.manaCost
          pickSpeed := flt "pickSpeed" r.pickSpeed }
        let e := apply start equipment context
        if b (f row "rngMoved") then throw (IO.userError s!"{tag}: the original drew a random number")
        let set := if f row "set" == Json.null then none else some (s (f row "set"))
        unless e.armorSet == set do throw (IO.userError s!"{tag}: set Lean {repr e.armorSet}, original {repr set}")
        if f row "failure" != Json.null then
          -- the original threw inside the update in this fixture: only the set lookup above is compared
          unless !e.unsupported.isEmpty do throw (IO.userError s!"{tag}: the original threw on a state Lean calls supported")
          threw := threw + 1
          continue
        let diff := f row "diff"
        if e.unsupported.isEmpty then
          -- Lean claims everything worn is translated: every modelled field is equal, and the original
          -- changed nothing else
          for (field, value) in fields e do
            let original := if (diff.getObjVal? field).isOk then canon (a (f diff field))[1]! else canon (f bare field)
            unless value == original do throw (IO.userError s!"{tag}: {field} Lean {value}, original {original}")
            compared := compared + 1
          let modelled := (fields e).map (·.1)
          match diff with
          | .obj changed =>
            for (field, _) in changed.toArray do
              unless modelled.contains field || notOutputs.contains field do
                throw (IO.userError s!"{tag}: the original also changed {field} = {(f diff field).compress}")
          | _ => pure ()
          exact := exact + 1
        else
          if s (f spec "kind") == "exact" then
            throw (IO.userError s!"{tag}: declared fully supported, Lean reports {repr e.unsupported}")
          flagged := flagged + 1
      IO.println s!"PASS {name}: {ticks.size} updates"
    catch err =>
      failed := failed + 1
      IO.println s!"FIRST DIFFERENCE {name}: {err}"
  IO.println s!"EQUIPMENT {declared.size - failed} timelines pass / {failed} fail; {exact} updates fully supported and equal in all {compared} field comparisons with nothing else changed; {flagged} updates reported as unsupported with the same set lookup; {threw} updates where the original threw in the fixture (set lookup only)"
  if failed > 0 then throw (IO.userError "differences")
