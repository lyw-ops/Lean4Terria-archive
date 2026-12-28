import Lean.Data.Json
import Generated.NPCDefaults

/-! GENERATED check for `Generated.NPCDefaults`: every 1th id of the corpus, every exported field. -/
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
  match Generated.NPCDefaults.get? id, (rec.getObjValD "throws").isNull with
  | none, false => return "threw"
  | some _, false => throw s!"id {id}: original threw, Lean has a row"
  | none, true => throw s!"id {id}: Lean has no row"
  | some r, true =>
      if id % 1 != 0 then return "skipped"
      let f := (rec.getObjValD "out").getObjValD "f"
      let a : Int := r.«type».toInt
      let b : Int := (match (f.getObjValD "type").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "type").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field type: Lean {a} native {b}"
      let a : Int := r.netID.toInt
      let b : Int := (match (f.getObjValD "netID").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "netID").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field netID: Lean {a} native {b}"
      let a : Int := r.aiStyle.toInt
      let b : Int := (match (f.getObjValD "aiStyle").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "aiStyle").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field aiStyle: Lean {a} native {b}"
      let a : Int := r.damage.toInt
      let b : Int := (match (f.getObjValD "damage").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "damage").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field damage: Lean {a} native {b}"
      let a : Int := r.defense.toInt
      let b : Int := (match (f.getObjValD "defense").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "defense").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field defense: Lean {a} native {b}"
      let a : Int := r.lifeMax.toInt
      let b : Int := (match (f.getObjValD "lifeMax").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "lifeMax").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field lifeMax: Lean {a} native {b}"
      let a : Int := (r.knockBackResist.toBits.toNat : Int)
      let b : Int := (match (f.getObjValD "knockBackResist").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "knockBackResist").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field knockBackResist: Lean {a} native {b}"
      let a : Int := r.width.toInt
      let b : Int := (match (f.getObjValD "width").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "width").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field width: Lean {a} native {b}"
      let a : Int := r.height.toInt
      let b : Int := (match (f.getObjValD "height").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "height").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field height: Lean {a} native {b}"
      let a : Int := (r.value.toBits.toNat : Int)
      let b : Int := (match (f.getObjValD "value").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "value").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field value: Lean {a} native {b}"
      let a : Int := (if r.noGravity then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "noGravity").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "noGravity").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field noGravity: Lean {a} native {b}"
      let a : Int := (if r.noTileCollide then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "noTileCollide").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "noTileCollide").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field noTileCollide: Lean {a} native {b}"
      let a : Int := (if r.friendly then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "friendly").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "friendly").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field friendly: Lean {a} native {b}"
      let a : Int := (if r.townNPC then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "townNPC").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "townNPC").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field townNPC: Lean {a} native {b}"
      let a : Int := (if r.boss then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "boss").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "boss").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field boss: Lean {a} native {b}"
      let a : Int := (r.scale.toBits.toNat : Int)
      let b : Int := (match (f.getObjValD "scale").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "scale").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field scale: Lean {a} native {b}"
      let a : Int := r.alpha.toInt
      let b : Int := (match (f.getObjValD "alpha").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "alpha").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field alpha: Lean {a} native {b}"
      let a : Int := (r.npcSlots.toBits.toNat : Int)
      let b : Int := (match (f.getObjValD "npcSlots").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "npcSlots").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field npcSlots: Lean {a} native {b}"
      let a : Int := r.rarity.toInt
      let b : Int := (match (f.getObjValD "rarity").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "rarity").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field rarity: Lean {a} native {b}"
      let a : Int := r.catchItem.toInt
      let b : Int := (match (f.getObjValD "catchItem").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "catchItem").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field catchItem: Lean {a} native {b}"
      let a : Int := (if r.lavaImmune then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "lavaImmune").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "lavaImmune").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field lavaImmune: Lean {a} native {b}"
      let a : Int := (if r.behindTiles then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "behindTiles").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "behindTiles").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field behindTiles: Lean {a} native {b}"
      let a : Int := (if r.dontTakeDamage then 1 else 0 : Int)
      let b : Int := (match (f.getObjValD "dontTakeDamage").getBool? with | .ok b => (if b then 1 else 0 : Int) | .error _ => (f.getObjValD "dontTakeDamage").getInt?.toOption.getD (-999999999999))
      unless a == b do throw s!"id {id} field dontTakeDamage: Lean {a} native {b}"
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
    IO.println s!"PASS NPC defaults: rows {rows} checked x 23 fields, skipped {skipped}, threw {threw}"
  return 0
