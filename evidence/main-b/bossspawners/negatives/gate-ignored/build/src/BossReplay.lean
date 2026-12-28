import Lean.Data.Json
import Lean4Terria.OriginalEyeOfCthulhu
import Lean4Terria.OriginalWorldTimePhase
import Lean4Terria.OriginalPlayerActions.BossSpawners
import Lean4Terria.OriginalPlayerActions

/-! leafkit replay driver. Each corpus record is one declared scenario (`in`); the module runs it from the same
seed and regenerates the probe's text trace (`out.trace`), which is compared line by line (every NPC field,
`Main.rand` table and cursor, dust, gore, items, chat). Nothing native is injected after the seed. -/
open Lean (Json)

open Lean4Terria
open Lean4Terria.OriginalEyeOfCthulhu
open Lean4Terria.OriginalCollision (Vector single)
open Lean4Terria.OriginalForestGuideArrow (DustPool DustParticle)

def fb (x : Float32) : String := toString x.toBits.toNat
def b01 (x : Bool) : String := if x then "1" else "0"
def ofb (s : String) : Float32 := Float32.ofBits s.toNat!.toUInt32
def ofd (s : String) : Float := Float.ofBits s.toNat!.toUInt64
def int! (s : String) : Int := s.toInt!

def rngLine (r : UnifiedRandom) : String :=
  let (t, i) := r.state
  s!"rng {i} " ++ ",".intercalate (t.toList.map fun x => toString x.toInt)

def npcLine (slot : Nat) (a : Actor) : String :=
  let n := a.body
  let (rx, ry, rw, rh) := n.targetRect
  let parts : List String := [toString slot, toString a.typeId, b01 n.active, fb n.position.x, fb n.position.y,
    fb n.velocity.x, fb n.velocity.y, fb n.oldPosition.x, fb n.oldPosition.y, fb n.oldVelocity.x, fb n.oldVelocity.y,
    toString n.direction, toString n.directionY, toString n.oldDirection, toString n.oldDirectionY, toString n.spriteDirection,
    toString n.target, toString n.oldTarget, fb n.ai0, fb n.ai1, fb n.ai2, fb n.ai3] ++ a.localAI.toList.map fb ++
    [fb n.rotation, toString n.life, toString n.lifeMax, toString n.damage, toString n.defense, toString n.timeLeft,
     toString n.frameY, toString n.frameCounter.toBits.toNat, b01 n.netUpdate, toString a.netSpam, b01 n.justHit,
     b01 n.despawnEncouraged, toString rx, toString ry, toString rw, toString rh, b01 a.reflectsProjectiles,
     toString n.soundDelay, fb n.gfxOffY, toString (n.immune.foldl (· + ·) 0)] ++
    (a.oldPos.toList.flatMap fun v => [fb v.x, fb v.y]) ++ a.oldRot.toList.map fb ++ [toString a.targetSetFrame]
  "npc " ++ " ".intercalate parts

def dustLine (d : DustParticle) : String :=
  s!"dust {d.slot} {d.request.typeId} {fb d.position.x} {fb d.position.y} {fb d.velocity.x} {fb d.velocity.y} {fb d.scale} {d.request.alpha} {b01 d.noGravity} {d.frame.x} {d.frame.y} {d.frame.w} {d.frame.h} {fb d.rotation}"

def goreLine (g : Gore) : String :=
  s!"gore {g.slot} {g.typeId} {fb g.position.x} {fb g.position.y} {fb g.velocity.x} {fb g.velocity.y} {fb g.scale}"

def itemLine (i : ItemDrop) : String :=
  s!"item {i.item} {i.stack} {i.prefixId} {fb i.center.x} {fb i.center.y} {fb i.velocity.x} {fb i.velocity.y}"

def chatLine : Chat → String
  | .hasAwoken 4 => "chat Eye of Cthulhu has awoken!"
  | .hasBeenDefeated 4 => "chat Eye of Cthulhu has been defeated!"
  | .hasAwoken t => s!"chat hasAwoken {t}"
  | .hasBeenDefeated t => s!"chat hasBeenDefeated {t}"

