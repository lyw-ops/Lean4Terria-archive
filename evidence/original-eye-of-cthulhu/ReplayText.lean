import Lean4Terria.OriginalEyeOfCthulhu
import Lean4Terria.OriginalWorldTimePhase

/-! Replay driver: reads `<case>.in` (declared inputs re-encoded from the native capture), runs the
module from the same seed, prints the trace in the format of `<case>.expected` (expect.py). The
module advances its own state and stream; nothing native is injected after the seed. -/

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

def runFight (lines : Array String) : Except String (Array String) := do
  let head := (lines[0]!.splitOn " ").toArray
  let seed := int! head[2]!
  let mut out : Array String := #["spawn"]
  let mut pool : Pool := {}
  let env0 := mkEnv #[basePlayer] false pool
  let sp := spawnOnPlayer env0 tiles 0 (UnifiedRandom.seed seed)
  let mut random := sp.random
  if let some (slot, a) := sp.eye then pool := pool.put slot a
  out := out.push (rngLine random) ++ pool.lines ++ sp.chats.map chatLine
  let mut downed := false
  for line in lines[1:] do
    let w := (line.splitOn " ").toArray
    let tick := w[1]!
    let day := w[2]! == "1"
    let dead := w[3]! == "1"
    let player : PlayerView := { index := 0, dead, position := ⟨ofb w[4]!, ofb w[5]!⟩ }
    let screen : Vector := ⟨ofb w[6]!, ofb w[7]!⟩
    let ev := w[8]!
    out := out.push s!"tick {tick}"
    let players := #[player]
    -- scripted events (before the frame, as the probe does)
    let eyeSlot := (List.range 200).find? fun i => match pool.npcs[i]? with | some (some a) => a.typeId == 4 && a.body.active | _ => false
    if ev == "life1399" then
      if let some s := eyeSlot then
        if let some (some a) := pool.npcs[s]? then pool := { pool with npcs := pool.npcs.set! s (some { a with body.life := 1399 }) }
    let killSlot : Option Nat :=
      if ev == "kill" then eyeSlot
      else if ev.startsWith "servantKill" then (ev.drop 11).toString.toNat? else none
    if let some s := killSlot then
      if let some (some a) := pool.npcs[s]? then
        let d ← checkDead (lootEnv downed) { a with body.life := 0 } random
        random := d.random
        downed := d.downedBoss1
        pool := { pool with npcs := pool.npcs.set! s (some d.actor) }
        out := out.push s!"death {s}" |>.push (rngLine random)
        out := out ++ d.items.map itemLine
        out := out.push s!"downed {b01 d.downedBoss1} {b01 d.eocKilledToday}" ++ d.chats.map chatLine
    -- NPC.UpdateProtectedSpawnSlots
    let prot := (List.range 200).toArray.map fun i =>
      let active := match pool.npcs[i]? with | some (some a) => a.body.active | _ => false
      max 0 (if active then 2 else pool.prot.getD i 0 - 1)
    pool := { pool with prot }
    -- Main.UpdateWorld_NPCs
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

def runSummon (lines : Array String) : Except String (Array String) := do
  let mut out := #[]
  for line in lines do
    let w := (line.splitOn " ").toArray
    let name := w[1]!
    let seed := int! w[2]!
    let day := w[3]! == "1"
    let present := w[4]! == "1"
    let player : PlayerView := { index := 0, position := ⟨ofb w[5]!, ofb w[6]!⟩ }
    let mut pool : Pool := {}
    if present then
      let (slot, a) := newNPC (mkEnv #[player] day pool) 7000 3000 4 0
      if let some a := a then pool := pool.put slot a
    let active := pool.npcs.filterMap fun o => o.bind fun a => if a.body.active then some a.typeId else none
    let canUse := summonItemCheck active
    let mut random := UnifiedRandom.seed seed
    let mut itemTime : Nat := 0
    let mut spawnEye := true
    let mut chats : Array Chat := #[]
    if canUse then
      let r := useSummonItem (mkEnv #[player] day pool) tiles 0 random
      random := r.spawn.random
      if r.applyItemTime then itemTime := 45
      if r.clearsSpawnEye then spawnEye := false
      if let some (slot, a) := r.spawn.eye then pool := pool.put slot a
      chats := r.spawn.chats
    out := out.push s!"summon {name} canUse {b01 canUse} itemTime {itemTime} spawnEye {b01 spawnEye}" |>.push (rngLine random)
    out := out ++ pool.lines ++ chats.map chatLine
  return out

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

def runNatural (lines : Array String) : Except String (Array String) := do
  let mut out := #[]
  for line in lines do
    let w := (line.splitOn " ").toArray
    let seed := int! w[1]!
    let time := ofd w[2]!
    let entry := ofd w[3]!
    let player : PlayerView := { index := 0, position := ⟨ofb w[4]!, ofb w[5]!⟩ }
    let ctx := phaseContext player.position.y
    let st ← OriginalWorldTimePhase.advance (phaseState time seed) ctx entry
    let some pending := st.pending | throw "natural: the time phase did not suspend on the Eye"
    let plr ← match pending.call with
      | .spawnOnPlayer p 4 => pure p
      | _ => throw "natural: unexpected callee"
    let mut pool : Pool := {}
    let sp := spawnOnPlayer (mkEnv #[player] false pool) tiles plr st.state.world.random
    if let some (slot, a) := sp.eye then pool := pool.put slot a
    let after := { st.state with world.random := sp.random }
    let fin ← OriginalWorldTimePhase.resume pending after ctx .unit
    if !fin.complete || fin.pending.isSome then throw "natural: the phase did not complete after the callee"
    out := out.push s!"natural {seed} spawnEye {b01 fin.state.spawnEye} dayTime {b01 fin.state.world.clock.dayTime}"
    out := out.push (rngLine fin.state.world.random) ++ pool.lines ++ sp.chats.map chatLine
  return out

def main (args : List String) : IO UInt32 := do
  let [kind, input] := args | IO.eprintln "usage: replay fight|summon|natural INPUT"; return 2
  let lines := ((← IO.FS.readFile input).splitOn "\n").toArray.filter (· ≠ "")
  let result := match kind with
    | "fight" => runFight lines
    | "summon" => runSummon lines
    | "natural" => runNatural lines
    | _ => .error "unknown kind"
  match result with
  | .ok out => IO.println ("\n".intercalate out.toList); return 0
  | .error e => IO.eprintln s!"replay error: {e}"; return 1
