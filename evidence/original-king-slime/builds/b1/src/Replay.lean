import Lean.Data.Json
import Lean4Terria.OriginalKingSlime

/-! leafkit replay driver. Each corpus record is one declared scenario (`in`); the module runs it from the same
seed and regenerates the probe's text trace (`out.trace`), which is compared line by line (every NPC field,
`Main.rand` table and cursor, dust, gore, items, chat). Nothing native is injected after the seed. -/
open Lean (Json)

open Lean4Terria
open Lean4Terria.OriginalEyeOfCthulhu (Actor PlayerView Sound Chat SlotView ItemDrop Gore Effects Env availableSlot)
open Lean4Terria.OriginalKingSlime
open Lean4Terria.OriginalGreenSlime (Slime)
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

def npcLineX (slot : Nat) (a : Actor) (hide : Bool) : String :=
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
    (a.oldPos.toList.flatMap fun v => [fb v.x, fb v.y]) ++ a.oldRot.toList.map fb ++ [toString a.targetSetFrame] ++
    [fb n.scale, toString n.width, toString n.height, b01 hide, b01 hide, toString n.aiAction, b01 n.collideX, b01 n.collideY,
     toString n.netId, fb n.knockBackResist, toString n.alpha, fb n.stepSpeed, b01 n.stairFall]
  "npc " ++ " ".intercalate parts

def dustLine (d : DustParticle) : String :=
  s!"dust {d.slot} {d.request.typeId} {fb d.position.x} {fb d.position.y} {fb d.velocity.x} {fb d.velocity.y} {fb d.scale} {d.request.alpha} {b01 d.noGravity} {d.frame.x} {d.frame.y} {d.frame.w} {d.frame.h} {fb d.rotation} {d.request.color.toNat}"

def goreLine (g : Gore) : String :=
  s!"gore {g.slot} {g.typeId} {fb g.position.x} {fb g.position.y} {fb g.velocity.x} {fb g.velocity.y} {fb g.scale}"

def itemLine (i : ItemDrop) : String :=
  s!"item {i.item} {i.stack} {i.prefixId} {fb i.center.x} {fb i.center.y} {fb i.velocity.x} {fb i.velocity.y}"

def chatLine : Chat → String
  | .hasAwoken 50 => "chat King Slime has awoken!"
  | .hasBeenDefeated 50 => "chat King Slime has been defeated!"
  | .hasAwoken t => s!"chat hasAwoken {t}"
  | .hasBeenDefeated t => s!"chat hasBeenDefeated {t}"


def jnum (j : Json) (k : String) : Int := (j.getObjValD k).getInt?.toOption.getD 0
def jbool (j : Json) (k : String) : Bool := (j.getObjValD k).getBool?.toOption.getD false
def jstr (j : Json) (k : String) : String := (j.getObjValD k).getStr?.toOption.getD ""
def jarr (j : Json) (k : String) : Array Json := (j.getObjValD k).getArr?.toOption.getD #[]
def f32b (n : Int) : Float32 := Float32.ofBits n.toNat.toUInt32

/-- Declared terrain (Probe.cs `Solid`): inside x 400..600, y 150..350, flat dirt from row 250 elsewhere. -/
def solidAt (terrain : String) (x y : Int) : Bool :=
  if !(0 ≤ x && x < 1000 && 0 ≤ y && y < 600) then false
  else if !(400 ≤ x && x ≤ 600 && 150 ≤ y && y ≤ 350) then 250 ≤ y
  else if terrain == "roofed" then 250 ≤ y || (y == 225 && 420 ≤ x && x ≤ 580)
  else if terrain == "pillar" then 250 ≤ y || (530 ≤ x && x ≤ 534 && 230 ≤ y)
  else 250 ≤ y

def gridFor (terrain : String) : OriginalCollision.Grid :=
  { width := 1000, height := 600,
    tileAt := fun x y => if solidAt terrain x y then { id := some 0 } else {},
    rules := fun id => if id == 0 then { solid := true } else {} }

def worldFor (terrain : String) (day : Bool) : OriginalGreenSlime.World :=
  { grid := gridFor terrain, dayTime := day, worldSurface := 300, rockLayer := 400,
    screenWidth := 1920, screenHeight := 1200, frameHeight := 26, frameCount := 2 }

def basePlayer : PlayerView := { index := 0, position := ⟨8000, 3958⟩ }

inductive Entry where
  | king (k : King)
  | slime (s : Slime)
  | town (t : TownSlimeBirth)

def Entry.active : Entry → Bool
  | .king k => k.actor.body.active
  | .slime s => s.active
  | .town _ => true

def slimeActor (s : Slime) : Actor := { typeId := if s.netId == 3 then 3 else 1, body := s, boss := false }