/-- The fixture world: 1000 × 600, solid dirt from row 250 down, no walls or liquid. -/
def worldW : Nat := 1000
def worldH : Nat := 600
def tiles : SpawnTiles := { nactiveSolid := fun x y => 0 ≤ x && x < 1000 && 250 ≤ y && y < 600 }
/-- Declared terrain variants (Probe.cs `Solid`): inside x 400..600, y 150..350, flat elsewhere. -/
def solidAt (terrain : String) (x y : Int) : Bool :=
  if !(0 ≤ x && x < 1000 && 0 ≤ y && y < 600) then false
  else if !(400 ≤ x && x ≤ 600 && 150 ≤ y && y ≤ 350) then 250 ≤ y
  else if terrain == "shaft" then 250 ≤ y && !(505 ≤ x && x ≤ 560 && y ≤ 294)
  else if terrain == "sealed" then !(495 ≤ x && x ≤ 505 && 240 ≤ y && y ≤ 249)
  else 250 ≤ y

def tilesFor (terrain : String) : SpawnTiles := { nactiveSolid := solidAt terrain }

def basePlayer : PlayerView := { index := 0, position := ⟨8000, 3958⟩ }

structure Pool where
  npcs : Array (Option Actor) := Array.replicate 200 none
  prot : Array Int := Array.replicate 200 0

def Pool.view (p : Pool) : SlotView :=
  { inUse := fun i => (match p.npcs[i]? with | some (some a) => a.body.active | _ => false) || p.prot.getD i 0 > 0
    replaceable := fun _ => false }

def Pool.put (p : Pool) (slot : Nat) (a : Actor) : Pool :=
  { p with npcs := p.npcs.set! slot (some a), prot := p.prot.set! slot 2 }

def Pool.lines (p : Pool) : Array String := Id.run do
  let mut out := #[]
  for i in [0:200] do
    if let some (some a) := p.npcs[i]? then out := out.push (npcLine i a)
  return out

def mkEnv (players : Array PlayerView) (isDay : Bool) (pool : Pool) : Env :=
  { players, isDay, worldWidth := worldW, worldHeight := worldH, slots := pool.view }

def lootEnv (downed : Bool) : DeathEnv :=
  { loot := { luck := 0, needsLife := false, needsMana := false }, crimson := false, downedBoss1 := downed }


def jnum (j : Json) (k : String) : Int := (j.getObjValD k).getInt?.toOption.getD 0
def jbool (j : Json) (k : String) : Bool := (j.getObjValD k).getBool?.toOption.getD false
def jstr (j : Json) (k : String) : String := (j.getObjValD k).getStr?.toOption.getD ""
def jarr (j : Json) (k : String) : Array Json := (j.getObjValD k).getArr?.toOption.getD #[]
def f32b (n : Int) : Float32 := Float32.ofBits n.toNat.toUInt32
def f64b (n : Int) : Float := Float.ofBits n.toNat.toUInt64

def deathLines (s : Nat) (d : Death) (items : Array ItemDrop) : Array String :=
  #[s!"death {s}", rngLine d.random] ++ items.map itemLine ++ #[s!"downed {b01 d.downedBoss1} {b01 d.eocKilledToday}"] ++ d.chats.map chatLine

