import Lean.Data.Json
import Generated.ItemDefaults

/-! GENERATED check for `Generated.ItemDefaults`: every 1th id of the corpus, every exported field. -/
open Lean

def corpusLines (path : String) : IO (Array String) := do
  unless path.endsWith ".gz" do return (← IO.FS.lines path)
  let child ← IO.Process.spawn { cmd := "/usr/bin/gzip", args := #["-dc", "--", path], stdin := .null, stdout := .piped }
  let mut out : Array String := #[]
  repeat
    let l ← child.stdout.getLine
    if l.isEmpty then break
    out := out.push ((l.replace "\n" "").replace "\r" "")
  let rc ← child.wait
  unless rc == 0 do throw (IO.userError s!"gzip -dc {path} exited {rc}")
  return out

def checkOne (rec : Json) : Except String String := do
  let input := rec.getObjValD "in"
  if !(input.getObjValD "schema").isNull then return "schema"
  let id := (input.getObjValD "id").getInt?.toOption.getD 0
  match Generated.ItemDefaults.get? id, (rec.getObjValD "throws").isNull with
  | none, false => return "threw"
  | some _, false => throw s!"id {id}: original threw, Lean has a row"
  | none, true => throw s!"id {id}: Lean has no row"
  | some r, true =>
      if id % 1 != 0 then return "skipped"
      let f := (rec.getObjValD "out").getObjValD "f"
      let a : Int := r.«type».toInt
      let b : Int := (match (f.getObjValD "type").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "type").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field type: Lean {a} native {b}"
      let a : Int := r.damage.toInt
      let b : Int := (match (f.getObjValD "damage").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "damage").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field damage: Lean {a} native {b}"
      let a : Int := r.crit.toInt
      let b : Int := (match (f.getObjValD "crit").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "crit").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field crit: Lean {a} native {b}"
      let a : Int := (r.knockBack.toBits.toNat : Int)
      let b : Int := (match (f.getObjValD "knockBack").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "knockBack").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field knockBack: Lean {a} native {b}"
      let a : Int := r.useTime.toInt
      let b : Int := (match (f.getObjValD "useTime").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "useTime").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field useTime: Lean {a} native {b}"
      let a : Int := r.useAnimation.toInt
      let b : Int := (match (f.getObjValD "useAnimation").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "useAnimation").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field useAnimation: Lean {a} native {b}"
      let a : Int := r.useStyle.toInt
      let b : Int := (match (f.getObjValD "useStyle").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "useStyle").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field useStyle: Lean {a} native {b}"
      let a : Int := r.reuseDelay.toInt
      let b : Int := (match (f.getObjValD "reuseDelay").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "reuseDelay").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field reuseDelay: Lean {a} native {b}"
      let a : Int := (if r.autoReuse then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "autoReuse").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "autoReuse").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field autoReuse: Lean {a} native {b}"
      let a : Int := (if r.useTurn then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "useTurn").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "useTurn").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field useTurn: Lean {a} native {b}"
      let a : Int := r.shoot.toInt
      let b : Int := (match (f.getObjValD "shoot").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "shoot").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field shoot: Lean {a} native {b}"
      let a : Int := (r.shootSpeed.toBits.toNat : Int)
      let b : Int := (match (f.getObjValD "shootSpeed").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "shootSpeed").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field shootSpeed: Lean {a} native {b}"
      let a : Int := r.useAmmo.toInt
      let b : Int := (match (f.getObjValD "useAmmo").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "useAmmo").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field useAmmo: Lean {a} native {b}"
      let a : Int := r.ammo.toInt
      let b : Int := (match (f.getObjValD "ammo").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "ammo").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field ammo: Lean {a} native {b}"
      let a : Int := (if r.notAmmo then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "notAmmo").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "notAmmo").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field notAmmo: Lean {a} native {b}"
      let a : Int := r.mana.toInt
      let b : Int := (match (f.getObjValD "mana").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "mana").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field mana: Lean {a} native {b}"
      let a : Int := r.width.toInt
      let b : Int := (match (f.getObjValD "width").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "width").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field width: Lean {a} native {b}"
      let a : Int := r.height.toInt
      let b : Int := (match (f.getObjValD "height").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "height").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field height: Lean {a} native {b}"
      let a : Int := r.maxStack.toInt
      let b : Int := (match (f.getObjValD "maxStack").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "maxStack").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field maxStack: Lean {a} native {b}"
      let a : Int := r.value.toInt
      let b : Int := (match (f.getObjValD "value").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "value").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field value: Lean {a} native {b}"
      let a : Int := r.rare.toInt
      let b : Int := (match (f.getObjValD "rare").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "rare").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field rare: Lean {a} native {b}"
      let a : Int := (if r.consumable then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "consumable").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "consumable").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field consumable: Lean {a} native {b}"
      let a : Int := (if r.melee then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "melee").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "melee").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field melee: Lean {a} native {b}"
      let a : Int := (if r.ranged then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "ranged").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "ranged").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field ranged: Lean {a} native {b}"
      let a : Int := (if r.magic then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "magic").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "magic").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field magic: Lean {a} native {b}"
      let a : Int := (if r.summon then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "summon").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "summon").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field summon: Lean {a} native {b}"
      let a : Int := (if r.noMelee then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "noMelee").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "noMelee").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field noMelee: Lean {a} native {b}"
      let a : Int := (if r.noUseGraphic then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "noUseGraphic").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "noUseGraphic").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field noUseGraphic: Lean {a} native {b}"
      let a : Int := (if r.channel then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "channel").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "channel").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field channel: Lean {a} native {b}"
      let a : Int := r.createTile.toInt
      let b : Int := (match (f.getObjValD "createTile").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "createTile").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field createTile: Lean {a} native {b}"
      let a : Int := r.createWall.toInt
      let b : Int := (match (f.getObjValD "createWall").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "createWall").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field createWall: Lean {a} native {b}"
      let a : Int := r.placeStyle.toInt
      let b : Int := (match (f.getObjValD "placeStyle").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "placeStyle").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field placeStyle: Lean {a} native {b}"
      let a : Int := r.pick.toInt
      let b : Int := (match (f.getObjValD "pick").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "pick").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field pick: Lean {a} native {b}"
      let a : Int := r.axe.toInt
      let b : Int := (match (f.getObjValD "axe").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "axe").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field axe: Lean {a} native {b}"
      let a : Int := r.hammer.toInt
      let b : Int := (match (f.getObjValD "hammer").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "hammer").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field hammer: Lean {a} native {b}"
      let a : Int := r.tileBoost.toInt
      let b : Int := (match (f.getObjValD "tileBoost").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "tileBoost").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field tileBoost: Lean {a} native {b}"
      let a : Int := r.healLife.toInt
      let b : Int := (match (f.getObjValD "healLife").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "healLife").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field healLife: Lean {a} native {b}"
      let a : Int := r.healMana.toInt
      let b : Int := (match (f.getObjValD "healMana").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "healMana").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field healMana: Lean {a} native {b}"
      let a : Int := (if r.potion then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "potion").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "potion").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field potion: Lean {a} native {b}"
      let a : Int := r.buffType.toInt
      let b : Int := (match (f.getObjValD "buffType").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "buffType").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field buffType: Lean {a} native {b}"
      let a : Int := r.buffTime.toInt
      let b : Int := (match (f.getObjValD "buffTime").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "buffTime").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field buffTime: Lean {a} native {b}"
      let a : Int := r.defense.toInt
      let b : Int := (match (f.getObjValD "defense").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "defense").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field defense: Lean {a} native {b}"
      let a : Int := r.headSlot.toInt
      let b : Int := (match (f.getObjValD "headSlot").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "headSlot").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field headSlot: Lean {a} native {b}"
      let a : Int := r.bodySlot.toInt
      let b : Int := (match (f.getObjValD "bodySlot").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "bodySlot").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field bodySlot: Lean {a} native {b}"
      let a : Int := r.legSlot.toInt
      let b : Int := (match (f.getObjValD "legSlot").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "legSlot").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field legSlot: Lean {a} native {b}"
      let a : Int := (if r.accessory then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "accessory").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "accessory").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field accessory: Lean {a} native {b}"
      let a : Int := (if r.vanity then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "vanity").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "vanity").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field vanity: Lean {a} native {b}"
      let a : Int := r.holdStyle.toInt
      let b : Int := (match (f.getObjValD "holdStyle").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "holdStyle").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field holdStyle: Lean {a} native {b}"
      let a : Int := (r.scale.toBits.toNat : Int)
      let b : Int := (match (f.getObjValD "scale").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "scale").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field scale: Lean {a} native {b}"
      let a : Int := (if r.material then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "material").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "material").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field material: Lean {a} native {b}"
      return "rows"

def main (args : List String) : IO UInt32 := do
  for path in args do
    let mut counts : Std.HashMap String Nat := {}
    for line in (← corpusLines path) do
      if line.all Char.isWhitespace then continue
      let rec ← IO.ofExcept (Json.parse line)
      match checkOne rec with
      | .ok k => counts := counts.insert k (counts.getD k 0 + 1)
      | .error e =>
        IO.eprintln s!"FIRST MISMATCH {e}"
        return 1
    let rows := counts.getD "rows" 0
    let skipped := counts.getD "skipped" 0
    let threw := counts.getD "threw" 0
    IO.println s!"PASS Item defaults: rows {rows} checked x 50 fields, skipped {skipped}, threw {threw}"
  return 0
