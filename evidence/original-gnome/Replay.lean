import Lean.Data.Json
import Std.Data.HashMap
import Lean4Terria.OriginalGnome
import Lean4Terria.OriginalGnome.Ai

/-! leafkit replay of the OriginalGnome captures (`Probe.cs`, kind "spawn"): the real `Spawner.SpawnAnNPC` with the
recording-only `Patch.cs` hooks at IL_74f1 (tag 1, declared entry state) and IL_75e4 (tag 2, no gnome born; returns).
Usage: `replay corpus.ndjson[.gz]...`; one `PASS ...` line per corpus, `FIRST MISMATCH record <i>: ...` on stderr.
The `UnifiedRandom` / `Luck` stream below is replay-only plumbing (the formal module receives it through `Ops`). -/

open Lean Lean4Terria
open OriginalSurfaceNightSpawn (Ops Birth)
open OriginalGnome

/-! ## Stage 2: kinds "meta" and "ai" (`stage2/AI-CORPUS.md`). Each "ai" record is a whole scenario: `NPC.NewNPC(624)`
then `ticks` × `UpdateNPC`. Lean carries NPC, player, `Main.rand` and the dust pool itself; the native observed body is
rebuilt from the per-frame diffs and compared field by field (floats as bits), with `inext`, the table checksum every
frame, the full table every 100 frames and at the end, the active dust count, every created dust, and on the stone tick
the statue tiles and the kill credit. Every branch tag of `OriginalGnome.Ai.allBranches` must be hit by the corpus. -/
namespace GnomeAiReplay
open OriginalCollision (Vector single)
open OriginalGreenSlime (Slime)
open OriginalNightEnemies (Enemy)
open OriginalGnome.Ai (Env Callees)

abbrev ARng := OriginalGreenSlime.Rng

def arr (j : Json) : Array Json := j.getArr?.toOption.getD #[]
def int (j : Json) : Int := j.getInt?.toOption.getD 0
def nat (j : Json) : Nat := (int j).toNat
def flag (j : Json) : Bool := j.getBool?.toOption.getD (int j != 0)
def str (j : Json) : String := j.getStr?.toOption.getD ""
def f32 (j : Json) : Float32 := Float32.ofBits (nat j).toUInt32
def vec (j : Json) : Vector := let a := arr j; ⟨f32 a[0]!, f32 a[1]!⟩
def rect (j : Json) : Int × Int × Int × Int := let a := arr j; (int a[0]!, int a[1]!, int a[2]!, int a[3]!)
def opt (j : Json) (k : String) (d : Int) : Int := match j.getObjVal? k with | .ok v => int v | .error _ => d
def optB (j : Json) (k : String) : Bool := match j.getObjVal? k with | .ok v => flag v | .error _ => false

def readRng (j : Json) : ARng := ⟨(arr (j.getObjValD "table")).map (Int32.ofInt ∘ int), nat (j.getObjValD "index")⟩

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
        frameY := (rect (f "frame")).2.1, frameCounter := Float.ofBits (nat (f "frameCounter")).toUInt64 } }

def expect [BEq α] [Repr α] (field : String) (actual expected : α) : Except String Unit := do
  unless actual == expected do
    throw s!"{field} Lean {repr actual} native {repr expected}"

def bits (v : Vector) : UInt32 × UInt32 := (v.x.toBits, v.y.toBits)

/-- The gnome's NewNPC defaults (stage 1, Classic). -/
def birth (x y : Int) : Enemy :=
  let d := OriginalGnome.defaults false
  { npcType := 624, netId := 624
    body := { position := ⟨single x - single d.width / 2, single (y - d.height)⟩
              width := d.width.toNat, height := d.height.toNat, scale := 1, npcSlots := 1
              life := d.life, lifeMax := d.life, damage := d.damage, defDamage := d.damage
              defense := 0, defDefense := 0, knockBackResist := d.knockBackResist
              value := d.value, alpha := 0, timeLeft := 937, color := ⟨0, 0, 0, 0⟩ } }

