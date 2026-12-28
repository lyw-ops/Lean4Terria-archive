import Lean.Data.Json
import Lean4Terria.OriginalZombieVariants

/-! Zombie-family replay (leafkit protocol). Usage: `replay corpus.ndjson...`.
Every record of the probe is recomputed:
* `textures`: the shipped texture sizes / frame counts against `Tables.textures`;
* `defaults`: `NPC.SetDefaults(net)` against `defaults?` (sizes, stats, float bits, aiStyle, banner, sound styles);
* `natural`: the NPC born by the original `Spawner.SpawnAnNPC` against `spawn` at the spawner's anchor;
  its `Main.rand` after the spawner seeds the scenario (the spawner draws belong to `OriginalSurfaceNightSpawn`);
* `spawn`: `NPC.NewNPC` against `spawn`, the full RNG against `UnifiedRandom(seed)` (no draw);
* `run`: continuous `UpdateNPC` frames. Lean carries NPC, terrain, player and `Main.rand` itself; the native
  observed body is rebuilt from the per-frame diffs and compared field by field (floats as bits), together
  with `inext`, a checksum of the 56-entry table every frame, the full table every 100 frames and at the end,
  and the active dust count. -/
open Lean Lean4Terria
open OriginalGreenSlime (Rng Slime)
open OriginalNightEnemies (Enemy)
open OriginalCollision (Vector)

def arr (j : Json) : Array Json := j.getArr?.toOption.getD #[]
def int (j : Json) : Int := j.getInt?.toOption.getD 0
def nat (j : Json) : Nat := (int j).toNat
def flag (j : Json) : Bool := j.getBool?.toOption.getD (int j != 0)
def str (j : Json) : String := j.getStr?.toOption.getD ""
def f32 (j : Json) : Float32 := Float32.ofBits (nat j).toUInt32
def vec (j : Json) : Vector := let a := arr j; ⟨f32 a[0]!, f32 a[1]!⟩
def rect (j : Json) : Int × Int × Int × Int := let a := arr j; (int a[0]!, int a[1]!, int a[2]!, int a[3]!)

def readRng (j : Json) : Rng := ⟨(arr (j.getObjValD "table")).map (Int32.ofInt ∘ int), nat (j.getObjValD "index")⟩

def readPlayer (j : Json) : OriginalGreenSlime.Player :=
  let f := j.getObjValD
  { index := 0, active := flag (f "active"), dead := flag (f "dead"), ghost := flag (f "ghost")
    position := vec (f "position"), width := nat (f "width"), height := nat (f "height")
    aggro := int (f "aggro"), itemAnimation := int (f "itemAnimation") }

abbrev Body := Std.HashMap String Json

def bodyOf (j : Json) : Body :=
  match j.getObj? with
  | .ok o => o.foldl (fun m k v => m.insert k v) {}
  | .error _ => {}

def readEnemy (b : Body) : Enemy :=
  let f := fun k => b.getD k Json.null
  let ai := arr (f "ai")
  { npcType := int (f "type"), netId := int (f "netID")
    lastInteraction := int (f "lastInteraction"), noGravity := flag (f "noGravity"), noTileCollide := flag (f "noTileCollide")
    wetCount := nat (f "wetCount"), lavaWet := flag (f "lavaWet"), honeyWet := flag (f "honeyWet"), shimmerWet := flag (f "shimmerWet")
    body :=
      { active := flag (f "active"), position := vec (f "position"), velocity := vec (f "velocity")
        oldPosition := vec (f "oldPosition"), oldVelocity := vec (f "oldVelocity")
        width := nat (f "width"), height := nat (f "height")
        direction := int (f "direction"), directionY := int (f "directionY")
        oldDirection := int (f "oldDirection"), oldDirectionY := int (f "oldDirectionY")
        spriteDirection := int (f "spriteDirection"), target := int (f "target")
        oldTarget := int (f "oldTarget"), targetRect := rect (f "targetRect")
        ai0 := f32 ai[0]!, ai1 := f32 ai[1]!, ai2 := f32 ai[2]!, ai3 := f32 ai[3]!
        collideX := flag (f "collideX"), collideY := flag (f "collideY"), wet := flag (f "wet")
        life := int (f "life"), lifeMax := int (f "lifeMax"), damage := int (f "damage")
        defDamage := int (f "defDamage"), defense := int (f "defense"), defDefense := int (f "defDefense")
        color := let a := arr (f "color"); ⟨nat a[0]!, nat a[1]!, nat a[2]!, nat a[3]!⟩
        value := f32 (f "value"), knockBackResist := f32 (f "knockBackResist"), alpha := nat (f "alpha")
        npcSlots := f32 (f "npcSlots")
        playerInteraction := (arr (f "playerInteraction")).any flag
        immune := (arr (f "immune")).map int
        timeLeft := int (f "timeLeft")
        scale := f32 (f "scale"), rotation := f32 (f "rotation"), gfxOffY := f32 (f "gfxOffY")
        stepSpeed := f32 (f "stepSpeed"), stairFall := flag (f "stairFall")
        soundDelay := int (f "soundDelay"), aiAction := int (f "aiAction")
        justHit := flag (f "justHit"), netUpdate := flag (f "netUpdate")
        despawnEncouraged := flag (f "despawnEncouraged")
        frameY := (rect (f "frame")).2.1, frameCounter := Float.ofBits (nat (f "frameCounter")).toUInt64
        netId := int (f "netID") } }

