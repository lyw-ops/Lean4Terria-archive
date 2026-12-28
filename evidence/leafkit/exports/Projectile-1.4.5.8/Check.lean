import Lean.Data.Json
import Generated.ProjectileDefaults

/-! GENERATED check for `Generated.ProjectileDefaults`: every 1th id of the corpus, every exported field. -/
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
  match Generated.ProjectileDefaults.get? id, (rec.getObjValD "throws").isNull with
  | none, false => return "threw"
  | some _, false => throw s!"id {id}: original threw, Lean has a row"
  | none, true => throw s!"id {id}: Lean has no row"
  | some r, true =>
      if id % 1 != 0 then return "skipped"
      let f := (rec.getObjValD "out").getObjValD "f"
      let a : Int := r.«type».toInt
      let b : Int := (match (f.getObjValD "type").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "type").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field type: Lean {a} native {b}"
      let a : Int := r.aiStyle.toInt
      let b : Int := (match (f.getObjValD "aiStyle").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "aiStyle").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field aiStyle: Lean {a} native {b}"
      let a : Int := r.width.toInt
      let b : Int := (match (f.getObjValD "width").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "width").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field width: Lean {a} native {b}"
      let a : Int := r.height.toInt
      let b : Int := (match (f.getObjValD "height").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "height").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field height: Lean {a} native {b}"
      let a : Int := (if r.friendly then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "friendly").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "friendly").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field friendly: Lean {a} native {b}"
      let a : Int := (if r.hostile then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "hostile").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "hostile").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field hostile: Lean {a} native {b}"
      let a : Int := r.penetrate.toInt
      let b : Int := (match (f.getObjValD "penetrate").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "penetrate").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field penetrate: Lean {a} native {b}"
      let a : Int := r.maxPenetrate.toInt
      let b : Int := (match (f.getObjValD "maxPenetrate").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "maxPenetrate").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field maxPenetrate: Lean {a} native {b}"
      let a : Int := r.timeLeft.toInt
      let b : Int := (match (f.getObjValD "timeLeft").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "timeLeft").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field timeLeft: Lean {a} native {b}"
      let a : Int := (if r.tileCollide then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "tileCollide").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "tileCollide").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field tileCollide: Lean {a} native {b}"
      let a : Int := (if r.ignoreWater then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "ignoreWater").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "ignoreWater").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field ignoreWater: Lean {a} native {b}"
      let a : Int := r.extraUpdates.toInt
      let b : Int := (match (f.getObjValD "extraUpdates").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "extraUpdates").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field extraUpdates: Lean {a} native {b}"
      let a : Int := (r.light.toBits.toNat : Int)
      let b : Int := (match (f.getObjValD "light").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "light").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field light: Lean {a} native {b}"
      let a : Int := r.alpha.toInt
      let b : Int := (match (f.getObjValD "alpha").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "alpha").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field alpha: Lean {a} native {b}"
      let a : Int := (r.scale.toBits.toNat : Int)
      let b : Int := (match (f.getObjValD "scale").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "scale").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field scale: Lean {a} native {b}"
      let a : Int := (if r.arrow then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "arrow").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "arrow").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field arrow: Lean {a} native {b}"
      let a : Int := (if r.ranged then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "ranged").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "ranged").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field ranged: Lean {a} native {b}"
      let a : Int := (if r.magic then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "magic").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "magic").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field magic: Lean {a} native {b}"
      let a : Int := (if r.melee then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "melee").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "melee").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field melee: Lean {a} native {b}"
      let a : Int := (if r.minion then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "minion").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "minion").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field minion: Lean {a} native {b}"
      let a : Int := (r.minionSlots.toBits.toNat : Int)
      let b : Int := (match (f.getObjValD "minionSlots").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "minionSlots").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field minionSlots: Lean {a} native {b}"
      let a : Int := (if r.usesLocalNPCImmunity then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "usesLocalNPCImmunity").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "usesLocalNPCImmunity").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field usesLocalNPCImmunity: Lean {a} native {b}"
      let a : Int := r.localNPCHitCooldown.toInt
      let b : Int := (match (f.getObjValD "localNPCHitCooldown").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "localNPCHitCooldown").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field localNPCHitCooldown: Lean {a} native {b}"
      let a : Int := (if r.usesIDStaticNPCImmunity then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "usesIDStaticNPCImmunity").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "usesIDStaticNPCImmunity").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field usesIDStaticNPCImmunity: Lean {a} native {b}"
      let a : Int := r.idStaticNPCHitCooldown.toInt
      let b : Int := (match (f.getObjValD "idStaticNPCHitCooldown").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "idStaticNPCHitCooldown").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field idStaticNPCHitCooldown: Lean {a} native {b}"
      let a : Int := (if r.ownerHitCheck then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "ownerHitCheck").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "ownerHitCheck").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field ownerHitCheck: Lean {a} native {b}"
      let a : Int := (if r.hide then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "hide").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "hide").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field hide: Lean {a} native {b}"
      let a : Int := (if r.netImportant then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "netImportant").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "netImportant").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field netImportant: Lean {a} native {b}"
      let a : Int := (if r.coldDamage then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "coldDamage").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "coldDamage").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field coldDamage: Lean {a} native {b}"
      let a : Int := (if r.noEnchantments then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "noEnchantments").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "noEnchantments").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field noEnchantments: Lean {a} native {b}"
      let a : Int := (if r.trap then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "trap").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "trap").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field trap: Lean {a} native {b}"
      let a : Int := (if r.npcProj then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "npcProj").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "npcProj").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field npcProj: Lean {a} native {b}"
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
    IO.println s!"PASS Projectile defaults: rows {rows} checked x 32 fields, skipped {skipped}, threw {threw}"
  return 0