def runFight (c : Json) : Except String (Array String) := do
  let seed := jnum c "seed"
  let pos := jarr c "pos"
  let events := c.getObjValD "events"
  let mut out : Array String := #["spawn"]
  let mut pool : Pool := {}
  let env0 := mkEnv #[basePlayer] false pool
  let sp := spawnOnPlayer env0 tiles 0 (UnifiedRandom.seed seed)
  let mut random := sp.random
  if let some (slot, a) := sp.eye then pool := pool.put slot a
  out := out.push (rngLine random) ++ pool.lines ++ sp.chats.map chatLine
  let eyeSlot := (List.range 200).find? fun i => match pool.npcs[i]? with | some (some a) => a.typeId == 4 && a.body.active | _ => false
  let mut downed := false
  let mut day := false
  let mut dead := false
  let mut items : Array ItemDrop := #[]
  for t in [0:pos.size] do
    let p := pos[t]!
    let px := ((p.getArrVal? 0).toOption.bind (·.getInt?.toOption)).getD 0
    let py := ((p.getArrVal? 1).toOption.bind (·.getInt?.toOption)).getD 0
    let ev := jstr events (toString t)
    out := out.push s!"tick {t}"
    if ev == "dawn" then day := true
    if ev == "playerDead" then dead := true
    let player : PlayerView := { index := 0, dead, position := ⟨single px, single py⟩ }
    let screen : Vector := ⟨single px + 10 - 960, single py + 21 - 540⟩
    let players := #[player]
    if ev == "life1399" then
      if let some s := eyeSlot then
        if let some (some a) := pool.npcs[s]? then pool := { pool with npcs := pool.npcs.set! s (some { a with body.life := 1399 }) }
    let killSlot : Option Nat :=
      if ev == "kill" then eyeSlot
      else if ev == "servantKill" then (List.range 200).find? fun i => match pool.npcs[i]? with | some (some a) => a.typeId == 5 && a.body.active | _ => false
      else none
    if let some s := killSlot then
      if let some (some a) := pool.npcs[s]? then
        let d ← checkDead (lootEnv downed) { a with body.life := 0 } random
        random := d.random
        downed := d.downedBoss1
        items := items ++ d.items
        pool := { pool with npcs := pool.npcs.set! s (some d.actor) }
        out := out ++ deathLines s d items
    let prot := (List.range 200).toArray.map fun i =>
      let active := match pool.npcs[i]? with | some (some a) => a.body.active | _ => false
      max 0 (if active then 2 else pool.prot.getD i 0 - 1)
    pool := { pool with prot }
    let dust : DustPool := { viewport := some { position := screen, width := 1920, height := 1080 } }
    let mut fx : Effects := { random, dust }
    let mut nearby : Float32 := 0
    for i in [0:200] do
      let some (some a) := pool.npcs[i]? | continue
      if !a.body.active then continue
      let env := mkEnv players day pool
      let fh := if a.typeId == 4 then eyeFrameHeight else servantFrameHeight
      let st ← update env fh a fx
      fx := st.fx
      pool := { pool with npcs := pool.npcs.set! i (some st.actor) }
      for (s, b) in st.births do pool := pool.put s b
      for (_, v) in st.nearby do nearby := nearby + v
    random := fx.random
    out := out.push (rngLine random) ++ pool.lines
    out := out ++ (fx.particles.qsort (·.slot < ·.slot)).map dustLine
    out := out ++ (fx.gores.qsort (·.slot < ·.slot)).map goreLine
    out := out.push s!"nearby {fb nearby}"
  return out

def runSummon (c : Json) : Except String (Array String) := do
  let day := jbool c "day"
  let player := basePlayer
  let mut pool : Pool := {}
  if jbool c "present" then
    let (slot, a) := newNPC (mkEnv #[player] day pool) 7000 3000 4 0
    if let some a := a then pool := pool.put slot a
  let active := pool.npcs.filterMap fun o => o.bind fun a => if a.body.active then some a.typeId else none
  -- main B: dispatch + gate + branch + ApplyItemTime through OriginalPlayerActions
  match Lean4Terria.OriginalPlayerActions.actionOf 43 with
  | .bossSpawner 43 => pure ()
  | _ => throw "actionOf 43 is not the boss-spawner dispatch"
  let terrain := (c.getObjValD "terrain").getStr?.toOption.getD "flat"
  let u := Lean4Terria.OriginalPlayerActions.BossSpawners.useSuspiciousEye (mkEnv #[player] day pool) (tilesFor terrain) 0 active
    (UnifiedRandom.seed (jnum c "seed"))
  let canUse := u.canUse
  let random := u.spawn.random
  let itemTime : Nat := u.itemTime.getD 0
  let spawnEye := !u.clearsSpawnEye
  if let some (slot, a) := u.spawn.eye then pool := pool.put slot a
  let chats : Array Chat := u.spawn.chats
  return #[s!"summon canUse {b01 canUse} itemTime {itemTime} spawnEye {b01 spawnEye}", rngLine random] ++ pool.lines ++ chats.map chatLine

open OriginalWorldTimePhase in
def phaseContext (py : Float32) : Context := {
  netMode := 0, worldUpdateRate := 1, worldWidth := worldW, worldSurface := 300, rockLayer := 400, spawnTileY := 0,
  dungeonX := 0, dungeonY := 0,
  players := #[{ index := 0, active := true, dead := false, lifeMax := 400, lifeMax2 := 400, defense := 20, y := py,
                 zoneSnow := false, townNPCs := 0, canSpawnEnemiesNear := true }],
  npcs := Array.replicate 200 { index := 0, typeId := 0, active := false, town := false, boss := false, homeless := true, aiStyle := 0, townPet := false },
  progress := {}, hardMode := false, anniversary := false, good := false, remix := false, drunk := false, crimson := false,
  surface := true, lowTiles := false, noAltars := false, altarCount := 0, shadowOrbSmashed := false, bossesKeepSpawning := false,
  mechdusa := false, dd2 := false, lunarApocalypse := false, moonLordCountdown := 0, anyDanger := false, infected := false,
  vampire := false, forceHalloweenForever := false, forceXmasForever := false, npcTypeCount := 697 }