def expect [BEq α] [Repr α] (field : String) (actual expected : α) : Except String Unit := do
  unless actual == expected do
    throw s!"{field} Lean {repr actual} native {repr expected}"

def bits (v : Vector) : UInt32 × UInt32 := (v.x.toBits, v.y.toBits)

/-- Every observed field. `localAI`, `rotation` and the static flags are not state of the port: the native values
must stay at their defaults. The frame rectangle is `(0, frameY, texture width, frame height)`. -/
def compare (actual : Enemy) (b : Body) : Except String Unit := do
  let expected := readEnemy b
  let f := fun k => b.getD k Json.null
  let a := actual.body
  let e := expected.body
  expect "netID/type" (actual.netId, actual.npcType) (expected.netId, expected.npcType)
  expect "size" (a.width, a.height) (e.width, e.height)
  expect "position" (bits a.position) (bits e.position)
  expect "velocity" (bits a.velocity) (bits e.velocity)
  expect "oldPosition" (bits a.oldPosition) (bits e.oldPosition)
  expect "oldVelocity" (bits a.oldVelocity) (bits e.oldVelocity)
  expect "directions" (a.direction, a.directionY, a.spriteDirection, a.oldDirection, a.oldDirectionY)
    (e.direction, e.directionY, e.spriteDirection, e.oldDirection, e.oldDirectionY)
  expect "collision flags" (a.collideX, a.collideY, a.stairFall, actual.noGravity, actual.noTileCollide)
    (e.collideX, e.collideY, e.stairFall, expected.noGravity, expected.noTileCollide)
  expect "liquid" (a.wet, actual.wetCount, actual.lavaWet, actual.honeyWet, actual.shimmerWet)
    (e.wet, expected.wetCount, expected.lavaWet, expected.honeyWet, expected.shimmerWet)
  expect "life" (a.life, a.lifeMax) (e.life, e.lifeMax)
  expect "damage/defense" (a.damage, a.defDamage, a.defense, a.defDefense) (e.damage, e.defDamage, e.defense, e.defDefense)
  expect "immune" a.immune e.immune
  expect "defaults bits" (a.scale.toBits, a.value.toBits, a.knockBackResist.toBits, a.npcSlots.toBits)
    (e.scale.toBits, e.value.toBits, e.knockBackResist.toBits, e.npcSlots.toBits)
  expect "alpha/color" (a.alpha, a.color) (e.alpha, e.color)
  expect "tracking" (a.target, a.oldTarget, a.targetRect) (e.target, e.oldTarget, e.targetRect)
  expect "active/timeLeft/despawn" (a.active, a.timeLeft, a.despawnEncouraged) (e.active, e.timeLeft, e.despawnEncouraged)
  expect "gfxOffY/stepSpeed" (a.gfxOffY.toBits, a.stepSpeed.toBits) (e.gfxOffY.toBits, e.stepSpeed.toBits)
  expect "ai" (a.ai0.toBits, a.ai1.toBits, a.ai2.toBits, a.ai3.toBits) (e.ai0.toBits, e.ai1.toBits, e.ai2.toBits, e.ai3.toBits)
  expect "frame" (0, a.frameY, (OriginalZombieVariants.frameSize actual.npcType).1, (OriginalZombieVariants.frameSize actual.npcType).2)
    (let (x, y, w, h) := rect (f "frame"); (x, y, (w.toNat : Nat), (h.toNat : Nat)))
  expect "frameCounter" a.frameCounter.toBits e.frameCounter.toBits
  expect "sound/net/justHit/aiAction" (a.soundDelay, a.netUpdate, a.justHit, a.aiAction, actual.lastInteraction, a.playerInteraction)
    (e.soundDelay, e.netUpdate, e.justHit, e.aiAction, expected.lastInteraction, e.playerInteraction)
  expect "localAI (unused)" ((arr (f "localAI")).map nat) #[0, 0, 0, 0]
  expect "rotation (unused)" e.rotation.toBits 0
  expect "static flags" (nat (f "aiStyle"), flag (f "friendly"), flag (f "boss"), flag (f "townNPC")) ((if actual.npcType == 190 then 2 else 3), false, false, false)

