import Lean.Data.Json
import Lean4Terria.OriginalStarterMelee
import Lean4Terria.OriginalTileRules

/-! Frame-by-frame differential replay of the vanilla starter-weapon traces
(`../native/work/melee_*.json`, `npc_*.json`) through `Lean4Terria.OriginalStarterMelee`.

Per tick the harness gives the module what the Session would give it:
* the player position, `gfxOffY`, `meleeCrit`, `autoReuseAllWeapons` and `controlUseItem` of this frame
  (the end-of-`Player.Update` record: `ItemCheck` runs after the movement step),
* the movement's direction change (`HorizontalMovement` → `ChangeDir` when Left xor Right is held and
  `itemAnimation == 0`, at the previous position) before `beginFrame`,
* `Main.MouseWorld` = the frame's mouse pixel (screenPosition 0),
* line of sight on the fixture's tiles (`arenaGrid`, through `OriginalStarterMelee.LineOfSight`),
* the fixture NPC as it was before the stage (`UpdatePlayers`: the previous tick's record after
  `UpdateProjectiles`; `UpdateProjectiles`: this tick's record after `UpdateNPCs`),
* `Main.rand` positioned from `../native/work/replay_index.json`: the stream's draws before the stage plus
  the stage's draws not made by the module (the module's own draws are the last ones of the stage).
The Lean state (`Use`, the stab) is carried from frame to frame; nothing of it is reset from the trace.

Compared: direction, itemAnimation(Max), itemTime(Max), releaseUseItem, attackCD, itemRotation and
itemLocation bits, the composite front arm (enabled / stretch / rotation bits), the melee hitbox,
meleeNPCHitCooldown; the stab after spawn and after each projectile stage (active, position, velocity,
timeLeft, ai[0], rotation, alpha, direction, spriteDirection, damage, knockBack); the NPC after each
hit (life, velocity bits, immune[1]); and every draw count. -/

open Lean Lean4Terria Lean4Terria.OriginalStarterMelee
open OriginalCollision (Vector)

def num (j : Json) : Int := (j.getInt?).toOption.getD 0
/-- A JSON number that may be written as a float (`33002.0`), truncated like `(int)` in the capture. -/
def numF (j : Json) : Int := match j.getNum? with
  | .ok n => n.toFloat.toInt64.toInt
  | .error _ => 0
def arr (j : Json) : Array Json := (j.getArr?).toOption.getD #[]
def field (j : Json) (k : String) : Json := j.getObjValD k
def jb (j : Json) : Bool := (j.getBool?).toOption.getD false
def str (j : Json) : String := (j.getStr?).toOption.getD ""
def hexNat (s : String) : Nat :=
  (s.toList.drop 2).foldl (fun acc c => acc * 16 + (if c.isDigit then c.toNat - '0'.toNat else c.toLower.toNat - 'a'.toNat + 10)) 0
def bits (j : Json) : Float32 := Float32.ofBits (hexNat (str j)).toUInt32
def vec (j : Json) : Vector := let a := arr j; ⟨bits a[0]!, bits a[1]!⟩
def hexOf (x : Float32) : String := s!"0x{String.ofList (Nat.toDigits 16 x.toBits.toNat)}"
def vecStr (v : Vector) : String := s!"[{hexOf v.x},{hexOf v.y}]"

structure Tally where
  checks : Nat := 0
  fails : Nat := 0
  notes : Array String := #[]
  swings : Nat := 0
  stabs : Nat := 0
  hits : Nat := 0
  crits : Nat := 0
  kills : Nat := 0

def Tally.check (t : Tally) (ok : Bool) (what : String) : Tally :=
  { t with checks := t.checks + 1, fails := if ok then t.fails else t.fails + 1,
           notes := if ok || t.notes.size ≥ 12 then t.notes else t.notes.push what }