/-- `SetDefaults(670)` + `NewNPC` for the first town slime (native survey), as the probe prints it. -/
def townLine (slot : Nat) (t : TownSlimeBirth) : String :=
  let pos : Vector := ⟨single t.bottom.1 - single 18 / 2, single t.bottom.2 - single 20⟩
  let b0 : Slime := { position := pos, velocity := t.velocity, width := 18, height := 20 }
  let b1 := { b0 with life := 250, lifeMax := 250, damage := 10, defense := 15, knockBackResist := 0.5 }
  let b2 := { b1 with value := 0, scale := 1, alpha := 0, timeLeft := 937, netUpdate := true }
  let body := { b2 with netId := 670, color := ⟨0, 0, 0, 0⟩, target := 255 }
  npcLineX slot { typeId := 670, body := body, boss := false } false

def Entry.line (slot : Nat) : Entry → String
  | .king k => npcLineX slot k.actor k.hide
  | .slime s => npcLineX slot (slimeActor s) false
  | .town t => townLine slot t

structure Pool where
  npcs : Array (Option Entry) := Array.replicate 200 none
  prot : Array Int := Array.replicate 200 0

def Pool.active (p : Pool) (i : Nat) : Bool := match p.npcs[i]? with | some (some e) => e.active | _ => false

def Pool.view (p : Pool) : SlotView := { inUse := fun i => p.active i || p.prot.getD i 0 > 0 }

def Pool.put (p : Pool) (slot : Nat) (e : Entry) : Pool :=
  { p with npcs := p.npcs.set! slot (some e), prot := p.prot.set! slot 2 }

def Pool.lines (p : Pool) : Array String := Id.run do
  let mut out := #[]
  for i in [0:200] do
    if let some (some e) := p.npcs[i]? then out := out.push (e.line i)
  return out

def mkEnv (players : Array PlayerView) (isDay : Bool) (pool : Pool) : Env :=
  { players, isDay, worldWidth := 1000, worldHeight := 600, slots := pool.view }