/-- Every observed field (as the zombie leaf). `frame` is `(0, frameY, texture width, frame height)`. -/
def compare (texW frameH : Int) (actual : Enemy) (b : Body) : Except String Unit := do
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
  expect "frame" (0, a.frameY, texW, frameH) (rect (f "frame"))
  expect "frameCounter" a.frameCounter.toBits e.frameCounter.toBits
  expect "sound/net/justHit/aiAction" (a.soundDelay, a.netUpdate, a.justHit, a.aiAction, actual.lastInteraction, a.playerInteraction)
    (e.soundDelay, e.netUpdate, e.justHit, e.aiAction, expected.lastInteraction, e.playerInteraction)
  expect "localAI (unused)" ((arr (f "localAI")).map nat) #[0, 0, 0, 0]
  expect "rotation (unused)" e.rotation.toBits 0
  expect "static flags" (nat (f "aiStyle"), flag (f "friendly"), flag (f "boss"), flag (f "townNPC")) (3, false, false, false)

/-- The probe's world (`Probe.cs AiTerrain`, `stage2/AI-CORPUS.md`). -/
structure Scene where
  terrain : String
  floor : Int
  wall : Nat
  remix : Bool
  surface : Float
  slopeX : Int := -1
  slopeY : Int := -1

def solidAt (s : Scene) (x y : Int) : Bool :=
  let fl := s.floor
  let ground := y ≥ fl && !(s.terrain == "cliff" && x ≥ 247 && x < 260 && y < fl + 30)
  ground ||
  (s.terrain == "step" && x ≥ 248 && x < 250 && y == fl - 1) ||
  ((s.terrain == "half" || s.terrain == "halfstep") && x == 248 && y == fl - 1) ||
  (s.terrain == "halfstep" && x ≥ 249 && x < 251 && y ≥ fl - 2 && y < fl) ||
  (s.terrain == "low" && x == 248 && y ≥ fl - 2 && y < fl) ||
  ((s.terrain == "wall" || s.terrain == "cave") && x == 248 && y ≥ fl - 8 && y < fl) ||
  (s.terrain == "cave" && y == fl - 8 && x ≥ 220 && x < 248) ||
  (s.terrain == "pillar" && x == 262 && y ≥ fl - 20 && y < fl) ||
  (s.terrain == "bslope" && x == s.slopeX && y == s.slopeY)

/-- `torch`: an active non-solid tile (type 4, frames 0) in the statue's lower cell. -/
def torchAt (s : Scene) (x y : Int) : Bool := s.terrain == "torch" && x == s.slopeX && y == s.slopeY

def tileOf (s : Scene) (x y : Int) : OriginalWorld.Tile :=
  let wall : UInt16 := if x ≥ 200 && x < 300 && y ≥ 100 && y < s.floor then s.wall.toUInt16 else 0
  if torchAt s x y then { id := some 4, frame := some (0, 0), wall }
  else if !solidAt s x y then { wall }
  else
    let shape : OriginalWorld.TileShape :=
      if (s.terrain == "half" || s.terrain == "halfstep") && x == 248 && y == s.floor - 1 then .halfBlock
      else if s.terrain == "bslope" && x == s.slopeX && y == s.slopeY then .slope 3 else .full
    { id := some 0, wall, shape }

def envOf (s : Scene) (day : Bool) (allowsWind : List Nat) (frameH : Int) : Env :=
  { world := { grid := { width := 512, height := 600, tileAt := fun x y => tileOf s x y
                         rules := fun id => { solid := id == 0 } }
               dayTime := day, worldSurface := s.surface, rockLayer := 300 }
    remixWorld := s.remix, allowsWind := fun w => allowsWind.contains w.toNat, frameHeight := frameH }

/-- Replay instantiation of the unported calls on the declared world: a 1×2 statue whose lower cell is `(x, y)`,
anchored on a solid tile (a bottom slope is accepted, as captured in `bslope`), both cells empty. -/
def callees (s : Scene) : Callees :=
  { canPlaceStatue := fun x y _ => (tileOf s x y).id.isNone && (tileOf s x (y - 1)).id.isNone && solidAt s x (y + 1)
    placeStatue := fun _ _ _ => true }

def checksum (r : ARng) : UInt32 := r.table.foldl (fun s v => s * 31 + v.toUInt32) 0

structure Meta where
  allowsWind : List Nat := []
  texW : Int := 0
  frameH : Int := 0

def readMeta (o : Json) : Meta :=
  let tex := arr (o.getObjValD "textureInstalled")
  let count := int (o.getObjValD "frameCount")
  { allowsWind := ((arr (o.getObjValD "allowsWind")).map nat).toList
    texW := int tex[0]!, frameH := if count == 0 then 0 else (int tex[1]!).tdiv count }