/-- The fixture's tiles (`melee_capture.arena`): x 2036-2078 / y 278-295 air, rows 296-297 dirt, plus the stone
column of `ss_wall_between` at x 2059 / y 290-295. Line-of-sight rays of these scenarios stay inside it. -/
def arenaGrid (wall : Bool) : OriginalCollision.Grid :=
  { width := 4200, height := 1200, rules := OriginalTileRules.collision
    tileAt := fun x y =>
      if 2036 ≤ x && x ≤ 2078 && (y == 296 || y == 297) then { id := some 0 }
      else if wall && x == 2059 && 290 ≤ y && y ≤ 295 then { id := some 1 }
      else default }

def advance (rng : UnifiedRandom) (n : Nat) : UnifiedRandom := Id.run do
  let mut r := rng
  for _ in [0:n] do r := (r.next 0 1).2
  return r

/-- Two generators are taken as equal when their next eight samples agree (the table is private). -/
def sameState (a b : UnifiedRandom) : Bool := Id.run do
  let mut x := a
  let mut y := b
  for _ in [0:8] do
    let (u, x') := x.nextInt
    let (v, y') := y.nextInt
    if u != v then return false
    x := x'
    y := y'
  return true

/-- How many draws take `a` to `b` (none above `cap`). -/
def drawsBetween (a b : UnifiedRandom) (cap : Nat := 64) : Option Nat := Id.run do
  let mut x := a
  for n in [0:cap + 1] do
    if sameState x b then return some n
    x := (x.next 0 1).2
  return none

def npcOf (rec : Json) (base : Npc) : Npc :=
  { base with active := jb (field rec "npc.active"), position := vec (field rec "npc.position"),
              velocity := vec (field rec "npc.velocity"), width := (num (field rec "npc.width")).toNat,
              height := (num (field rec "npc.height")).toNat, life := num (field rec "npc.life"),
              lifeMax := num (field rec "npc.lifeMax"), defense := num (field rec "npc.defense"),
              knockBackResist := bits (field rec "npc.knockBackResist"), immune := (num (field rec "npc.immune1")).toNat,
              dontTakeDamage := jb (field rec "npc.dontTakeDamage"), immortal := jb (field rec "npc.immortal"),
              takenDamageMultiplier := bits (field rec "npc.takenDamageMultiplier") }


def compareNpc (t : Tally) (tag : String) (n : Npc) (rec : Json) : Tally :=
  let t := t.check (n.life == num (field rec "npc.life")) s!"{tag} life {n.life} vs {num (field rec "npc.life")}"
  let v := vec (field rec "npc.velocity")
  t.check (n.velocity.x.toBits == v.x.toBits && n.velocity.y.toBits == v.y.toBits) s!"{tag} npc velocity {vecStr n.velocity} vs {vecStr v}"

def compareStab (t : Tally) (tag : String) (s : Stab) (rec : Json) (full : Bool) : Tally := Id.run do
  let g (k : String) := field rec s!"pr0.{k}"
  let mut t := t.check (s.active == jb (g "active")) s!"{tag} stab active {s.active}"
  let p := vec (g "position")
  let v := vec (g "velocity")
  t := t.check (s.position.x.toBits == p.x.toBits && s.position.y.toBits == p.y.toBits) s!"{tag} stab position {vecStr s.position} vs {vecStr p}"
  t := t.check (s.velocity.x.toBits == v.x.toBits && s.velocity.y.toBits == v.y.toBits) s!"{tag} stab velocity {vecStr s.velocity} vs {vecStr v}"
  t := t.check (s.timeLeft == num (g "timeLeft")) s!"{tag} stab timeLeft {s.timeLeft} vs {num (g "timeLeft")}"
  t := t.check (s.ai0.toBits == (bits (g "ai0")).toBits) s!"{tag} stab ai0"
  t := t.check (s.damage == num (g "damage") && s.knockBack.toBits == (bits (g "knockBack")).toBits) s!"{tag} stab damage/knockBack"
  t := t.check (s.width == (num (g "width")).toNat && s.height == (num (g "height")).toNat) s!"{tag} stab size"
  if full then
    t := t.check (s.rotation.toBits == (bits (g "rotation")).toBits) s!"{tag} stab rotation {hexOf s.rotation} vs {str (g "rotation")}"
    t := t.check (s.alpha == num (g "alpha")) s!"{tag} stab alpha {s.alpha} vs {num (g "alpha")}"
    t := t.check (s.direction == num (g "direction") && s.spriteDirection == num (g "spriteDirection")) s!"{tag} stab direction {s.direction}/{s.spriteDirection} vs {num (g "direction")}/{num (g "spriteDirection")}"
  return t

def replay (name : String) (trace : Json) (index : Array Json) : Tally := Id.run do
  let item := (num (field trace "item")).toNat
  let w := (weaponOf? item).getD woodenSword
  let hasNpc := (field trace "npc_slot") != Json.null
  let seed := num (field trace "world_seed")
  let base := UnifiedRandom.seed seed
  let ticks := arr (field trace "ticks")
  let mut t : Tally := {}
  let mut u : Use := {}
  let mut stab : Option Stab := none
  let mut mouse : Vector := ⟨0, 0⟩
  let mut prevPos : Vector := vec (field (field ticks[0]! "P") "pl.position")
  let mut npcPre : Option Npc := none
  let mut idleP : Int := 5
  -- incremental cursors on the two streams: (draws made, generator)
  let mut curP : Nat × UnifiedRandom := (0, base)
  let mut curJ : Nat × UnifiedRandom := (0, base)
  let grid := some (arenaGrid (name == "npc_ss_wall_between"))
  let blank : Npc := { position := ⟨0, 0⟩, width := 0, height := 0, life := 0, lifeMax := 0, defense := 0 }
  for i in [0:ticks.size] do
    let tk := ticks[i]!
    let P := field tk "P"
    if num (field P "pl.statLife") ≤ 0 then
      t := { t with notes := t.notes.push s!"{name}: stopped at t{i+1}, the player was killed by the slime (Player.KillMe cancels the use; not part of this module)" }
      break
    let J := field tk "J"
    let keys := (arr (field tk "keys")).map str
    let m := arr (field tk "mouse_px")
    if m.size == 2 then mouse := ⟨f32 (numF m[0]!), f32 (numF m[1]!)⟩
    let idx := index[i]!
    let (pStart, pDraws) := (num (arr (field idx "P"))[0]!, num (arr (field idx "P"))[1]!)
    let (jStart, jDraws) := (num (arr (field idx "J"))[0]!, num (arr (field idx "J"))[1]!)
    curP := (pStart.toNat, advance curP.2 (pStart.toNat - curP.1))
    curJ := (jStart.toNat, advance curJ.2 (jStart.toNat - curJ.1))
    let atP := curP.2
    let atJ := curJ.2
    -- HorizontalMovement's ChangeDir (previous position, previous itemAnimation)
    let left := keys.contains "Left"
    let right := keys.contains "Right"
    if left != right && u.itemAnimation == 0 then
      u := u.changeDir { position := prevPos } (if left then -1 else 1)
    let owner : Owner := { position := vec (field P "pl.position"), gfxOffY := bits (field P "pl.gfxOffY"),
                           meleeCrit := num (field P "pl.meleeCrit"), autoReuseAllWeapons := jb (field P "pl.autoReuseAllWeapons") }
    u := u.beginFrame
    let control := jb (field P "pl.controlUseItem")
    let npcs : Array Npc := match npcPre with | some n => #[n] | none => #[]
    -- Draws before ItemCheck: the trace's last idle count (`idleP`) when it explains the stage, else the
    -- stage minus the module's own draws. A kill runs NPC.checkDead / loot after the strike (not modelled),
    -- so a killing frame may have more draws after the module's.
    let mut frame? : Option Frame := none
    for k in [idleP, pDraws, pDraws - 4, pDraws - 5] do
      if frame?.isSome || k < 0 then continue
      let f := useFrame w owner u control mouse npcs grid (advance atP k.toNat)
      let mine : Int := ((drawsBetween (advance atP k.toNat) f.random).getD 1000 : Nat)
      let died := f.hits.any (·.strike.died)
      if k + mine == pDraws || (died && k + mine ≤ pDraws) then frame? := some f
    let f := match frame? with
      | some f => f
      | none => useFrame w owner u control mouse npcs grid atP
    if f.hits.isEmpty && frame?.isSome then idleP := pDraws
    -- the module's generator must reach the native end-of-stage state (a kill adds checkDead / loot draws after it)
    let endP := advance atP pDraws.toNat
    let pDied := f.hits.any (·.strike.died)
    t := t.check (sameState f.random endP || (pDied && (drawsBetween f.random endP 80).isSome))
      s!"{name} t{i+1}: UpdatePlayers stream after the module differs from vanilla"
    t := t.check (frame?.isSome) s!"{name} t{i+1}: no consistent draw split (stage draws {pDraws})"
    if f.started then t := if w.shoot > 0 then { t with stabs := t.stabs + 1 } else { t with swings := t.swings + 1 }
    for h in f.hits do
      t := { t with hits := t.hits + 1, crits := t.crits + (if h.strike.crit then 1 else 0), kills := t.kills + (if h.strike.died then 1 else 0) }
    u := f.use
    let pre := s!"{name} t{i+1}"
    t := t.check (u.direction == num (field P "pl.direction")) s!"{pre} direction {u.direction}"
    t := t.check (u.itemAnimation == (num (field P "pl.itemAnimation")).toNat && u.itemAnimationMax == (num (field P "pl.itemAnimationMax")).toNat)
      s!"{pre} itemAnimation {u.itemAnimation}/{u.itemAnimationMax} vs {num (field P "pl.itemAnimation")}/{num (field P "pl.itemAnimationMax")}"
    t := t.check (u.itemTime == (num (field P "pl.itemTime")).toNat && u.itemTimeMax == (num (field P "pl.itemTimeMax")).toNat)
      s!"{pre} itemTime {u.itemTime}/{u.itemTimeMax} vs {num (field P "pl.itemTime")}/{num (field P "pl.itemTimeMax")}"
    t := t.check (u.releaseUseItem == jb (field P "pl.releaseUseItem")) s!"{pre} releaseUseItem"
    t := t.check (u.attackCD == (num (field P "pl.attackCD")).toNat) s!"{pre} attackCD {u.attackCD} vs {num (field P "pl.attackCD")}"
    t := t.check (u.itemRotation.toBits == (bits (field P "pl.itemRotation")).toBits) s!"{pre} itemRotation {hexOf u.itemRotation} vs {str (field P "pl.itemRotation")}"
    let loc := vec (field P "pl.itemLocation")
    t := t.check (u.itemLocation.x.toBits == loc.x.toBits && u.itemLocation.y.toBits == loc.y.toBits) s!"{pre} itemLocation {vecStr u.itemLocation} vs {vecStr loc}"
    t := t.check (u.frontArm.enabled == jb (field P "pl.compositeFrontArm.enabled") &&
                  u.frontArm.stretch == (num (field P "pl.compositeFrontArm.stretch")).toNat &&
                  u.frontArm.rotation.toBits == (bits (field P "pl.compositeFrontArm.rotation")).toBits)
      s!"{pre} front arm {u.frontArm.enabled}/{u.frontArm.stretch}/{hexOf u.frontArm.rotation}"
    let (_, box) := meleeHitbox w owner u
    let nb := field P "meleeHitbox"
    t := t.check (box.x == num (field nb "x") && box.y == num (field nb "y") && box.w == num (field nb "w") && box.h == num (field nb "h"))
      s!"{pre} hitbox {repr box}"
    if hasNpc then
      t := t.check (u.hitCooldown[0]! == num (field P "npc.meleeNPCHitCooldown")) s!"{pre} meleeNPCHitCooldown {u.hitCooldown[0]!} vs {num (field P "npc.meleeNPCHitCooldown")}"
      if npcPre.isSome && (f.hits.size > 0 || (npcPre.map (·.life)) != some (num (field P "npc.life"))) then
        let n := if f.npcs.size > 0 then f.npcs[0]! else blank
        t := compareNpc t s!"{pre} P" n P
    -- the stab
    match f.stab with
    | some s => stab := some s; t := compareStab t s!"{pre} spawn" s P false
    | none => pure ()
    -- UpdateProjectiles
    let npcN := if hasNpc then some (npcOf (field tk "N") blank) else none
    match stab with
    | some s =>
      if s.active then
        let npcsJ : Array Npc := match npcN with | some n => #[n] | none => #[]
        let (s', npcs', hits, rngOut, _) := s.updateFrame owner u.direction owner.meleeCrit npcsJ grid atJ
        let mine := (drawsBetween atJ rngOut 80).getD 1000
        for h in hits do
          t := { t with hits := t.hits + 1, crits := t.crits + (if h.strike.crit then 1 else 0), kills := t.kills + (if h.strike.died then 1 else 0) }
        let died := hits.any (·.strike.died)
        let endJ := advance atJ jDraws.toNat
        t := t.check ((mine == jDraws.toNat && sameState rngOut endJ) || (died && mine ≤ jDraws.toNat && (drawsBetween rngOut endJ 80).isSome))
          s!"{pre} projectile draws {mine} vs {jDraws}"
        stab := some s'
        t := compareStab t s!"{pre} J" s' J true
        if hasNpc && (hits.size > 0 || (npcN.map (·.life)) != some (num (field J "npc.life"))) then
          t := compareNpc t s!"{pre} J" npcs'[0]! J
          t := t.check (npcs'[0]!.immune == (num (field J "npc.immune1")).toNat) s!"{pre} J immune"
      else t := t.check (jDraws == 0) s!"{pre} projectile stage draws without a stab"
    | none => t := t.check (jDraws == 0) s!"{pre} projectile stage draws without a stab"
    prevPos := owner.position
    npcPre := if hasNpc then some (npcOf J blank) else none
  return t

def main (args : List String) : IO UInt32 := do
  let dir := "../native/work/"
  let index ← IO.ofExcept (Json.parse (← IO.FS.readFile (dir ++ "replay_index.json")))
  let names : List String := match index.getObj? with
    | .ok o => o.keys
    | .error _ => []
  let names := if args.isEmpty then names else names.filter (fun (n : String) => args.any (fun a => (n.splitOn a).length > 1))
  let mut total := 0
  let mut bad := 0
  let mut sums := (0, 0, 0, 0)
  let mut lines : Array String := #[]
  for n in names do
    let trace ← IO.ofExcept (Json.parse (← IO.FS.readFile (dir ++ n ++ ".json")))
    let t := replay n trace (arr (index.getObjValD n))
    total := total + t.checks
    bad := bad + t.fails
    sums := (sums.1 + t.swings + t.stabs, sums.2.1 + t.hits, sums.2.2.1 + t.crits, sums.2.2.2 + t.kills)
    let line := s!"{n}: {t.checks - t.fails}/{t.checks} checks; uses {t.swings + t.stabs}, hits {t.hits} (crit {t.crits}, kills {t.kills})"
    IO.println line
    lines := lines.push line
    for note in t.notes do IO.println s!"    {note}"
  IO.println s!"TOTAL {total - bad}/{total} checks agree over {names.length} traces ({sums.1} uses started, {sums.2.1} NPC hits, {sums.2.2.1} crits, {sums.2.2.2} kills)"
  return if bad == 0 then 0 else 1