/-- `NPC.NewNPC(x, y, 50, start)` outside SpawnBoss (fixture placement): slot, actor, the type-50 announcement. -/
def placeKing (pool : Pool) (x y : Int) : Pool × Array Chat :=
  let slot := availableSlot pool.view 0
  if slot < 0 then (pool, #[]) else
  let a := kingDefaults
  let body := { a.body with position := ⟨single x - single (a.body.width : Int) / 2, single y - single (a.body.height : Int)⟩,
                            active := true, timeLeft := 937 }
  (pool.put slot.toNat (.king { actor := { a with body } }), #[.hasAwoken 50])

/-- Advance a `UnifiedRandom` exactly as far as an `OriginalGreenSlime.Rng` moved (same generator). -/
def follow (u : UnifiedRandom) (before after : OriginalGreenSlime.Rng) : Except String UnifiedRandom := do
  let mut r := before
  let mut u := u
  for _ in [0:4096] do
    if r == after then return u
    r := r.internalSample.2
    u := u.nextInt.2
  throw "follow: slime stream did not converge"

def toRng (u : UnifiedRandom) : OriginalGreenSlime.Rng := let (t, i) := u.state; ⟨t, i⟩

def runSummon (c : Json) : Except String (Array String) := do
  let day := jbool c "day"
  let mut pool : Pool := {}
  let mut chats : Array Chat := #[]
  if jbool c "present" then
    let (p2, ch) := placeKing pool 7000 3000
    pool := p2
    chats := ch
  let active := (List.range 200).toArray.filterMap fun i => match pool.npcs[i]? with
    | some (some (Entry.king k)) => if k.actor.body.active then some 50 else none | _ => none
  let canUse := summonItemCheck active
  let mut random := UnifiedRandom.seed (jnum c "seed")
  let mut itemTime : Nat := 0
  if canUse then
    let r := useSummonItem (mkEnv #[basePlayer] day pool) (gridFor "flat") (fun _ => false) 0 random
    random := r.spawn.random
    if r.applyItemTime then itemTime := 45
    if let some (slot, a) := r.spawn.eye then pool := pool.put slot (.king { actor := a })
    chats := chats ++ r.spawn.chats
  return #[s!"summon canUse {b01 canUse} itemTime {itemTime}", rngLine random] ++ pool.lines ++ chats.map chatLine

def runRain (c : Json) : Except String (Array String) := do
  let mut pool : Pool := {}
  let mut chats : Array Chat := #[]
  if jbool c "present" then
    let (p2, ch) := placeKing pool 7000 3000
    pool := p2
    chats := ch
  let victim := (jnum c "victim").toNat
  let world := worldFor "flat" true
  let slot := availableSlot pool.view 0
  let mut vbody : Slime := OriginalGreenSlime.spawn world 8100 3990 (netId := if victim == 1 then 1 else -3)
  vbody := { vbody with active := true, netUpdate := true }
  if victim == 1 then pool := pool.put slot.toNat (.slime vbody)
  else
    -- fixture victim: a Zombie (SetDefaults(3) survey: 18 x 40, life 45, damage 14, defense 6, knock-back 0.5)
    let z0 : Slime := { position := ⟨single 8100 - single 18 / 2, single 3990 - single 40⟩, width := 18, height := 40 }
    let z1 := { z0 with life := 45, lifeMax := 45, damage := 14, defense := 6, knockBackResist := 0.5, alpha := 0 }
    let z := { z1 with scale := 1, timeLeft := 937, netUpdate := true, netId := 3, active := true, value := 0 }
    pool := pool.put slot.toNat (.slime z)
  let kingAlive := pool.active 0 && (match pool.npcs[0]? with | some (some (Entry.king _)) => true | _ => false)
  let (kills, spawn) := advanceSlimeRain (jbool c "slimeRain") (victim == 1) kingAlive (jbool c "downed") (jnum c "kills")
  let mut random := UnifiedRandom.seed (jnum c "seed")
  if spawn then
    let sp := spawnOnPlayer (mkEnv #[basePlayer] true pool) (gridFor "flat") (fun _ => false) 0 random
    random := sp.random
    if let some (s, a) := sp.eye then pool := pool.put s (.king { actor := a })
    chats := chats ++ sp.chats
  return #[s!"rain kills {kills}", rngLine random] ++ pool.lines ++ chats.map chatLine

def runSurface (c : Json) : Except String (Array String) := do
  let mut pool : Pool := {}
  let terrain := (c.getObjValD "terrain").getStr?.toOption.getD "flat"
  let sp := spawnOnPlayer (mkEnv #[basePlayer] true pool) (gridFor terrain) (fun _ => false) 0 (UnifiedRandom.seed (jnum c "seed"))
  if let some (s, a) := sp.eye then pool := pool.put s (.king { actor := a })
  return #["surface", rngLine sp.random] ++ pool.lines ++ sp.chats.map chatLine

def deathLines (s : Nat) (d : Death) (items : Array ItemDrop) (rain : Option Bool) : Array String :=
  #[s!"death {s}", rngLine d.random] ++ items.map itemLine ++
    #[s!"downed {b01 d.downedSlimeKing} {b01 d.unlockedTownSlime}" ++ (match rain with | some r => s!" rain {b01 r}" | none => "")] ++
    d.chats.map chatLine

def runFight (c : Json) : Except String (Array String) := do
  let seed := jnum c "seed"
  let pos := jarr c "pos"
  let events := c.getObjValD "events"
  let day0 := jbool c "day"
  let mut pool : Pool := {}
  let sp := spawnOnPlayer (mkEnv #[basePlayer] day0 pool) (gridFor "flat") (fun _ => false) 0 (UnifiedRandom.seed seed)
  let mut random := sp.random
  if let some (slot, a) := sp.eye then pool := pool.put slot (.king { actor := a })
  let mut out : Array String := #["spawn", rngLine random] ++ pool.lines ++ sp.chats.map chatLine
  let kingSlot := (List.range 200).find? fun i => match pool.npcs[i]? with | some (some (.king _)) => true | _ => false
  let mut dead := false
  let mut items : Array ItemDrop := #[]
  let mut downed := false
  for t in [0:pos.size] do
    let p := pos[t]!
    let px := ((p.getArrVal? 0).toOption.bind (·.getInt?.toOption)).getD 0
    let py := ((p.getArrVal? 1).toOption.bind (·.getInt?.toOption)).getD 0
    let ev := jstr events (toString t)
    out := out.push s!"tick {t}"
    if ev == "playerDead" then dead := true
    let player : PlayerView := { index := 0, dead, position := ⟨single px, single py⟩ }
    let screen : Vector := ⟨single px + 10 - 960, single py + 21 - 540⟩
    if ev.startsWith "life" then
      if let some s := kingSlot then
        if let some (some (.king k)) := pool.npcs[s]? then
          pool := { pool with npcs := pool.npcs.set! s (some (.king { k with actor := { k.actor with body.life := (ev.drop 4).toString.toInt! } })) }
    let killSlot : Option Nat :=
      if ev == "kill" then kingSlot
      else if ev == "slimeKill" then (List.range 200).find? fun i => match pool.npcs[i]? with | some (some (.slime s)) => s.active | _ => false
      else none
    if let some s := killSlot then
      match pool.npcs[s]? with
      | some (some (.king k)) =>
        let env : DeathEnv := { loot := { luck := 0 }, downedSlimeKing := downed, unlockedTownSlime := true, slimeRain := false, slots := pool.view }
        let d ← checkDead env { k with actor := { k.actor with body.life := 0 } } random
        random := d.random
        downed := d.downedSlimeKing
        items := items ++ d.items
        pool := { pool with npcs := pool.npcs.set! s (some (.king d.king)) }
        out := out ++ deathLines s d items none
      | some (some (.slime sl)) =>
        -- a Blue Slime's checkDead: NPCLoot via the released slime loot (gel, staff roll, coins, heals)
        let res := OriginalCombat.Loot.roll { luck := 0 } { sl with life := 0 } random
        random := res.random
        items := items ++ res.drops.map fun d =>
          ({ item := d.stack.item.toNat, stack := d.stack.count, prefixId := d.stack.prefixId.toNat,
             center := ⟨d.position.x + 8, d.position.y + 8⟩, velocity := d.velocity } : ItemDrop)
        pool := { pool with npcs := pool.npcs.set! s (some (.slime { sl with life := 0, active := false })) }
        out := out ++ #[s!"death {s}", rngLine random] ++ items.map itemLine ++ #[s!"downed {b01 downed} 1"]
      | _ => pure ()
    let prot := (List.range 200).toArray.map fun i => max 0 (if pool.active i then 2 else pool.prot.getD i 0 - 1)
    pool := { pool with prot }
    let dust : DustPool := { viewport := some { position := screen, width := 1920, height := 1080 } }
    let mut fx : Effects := { random, dust }
    let mut nearby : Float32 := 0
    let world := worldFor "flat" day0
    for i in [0:200] do
      let some (some e) := pool.npcs[i]? | continue
      if !e.active then continue
      match e with
      | .king k =>
        let st ← update (mkEnv #[player] day0 pool) world kingFrameHeight k fx
        fx := st.fx
        pool := { pool with npcs := pool.npcs.set! i (some (.king st.king)) }
        for (s, b) in st.births do pool := pool.put s (.slime b)
        for (_, v) in st.nearby do nearby := nearby + v
      | .slime s =>
        let before := toRng fx.random
        let st := OriginalGreenSlime.update world #[player.toSlime] before s
        if let some u := st.unsupported then throw s!"slime {i}: {u}"
        fx := { fx with random := ← follow fx.random before st.rng }
        pool := { pool with npcs := pool.npcs.set! i (some (.slime st.slime)) }
        for (_, v) in st.nearby do nearby := nearby + v
      | .town _ => throw "town slime updates are not in this leaf"
    random := fx.random
    out := out.push (rngLine random) ++ pool.lines
    out := out ++ (fx.particles.qsort (·.slot < ·.slot)).map dustLine
    out := out ++ (fx.gores.qsort (·.slot < ·.slot)).map goreLine
    out := out.push s!"nearby {fb nearby}"
  return out

def runLoot (c : Json) : Except String (Array String) := do
  let mut pool : Pool := {}
  let slot := availableSlot pool.view 0
  let a := kingDefaults
  let x := jnum c "x"
  let y := jnum c "y"
  let body := { a.body with position := ⟨single x - single (a.body.width : Int) / 2, single y - single (a.body.height : Int)⟩,
                            active := true, timeLeft := 937 }
  let k : King := { actor := { a with body } }
  pool := pool.put slot.toNat (.king k)
  let env : DeathEnv := { loot := { luck := f32b (jnum c "luck"), needsLife := jnum c "statLife" < 400, needsMana := jnum c "statMana" < 20 },
                          downedSlimeKing := jbool c "downed", unlockedTownSlime := jbool c "unlocked", slimeRain := jbool c "slimeRain",
                          slots := pool.view, dust := { viewport := some { position := ⟨single (jnum c "px") + 10 - 960, single (jnum c "py") + 21 - 540⟩, width := 1920, height := 1080 } } }
  let d ← checkDead env { k with actor := { k.actor with body.life := 0 } } (UnifiedRandom.seed (jnum c "seed"))
  pool := { pool with npcs := pool.npcs.set! slot.toNat (some (.king d.king)) }
  if let some t := d.townSlime then pool := pool.put t.slot (.town t)
  let rainAfter := jbool c "slimeRain" && d.stopSlimeRain.isNone
  return deathLines slot.toNat { d with chats := d.chats ++ #[.hasAwoken 50] } d.items (some rainAfter) ++ pool.lines

def checkOne (rec : Json) : Except String String := do
  let input := rec.getObjValD "in"
  let out := rec.getObjValD "out"
  if out.isNull then throw "native threw"
  let native := (jarr out "trace").map fun j => j.getStr?.toOption.getD "<non-string>"
  let kind := jstr input "kind"
  let mine ← match kind with
    | "fight" => runFight input
    | "summon" => runSummon input
    | "rain" => runRain input
    | "surface" => runSurface input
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