def checkMeta (o : Json) : Except String (Array String) := do
  let m := readMeta o
  expect "allowsWind (OriginalGnome.Ai.allowsWindWalls)" m.allowsWind OriginalGnome.Ai.allowsWindWalls
  expect "frame height (Env default)" m.frameH OriginalGnome.Ai.defaultFrameHeight
  return #["meta"]

def dustRow (p : OriginalForestGuideArrow.DustParticle) : Array Int :=
  #[p.slot, p.request.typeId, p.position.x.toBits.toNat, p.position.y.toBits.toNat, p.velocity.x.toBits.toNat,
    p.velocity.y.toBits.toNat, p.scale.toBits.toNat, p.request.alpha,
    ((p.request.color >>> 24) &&& 255).toNat, ((p.request.color >>> 16) &&& 255).toNat, ((p.request.color >>> 8) &&& 255).toNat,
    (p.request.color &&& 255).toNat, if p.noGravity then 1 else 0, p.frame.x, p.frame.y]

def nativeDustRow (j : Json) : Array Int :=
  let a := arr j
  let c := (arr a[8]!).map int
  #[int a[0]!, int a[1]!, int a[2]!, int a[3]!, int a[4]!, int a[5]!, int a[6]!, int a[7]!, c[0]!, c[1]!, c[2]!, c[3]!,
    if flag a[9]! then 1 else 0, int a[10]!, int a[11]!]