/-- The probe's terrain (`Probe.Terrain`): dirt (type 0) from row 150; step / wall / cliff / door variants. -/
def world (name : String) (day : Bool) : OriginalGreenSlime.World :=
  { grid := { width := 512, height := 600
              tileAt := fun x y =>
                let solid := (y ≥ 150 && !(name == "cliff" && x ≥ 247 && x < 260 && y < 180)) ||
                  (name == "wall" && x == 248 && y ≥ 142 && y < 150) ||
                  (name == "step" && x ≥ 248 && x < 250 && y == 149)
                let door := name == "door" && x == 248 && y ≥ 146 && y < 150
                { id := if door then (if y ≥ 147 then some 10 else some 0) else if solid then some 0 else none
                  frame := if door && y ≥ 147 then some (0, (y - 147) * 18) else none }
              rules := fun id => { solid := id == 0 || id == 10, closedDoor := id == 10 } }
    dayTime := day, worldSurface := 200, rockLayer := 300 }

/-- `s = s * 31 + (uint)SeedArray[i]` over the 56 entries. -/
def checksum (r : Rng) : UInt32 := r.table.foldl (fun s v => s * 31 + v.toUInt32) 0

structure Scn where
  enemy : Enemy
  rng : Rng
  terrain : String
  day : Bool := false
  player : OriginalGreenSlime.Player
  native : Body := {}