open OriginalWorldTimePhase in
def phaseState (time : Float) (seed : Int) : State := {
  world := { clock := { time, dayTime := false, moonPhase := 0 }, rain := {}, slime := {}, sandstorm := {}, random := UnifiedRandom.seed seed },
  critters := ⟨0, 0, 0, 0, 0⟩, spawnEye := true, townCanSpawn := Array.replicate 697 false }


def runNatural (c : Json) : Except String (Array String) := do
  let seed := jnum c "seed"
  let time := f64b (jnum c "time")
  let entry := f64b (jnum c "entryTime")
  let player := basePlayer
  let ctx := phaseContext player.position.y
  let st ← OriginalWorldTimePhase.advance (phaseState time seed) ctx entry
  let some pending := st.pending | throw "natural: the time phase did not suspend on the Eye"
  let plr ← match pending.call with
    | .spawnOnPlayer p 4 => pure p
    | _ => throw "natural: unexpected callee"
  let mut pool : Pool := {}
  let terrain := (c.getObjValD "terrain").getStr?.toOption.getD "flat"
  let sp := spawnOnPlayer (mkEnv #[player] false pool) (tilesFor terrain) plr st.state.world.random
  if let some (slot, a) := sp.eye then pool := pool.put slot a
  let after := { st.state with world.random := sp.random }
  let fin ← OriginalWorldTimePhase.resume pending after ctx .unit
  if !fin.complete || fin.pending.isSome then throw "natural: the phase did not complete after the callee"
  return #[s!"natural spawnEye {b01 fin.state.spawnEye} dayTime {b01 fin.state.world.clock.dayTime}", rngLine fin.state.world.random] ++
    pool.lines ++ sp.chats.map chatLine

def runLoot (c : Json) : Except String (Array String) := do
  let typeId := (jnum c "type").toNat
  let player : PlayerView := { index := 0, position := ⟨single (jnum c "px"), single (jnum c "py")⟩ }
  let mut pool : Pool := {}
  let (slot, a) := newNPC (mkEnv #[player] false pool) (jnum c "x") (jnum c "y") typeId 0
  let some a := a | throw "loot: no slot"
  let env : DeathEnv := { loot := { luck := f32b (jnum c "luck"), needsLife := jnum c "statLife" < 400, needsMana := jnum c "statMana" < 20 },
                          crimson := jbool c "crimson", downedBoss1 := jbool c "downed" }
  let d ← checkDead env { a with body.life := 0 } (UnifiedRandom.seed (jnum c "seed"))
  pool := pool.put slot d.actor
  return deathLines slot d d.items ++ pool.lines

def checkOne (rec : Json) : Except String String := do
  let input := rec.getObjValD "in"
  let out := rec.getObjValD "out"
  if out.isNull then throw "native threw"
  let native := (jarr out "trace").map fun j => j.getStr?.toOption.getD "<non-string>"
  let kind := jstr input "kind"
  let mine ← match kind with
    | "fight" => runFight input
    | "summon" => runSummon input
    | "natural" => runNatural input
    | "loot" => runLoot input
    | k => throw s!"unknown kind {k}"
  for i in [0:max mine.size native.size] do
    let l := mine.getD i "<missing>"
    let n := native.getD i "<missing>"
    if l != n then throw s!"line {i} Lean {l} native {n}"
  return s!"{kind} lines {native.size}"

def main (args : List String) : IO UInt32 := do
  for path in args do
    let mut counts : Std.HashMap String Nat := {}
    let mut lines : Std.HashMap String Nat := {}
    for line in (← IO.FS.lines path) do
      if line.all Char.isWhitespace then continue
      let rec ← IO.ofExcept (Json.parse line)
      match checkOne rec with
      | .ok k =>
        let w := k.splitOn " "
        counts := counts.insert w[0]! (counts.getD w[0]! 0 + 1)
        lines := lines.insert w[0]! (lines.getD w[0]! 0 + w[2]!.toNat!)
      | .error e =>
        IO.eprintln s!"FIRST MISMATCH record {jnum rec "i"} ({jstr (rec.getObjValD "in") "kind"} {jstr (rec.getObjValD "in") "name"}): {e}"
        return 1
    let parts := (counts.toList.map fun (k, n) => s!"{k} {n} cases/{lines.getD k 0} lines").toArray.qsort (· < ·)
    IO.println s!"PASS {String.intercalate ", " parts.toList}"
  return 0