def aiCase (m : Meta) (c o : Json) : Except String (Array String) := do
  let mut labels : Array String := #["ai scenarios"]
  let floor := opt c "floor" 150
  let scene : Scene := { terrain := str (c.getObjValD "terrain"), floor, wall := (opt c "wall" 0).toNat, remix := optB c "remix"
                         surface := Float.ofInt (opt c "surface" 200), slopeX := opt c "slopeX" (-1), slopeY := opt c "slopeY" (-1) }
  let mut day := optB c "day"
  let mut enemy := birth (int (c.getObjValD "npcX")) (opt c "npcY" (floor * 16))
  let native0 := bodyOf (o.getObjValD "birth")
  compare m.texW m.frameH { enemy with body := { enemy.body with frameY := 0 } } native0 |>.mapError (s!"birth: " ++ ·)
  let mut rng := OriginalGreenSlime.Rng.seed (int (c.getObjValD "seed"))
  expect "birth rng" (rng.table, rng.inext) (let r := readRng (o.getObjValD "rng"); (r.table, r.inext))
  let mut player := readPlayer (o.getObjValD "player")
  let mut pool : OriginalForestGuideArrow.DustPool := { viewport := some { position := ⟨3400, 1900⟩, width := 1120, height := 704 } }
  let mut native := native0
  let mut credits := 0
  let events := c.getObjValD "events"
  let frames := arr (o.getObjValD "frames")
  expect "frame count" frames.size (nat (c.getObjValD "ticks"))
  let mut t := 0
  for fr in frames do
    if let .ok e := events.getObjVal? (toString t) then
      let name := str e
      if name == "day" then day := true
      else if name == "night" then day := false
      else if name == "playerDead" then player := { player with dead := true }
      else if name == "hit" then enemy := { enemy with body := { enemy.body with justHit := true, velocity := ⟨-3, -2⟩, life := 20 } }
      else if name.startsWith "playerAt:" then
        match (name.drop 9).toString.splitOn ":" with
        | [x, y] => player := { player with position := ⟨single x.toInt!, single y.toInt!⟩ }
        | _ => throw s!"bad event {name}"
      else throw s!"unknown event {name}"
    let env := envOf scene day m.allowsWind m.frameH
    let step ← (OriginalGnome.Ai.update (callees scene) env #[player] rng enemy pool).mapError (s!"frame {t}: Lean refused: " ++ ·)
    native := (bodyOf (fr.getObjValD "b")).fold (fun acc k v => acc.insert k v) native
    let check : Except String Unit := do
      compare m.texW m.frameH step.enemy native
      expect "rng inext" step.rng.inext (nat (fr.getObjValD "ri"))
      expect "rng table size" step.rng.table.size 56
      expect "rng checksum" (checksum step.rng).toNat (nat (fr.getObjValD "rs"))
      if let .ok table := fr.getObjVal? "rt" then
        expect "rng table" (step.rng.table.map (·.toInt)) ((arr table).map int)
      expect "new dust" (step.dust.map dustRow) ((arr (fr.getObjValD "nd")).map nativeDustRow)
      expect "active dust" (step.dustPool.occupied.filter id).size (nat (fr.getObjValD "d"))
      if let some (x, y, style) := step.statue then
        -- the 1×2 statue: lower cell (x, y) frameY 20, upper cell (x, y-1) frameY 0, both frameX 28·style
        let tiles := (arr (fr.getObjValD "tl")).map fun j => let a := arr j; (int a[0]!, int a[1]!, flag a[2]!, int a[3]!, int a[4]!, int a[5]!)
        unless tiles.contains (x, y, true, 567, 28 * style, 20) && tiles.contains (x, y - 1, true, 567, 28 * style, 0) do
          throw s!"statue at {x},{y} style {style}: native tiles {tiles}"
      else if !(fr.getObjValD "tl").isNull && (arr (fr.getObjValD "tl")).size > 0 then
        throw s!"native changed tiles {(fr.getObjValD "tl").compress}, Lean placed none"
    check.mapError (s!"frame {t}: " ++ ·)
    if step.killCredit then credits := credits + 1
    labels := labels ++ step.trace.map ("branch " ++ ·)
    labels := labels.push "ai frames"
    enemy := step.enemy
    rng := step.rng
    pool := step.dustPool
    t := t + 1
  expect "killCount" credits (nat (o.getObjValD "killCount"))
  expect "bestiaryKills" credits (nat (o.getObjValD "bestiaryKills"))
  if credits > 0 then labels := labels.push "statues"
  return labels

end GnomeAiReplay

namespace GnomeReplay

/-- `UnifiedRandom` with its table visible (`inext` = last used slot). -/
structure Rng where
  table : Array Int32
  inext : Nat

private def limit : Int32 := 2147483647

def Rng.internalSample (rng : Rng) : Int32 × Rng :=
  let x := if rng.inext + 1 > 55 then 1 else rng.inext + 1
  let y := if x + 21 > 55 then x + 21 - 55 else x + 21
  let value := rng.table[x]! - rng.table[y]!
  let value := if value == limit then value - 1 else value
  let value := if value < 0 then value + limit else value
  (value, ⟨rng.table.set! x value, x⟩)

def Rng.sample (rng : Rng) : Float × Rng :=
  let (value, rng) := rng.internalSample
  (Float.ofInt value.toInt * 4.656612875245797e-10, rng)

structure Draw where
  site : String
  value : Int

structure Trace where
  rng : Rng
  draws : Array Draw := #[]

abbrev M := StateM Trace

private def draw (site : String) (f : Rng → Int × Rng) : M Int := do
  let t ← get
  let (v, rng) := f t.rng
  set { t with rng := rng, draws := t.draws.push ⟨site, v⟩ }
  return v

/-- `Next(n)`: `(int)(Sample() * n)`. -/
def nextN (site : String) (n : Int) : M Int :=
  draw site fun r => let (v, r) := r.sample; ((v * Float.ofInt n).toUInt64.toNat, r)

/-- `Next(lo, hi)` for a range below `int.MaxValue`. -/
def nextR (site : String) (lo hi : Int) : M Int :=
  draw site fun r => let (v, r) := r.sample; ((v * Float.ofInt (hi - lo)).toUInt64.toNat + lo, r)

/-- `(float)rand.NextDouble()`. -/
def nextFloat (site : String) : M Float32 := do
  let t ← get
  let (v, rng) := t.rng.sample
  set { t with rng := rng, draws := t.draws.push ⟨site, v.toFloat32.toBits.toNat⟩ }
  return v.toFloat32

/-- `Luck.RollLuck(luck, range)` (unordered `bge.un` compares as in the CIL). -/
def rollLuck (site : String) (luck : Float32) (range : Int) : M Int := do
  if luck > 0 then
    if (← nextFloat s!"{site} NextFloat") < luck then
      return ← nextN site (← nextR s!"{site} inner" (range.tdiv 2) range)
  if luck < 0 then
    if (← nextFloat s!"{site} NextFloat") < -luck then
      return ← nextN site (← nextR s!"{site} inner" range (range * 2))
  nextN site range

/-- `Luck.RollOnlyBadLuck(luck, range)`. -/
def rollOnlyBadLuck (site : String) (luck : Float32) (range : Int) : M Int := do
  if luck < 0 then
    if (← nextFloat s!"{site} NextFloat") < -luck then
      return ← nextN site (← nextR s!"{site} inner" (range.tdiv 2) range)
  nextN site range

private def field (j : Json) (k : String) := j.getObjValD k
private def jint (j : Json) : Int := j.getInt?.toOption.getD 0
private def jnat (j : Json) : Nat := (jint j).toNat
private def flag (j : Json) : Bool := j.getBool?.toOption.getD false
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def f32 (j : Json) : Float32 := Float32.ofBits (jnat j).toUInt32
private def f64 (j : Json) : Float := Float.ofBits (jnat j).toUInt64

/-- First difference of a record (thrown), or the coverage labels it hit. -/
abbrev Check := StateT (Array String) (Except String)

private def hit (k : String) : Check Unit := modify (·.push k)

private def check [BEq α] [Repr α] (tag : String) (model native : α) : Check Unit := do
  hit "checks"
  unless model == native do throw s!"{tag} Lean {reprStr model} native {reprStr native}"

private def rngOf (j : Json) : Rng := ⟨(arr (field j "table")).map (fun v => Int32.ofInt (jint v)), jnat (field j "index")⟩
private def stateOf (r : Rng) : Array Int × Nat := (r.table.map (·.toInt), r.inext)

structure Births where
  births : Array Birth := #[]

abbrev N := StateT Births M

private def ops (luck : Float32) (existing : Int) : Ops N := {
  next := fun s n => nextN s n
  nextRange := fun s a b => nextR s a b
  rollLuck := fun s r => rollLuck s luck r
  rollOnlyBadLuck := fun s r => rollOnlyBadLuck s luck r
  countNPCs := fun t => do return Int.ofNat ((← get).births.filter (·.typeId == t)).size + (if t == 624 then existing else 0)
  anyHelpfulFairies := pure false
  spawn := fun _ b => modify fun st => { st with births := st.births.push b } }

/-- kind "spawn": `gnomeSelection` from the IL_74f1 entry state; births, outcome, hook reached, stream after. -/
def spawnCase (c o : Json) : Check Unit := do
  let fl := field o "fields"
  let points := arr (field o "points")
  let p1 := points.find? (fun p => jint (field p "tag") == 1)
  let p2 := points.find? (fun p => jint (field p "tag") == 2)
  let before := (arr (field o "before")).map (fun b => jnat (field b "slot"))
  let born := (arr (field o "births")).filter (fun b => !before.contains (jnat (field b "slot")))
  let some p1 := p1 | do
    -- an earlier SpawnAnNPC branch returned before the gnome decisions: nothing of this leaf ran
    check "IL_75e4 not reached without IL_74f1" p2.isSome false
    hit "entry IL_74f1 not reached (earlier branch)"; return
  let luck := f32 (field fl "luck")
  let ctx : Context := {
    x := jint (field c "x"), y := jint (field o "y"), wallAtTile := jnat (field fl "wallAtTile"),
    worldSurface := f64 (field fl "worldSurface"), dayTime := flag (field c "day"),
    waterTile := flag (field fl "waterTile"), livingTree := flag (field fl "livingTree"),
    zoneCorrupt := flag (field fl "zoneCorrupt"), zoneCrimson := flag (field fl "zoneCrimson"),
    eclipse := flag (field fl "eclipse"), bloodMoon := flag (field fl "bloodMoon"), remixWorld := flag (field fl "remixWorld") }
  let act : N (Option Birth) := gnomeSelection (ops luck (jint (field c "gnomes"))) ctx
  let ((out, st), trace) := (act.run {}).run { rng := rngOf (field p1 "random") }
  let model := st.births.map fun b => (b.typeId, (Float32.ofInt b.x).toBits, (Float32.ofInt b.y).toBits, b.ai2.toBits)
  let native := born.map fun b =>
    let px := f32 ((arr (field b "position"))[0]!)
    let py := f32 ((arr (field b "position"))[1]!)
    (jint (field b "netID"), (px + Float32.ofInt (jint (field b "width")) / 2).toBits,
      (py + Float32.ofInt (jint (field b "height"))).toBits, (jnat (field b "ai2")).toUInt32)
  check "births (netID, Bottom, ai2)" model native
  for b in born do
    let d := defaults (flag (field fl "expert"))
    check "defaults (type width height life lifeMax damage defense aiStyle kbResist rarity scale alpha value npcSlots direction spriteDirection target timeLeft)"
      ((624 : Int), d.width, d.height, d.life, d.lifeMax, d.damage, d.defense, d.aiStyle, d.knockBackResist.toBits.toNat, d.rarity, d.scale.toBits.toNat, d.alpha, d.value.toBits.toNat, d.npcSlots.toBits.toNat, d.direction, d.spriteDirection, d.target, d.timeLeft)
      (jint (field b "type"), jint (field b "width"), jint (field b "height"), jint (field b "life"), jint (field b "lifeMax"), jint (field b "damage"), jint (field b "defense"), jint (field b "aiStyle"), jnat (field b "knockBackResist"), jint (field b "rarity"), jnat (field b "scale"), jint (field b "alpha"), jnat (field b "value"), jnat (field b "npcSlots"), jint (field b "direction"), jint (field b "spriteDirection"), jint (field b "target"), jint (field b "timeLeft"))
    hit "birth defaults compared"
  check "outcome" (out.map (·.typeId)) (if native.isEmpty then none else some 624)
  check "reached IL_75e4 iff no gnome" p2.isSome native.isEmpty
  let target := match p2 with | some p => field p "random" | none => field o "after"
  check "random" (stateOf trace.rng) ((arr (field target "table")).map jint, jnat (field target "index"))
  hit (if native.isEmpty then "no gnome" else "gnome born")
  hit (if ctx.dayTime then "day" else "night")
  if ctx.livingTree then hit "living tree"
  if luck != 0 then hit "luck != 0"
  if flag (field fl "expert") then hit "expert"
  for d in trace.draws do
    if d.site.endsWith "IL_7553" then hit "living-tree Next(3) drawn"
    if d.site.endsWith "IL_008b" then hit "underground Next(3) drawn"

def checkOne (rec : Json) : Check Unit := do
  let c := field rec "in"
  if !(field rec "throws").isNull then throw s!"native throws {(field rec "throws").compress}"
  let o := field rec "out"
  match (field c "kind").getStr?.toOption.getD "" with
  | "spawn" => spawnCase c o
  | "meta" => match GnomeAiReplay.checkMeta o with
    | .ok ls => for l in ls do hit l
    | .error e => throw e
  | "ai" => throw "an ai record outside the corpus loop"
  | k => throw s!"unknown case kind {k}"

/-- Lines of a corpus file; `.gz` is streamed through `/usr/bin/gzip -dc` (a failed decompression is an error). -/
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

end GnomeReplay

open GnomeReplay in
def main (args : List String) : IO UInt32 := do
  for path in args do
    let mut counts : Std.HashMap String Nat := {}
    let mut records := 0
    let mut aiMeta : Option GnomeAiReplay.Meta := none
    for line in (← corpusLines path) do
      if line.all Char.isWhitespace then continue
      let rec ← IO.ofExcept (Json.parse line)
      records := records + 1
      let c := rec.getObjValD "in"
      let kind := (c.getObjValD "kind").getStr?.toOption.getD ""
      if kind == "meta" then aiMeta := GnomeAiReplay.readMeta (rec.getObjValD "out")
      let result : Except String (Array String) :=
        if kind == "ai" then
          if !(rec.getObjValD "throws").isNull then .error s!"native throws {(rec.getObjValD "throws").compress}"
          else match aiMeta with
            | some m => GnomeAiReplay.aiCase m c (rec.getObjValD "out")
            | none => .error "ai record before the meta record"
        else (checkOne rec).run #[] |>.map (·.2)
      match result with
      | .ok hits => for k in hits do counts := counts.insert k (counts.getD k 0 + 1)
      | .error e =>
        IO.eprintln s!"FIRST MISMATCH record {(rec.getObjValD "i").compress}: {e}; input {c.compress}"
        return 1
    if counts.contains "ai frames" then
      let missing := OriginalGnome.Ai.allBranches.filter fun b =>
        !counts.contains ("branch " ++ b) && !OriginalGnome.Ai.uncoverable.contains b
      unless missing.isEmpty do
        IO.eprintln s!"FIRST MISMATCH record coverage: branches never taken {missing}"
        return 1
      let detail := OriginalGnome.Ai.allBranches.map fun b => s!"{b} {counts.getD ("branch " ++ b) 0}"
      IO.println s!"AI-COVERAGE {String.intercalate ", " detail}"
      let n := OriginalGnome.Ai.allBranches.length - OriginalGnome.Ai.uncoverable.length
      counts := counts.insert s!"ai branches hit {n} of {n} coverable" 1
      counts := counts.filter fun k _ => !k.startsWith "branch "
    let parts := (counts.toList.map fun (k, n) => s!"{k} {n}").toArray.qsort (· < ·)
    IO.println s!"PASS records {records}, {String.intercalate ", " parts.toList}"
  return 0