def checkDefaults (input out : Json) : Except String Unit := do
  let net := int (input.getObjValD "net")
  let some d := OriginalZombieVariants.defaults? net | throw s!"no defaults for {net}"
  let b := out.getObjValD "body"
  let g := b.getObjValD
  expect "type/size/life/damage/defense" (d.npcType, d.width, d.height, d.life, d.damage, d.defense)
    (int (g "type"), nat (g "width"), nat (g "height"), int (g "lifeMax"), int (g "damage"), int (g "defense"))
  expect "life/def copies" (d.life, d.damage, d.defense) (int (g "life"), int (g "defDamage"), int (g "defDefense"))
  expect "float bits" (d.knockBackResist.toBits, d.value.toBits, d.scale.toBits, d.npcSlots.toBits)
    ((f32 (g "knockBackResist")).toBits, (f32 (g "value")).toBits, (f32 (g "scale")).toBits, (f32 (g "npcSlots")).toBits)
  expect "aiStyle/banner" (d.aiStyle, d.banner) (int (g "aiStyle"), int (out.getObjValD "banner"))
  expect "sounds" (#[3, d.hitStyle], #[4, d.deathStyle])
    ((arr (out.getObjValD "hitSound")).map int, (arr (out.getObjValD "deathSound")).map int)
  expect "banner item" (OriginalZombieVariants.bannerInfo net) (some (int (out.getObjValD "banner"), int (out.getObjValD "bannerItem")))
  expect "netID" net (int (g "netID"))

def checkTextures (out : Json) : Except String Unit := do
  let native := (arr (out.getObjValD "installed")).map fun t => let a := arr t; (int a[0]!, nat a[1]!, nat a[2]!, nat a[3]!)
  expect "textures" native.toList OriginalZombieVariants.Tables.textures

/-- Apply a declared event before a frame (the probe's `run` events). -/
def applyEvent (s : Scn) (event : String) : Except String Scn :=
  match event with
  | "day" => pure { s with day := true }
  | "night" => pure { s with day := false }
  | "hit" => pure { s with enemy := { s.enemy with body := { s.enemy.body with justHit := true, velocity := ⟨-3, -2⟩, life := 30 } } }
  | "airlunge" => pure { s with enemy := { s.enemy with body := { s.enemy.body with
      position := ⟨s.enemy.body.position.x, s.enemy.body.position.y - 60⟩, velocity := ⟨0, 0⟩, ai2 := 5 } } }
  | "playerAway" => pure { s with player := { s.player with position := ⟨500, 500⟩ } }
  | "playerDead" => pure { s with player := { s.player with dead := true } }
  | e => throw s!"unknown event {e}"

def runFrames (s : Scn) (input out : Json) : Except String (Scn × Nat) := do
  let events := input.getObjValD "events"
  let frames := arr (out.getObjValD "frames")
  expect "frame count" frames.size (nat (input.getObjValD "frames"))
  let mut s := s
  let mut t := 0
  for fr in frames do
    if let .ok e := events.getObjVal? (toString t) then s ← applyEvent s (str e)
    let step ← match OriginalZombieVariants.update (world s.terrain s.day) #[s.player] s.rng s.enemy with
      | .ok step => pure step
      | .error e => throw s!"frame {t}: Lean refused: {e}"
    let native := (bodyOf (fr.getObjValD "b")).fold (fun m k v => m.insert k v) s.native
    let check : Except String Unit := do
      compare step.enemy native
      expect "rng inext" step.rng.inext (nat (fr.getObjValD "ri"))
      expect "rng checksum" step.rng.table.size 56
      expect "rng checksum" (checksum step.rng).toNat (nat (fr.getObjValD "rs"))
      if let .ok table := fr.getObjVal? "rt" then
        expect "rng table" (step.rng.table.map (·.toInt)) ((arr table).map int)
      expect "active dust" step.dust.size (nat (fr.getObjValD "d"))
    match check with
    | .ok () => pure ()
    | .error e => throw s!"frame {t}: {e}"
    s := { s with enemy := step.enemy, rng := step.rng, native }
    t := t + 1
  return (s, frames.size)

/-! ### Stage B comparisons (HitEffect / StrikeNPC_Inner / NPCLoot) -/

def unified (r : Rng) : UnifiedRandom := ⟨r.table, r.inext⟩
def oldRng (r : UnifiedRandom) : Rng := let (table, inext) := r.state; { table, inext }

def checkDust (actual : Array OriginalForestGuideArrow.DustParticle) (j : Json) : Except String Unit := do
  let expected := arr j
  expect "dust count" actual.size expected.size
  for i in [:actual.size] do
    let some a := actual[i]? | throw "dust index"
    let b := expected[i]!.getObjValD
    expect s!"dust position [{i}]" (a.position.x.toBits, a.position.y.toBits) ((vec (b "position")).x.toBits, (vec (b "position")).y.toBits)
    expect s!"dust velocity [{i}]" (a.velocity.x.toBits, a.velocity.y.toBits) ((vec (b "velocity")).x.toBits, (vec (b "velocity")).y.toBits)
    expect s!"dust attributes [{i}]" (a.request.typeId, a.request.alpha, a.scale.toBits, a.noGravity)
      (nat (b "type"), int (b "alpha"), (f32 (b "scale")).toBits, flag (b "noGravity"))
    let c := arr (b "color")
    let packed : Int := int c[0]! + 256 * int c[1]! + 65536 * int c[2]! + 16777216 * int c[3]!
    expect s!"dust color [{i}]" (Int.ofNat a.request.color.toNat) packed
    expect s!"dust frame [{i}]" (a.frame.x, a.frame.y, a.frame.w, a.frame.h) (rect (b "frame"))

def checkGore (actual : Array OriginalNightEnemies.Gore) (j : Json) : Except String Unit := do
  let expected := arr j
  expect "gore count" actual.size expected.size
  for i in [:actual.size] do
    let some a := actual[i]? | throw "gore index"
    let b := expected[i]!.getObjValD
    expect s!"gore type [{i}]" a.typeId (nat (b "type"))
    expect s!"gore position [{i}]" (a.position.x.toBits, a.position.y.toBits) ((vec (b "position")).x.toBits, (vec (b "position")).y.toBits)
    expect s!"gore velocity [{i}]" (a.velocity.x.toBits, a.velocity.y.toBits) ((vec (b "velocity")).x.toBits, (vec (b "velocity")).y.toBits)
    expect s!"gore scale [{i}]" a.scale.toBits (f32 (b "scale")).toBits
    expect s!"gore reset [{i}]" (a.active, a.rotation.toBits, a.alpha, a.timeLeft, a.sticky, a.behindTiles)
      (flag (b "active"), (f32 (b "rotation")).toBits, int (b "alpha"), int (b "timeLeft"), flag (b "sticky"), flag (b "behindTiles"))

def checkItems (actual : Array OriginalItems.Drop) (j : Json) : Except String Unit := do
  let expected := arr j
  expect "drop count" actual.size expected.size
  for i in [:actual.size] do
    let some a := actual[i]? | throw "drop index"
    let b := expected[i]!.getObjValD
    expect "drop stack" (a.stack.item.toNat, a.stack.count, a.stack.prefixId.toNat) (nat (b "type"), nat (b "stack"), nat (b "prefix"))
    expect "drop position" (a.position.x.toBits, a.position.y.toBits) ((vec (b "position")).x.toBits, (vec (b "position")).y.toBits)
    expect "drop velocity" (a.velocity.x.toBits, a.velocity.y.toBits) ((vec (b "velocity")).x.toBits, (vec (b "velocity")).y.toBits)

/-- One stage B record: the native NPC (after SetDefaults/NewNPC and the declared life), Main.rand and the
probe's player state are rebuilt; the Lean function is run on them and everything the original wrote is compared. -/
def stageB (kind : String) (input out : Json) : Except String Unit := do
  let pool : OriginalForestGuideArrow.DustPool := { viewport := some { position := ⟨3400, 1900⟩, width := 1120, height := 704 } }
  let grid := (world "flat" false).grid
  if (out.getObjValD "throws") != Json.null then throw s!"native threw {(out.getObjValD "throws").compress}"
  let seed := int (input.getObjValD "seed")
  let e := readEnemy (bodyOf (out.getObjValD "before"))
  let rng := unified (readRng (out.getObjValD "rngBefore"))
  let env : OriginalCombat.Loot.Context := { grid := some grid, needsLife := seed % 3 == 1, needsMana := seed % 3 == 2 }
  let after := readRng (out.getObjValD "rngAfter")
  match kind with
  | "loot" =>
    let loot := OriginalZombieVariants.dropLoot env e rng
    checkItems loot.drops (out.getObjValD "items")
    expect "loot RNG" (oldRng loot.random) after
  | "hit" =>
    let fx := OriginalZombieVariants.hitEffects grid pool (Array.replicate 600 false) e (int (input.getObjValD "dir"))
      (Float.ofInt (int (input.getObjValD "dealt"))) rng
    checkDust fx.dust (out.getObjValD "dust")
    checkGore fx.gore (out.getObjValD "gore")
    expect "hit RNG" (oldRng fx.random) after
  | _ =>
    let r := OriginalZombieVariants.strike grid pool (Array.replicate 600 false) env e (int (input.getObjValD "dmg")) 3.75
      (int (input.getObjValD "dir")) (flag (input.getObjValD "crit")) rng
    compare r.enemy (bodyOf (out.getObjValD "after"))
    expect "strike damage" r.damage (Float.ofBits (nat (out.getObjValD "dealt")).toUInt64).toInt64.toInt
    checkDust r.effects.dust (out.getObjValD "dust")
    checkGore r.effects.gore (out.getObjValD "gore")
    checkItems r.loot.drops (out.getObjValD "items")
    expect "strike RNG" (oldRng r.loot.random) after

/-- Lines of a corpus file. A `.gz` corpus (how leafkit stores them) is streamed through `/usr/bin/gzip -dc`;
a failed decompression is an error, never a short corpus. -/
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

def main (args : List String) : IO UInt32 := do
  for path in args do
    let mut counts : Std.HashMap String Nat := {}
    let mut scns : Std.HashMap String Scn := {}
    for line in (← corpusLines path) do
      if line.all Char.isWhitespace then continue
      let record ← IO.ofExcept (Json.parse line)
      let input := record.getObjValD "in"
      let out := record.getObjValD "out"
      let kind := str (input.getObjValD "kind")
      let scn := str (input.getObjValD "scn")
      let result : Except String (String × Nat) := do
        if let .ok th := record.getObjVal? "throws" then throw s!"native threw {str th}"
        match kind with
        | "textures" => checkTextures out; pure ("textures", 1)
        | "defaults" => checkDefaults input out; pure ("defaults", 1)
        | "natural" =>
          let x := int (input.getObjValD "x")
          let births := (arr (out.getObjValD "births")).map fun b => (arr b).map int
          let slot := int (out.getObjValD "slot")
          expect "births" births #[#[slot, 189, 189]]
          let some e := OriginalZombieVariants.spawn (world "flat" false).grid (int (input.getObjValD "net")) (x * 16 + 8) (150 * 16)
            | throw "no Lean birth"
          let native := bodyOf (out.getObjValD "body")
          compare e native
          pure ("natural births", 1)
        | "spawn" =>
          let terrain := str (input.getObjValD "terrain")
          let some e := OriginalZombieVariants.spawn (world terrain false).grid (int (input.getObjValD "net"))
              (int (input.getObjValD "npcX")) (150 * 16) | throw "no Lean birth"
          compare e (bodyOf (out.getObjValD "body"))
          expect "birth rng" (Rng.seed (int (input.getObjValD "seed"))) (readRng (out.getObjValD "rng"))
          pure ("NewNPC births", 1)
        | "run" => pure ("frames", 0)
        | "hit" | "loot" | "strike" =>
          stageB kind input out
          pure (s!"{kind} records", 1)
        | "rules" => pure ("rules", 0)
        | "lootscan" => pure ("lootscan", 0)
        | k => throw s!"unknown kind {k}"
      match result with
      | .error e =>
        IO.eprintln s!"FIRST MISMATCH record {int (record.getObjValD "i")}: {scn} {e}; input {input.compress}"
        return 1
      | .ok (label, n) => if n > 0 then counts := counts.insert label (counts.getD label 0 + n)
      -- scenario state (after the checks above passed)
      if kind == "natural" || kind == "spawn" then
        let terrain := if kind == "natural" then "flat" else str (input.getObjValD "terrain")
        let birth := bodyOf (out.getObjValD "body")
        let some e := OriginalZombieVariants.spawn (world terrain false).grid (int (input.getObjValD "net"))
            (if kind == "natural" then int (input.getObjValD "x") * 16 + 8 else int (input.getObjValD "npcX")) (150 * 16)
          | return 1
        let rng := if kind == "natural" then readRng (out.getObjValD "rng") else Rng.seed (int (input.getObjValD "seed"))
        scns := scns.insert scn { enemy := e, rng, terrain, player := readPlayer (out.getObjValD "player"), native := birth }
      if kind == "run" then
        let some s := scns[scn]? | do IO.eprintln s!"FIRST MISMATCH record {int (record.getObjValD "i")}: no scenario {scn}"; return 1
        match runFrames s input out with
        | .error e =>
          IO.eprintln s!"FIRST MISMATCH record {int (record.getObjValD "i")}: {scn} {e}; input {input.compress}"
          return 1
        | .ok (s', n) =>
          scns := scns.insert scn s'
          counts := counts.insert "frames" (counts.getD "frames" 0 + n)
          counts := counts.insert "scenarios" (counts.getD "scenarios" 0 + 1)
    let parts := (counts.toList.map fun (k, n) => s!"{k} {n}").toArray.qsort (· < ·)
    IO.println s!"PASS {String.intercalate ", " parts.toList}"
  return 0
