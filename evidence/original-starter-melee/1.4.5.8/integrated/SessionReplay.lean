import Lean.Data.Json
import Lean4Terria.OriginalSession

open Lean Lean4Terria
open OriginalCollision (Vector single)
open OriginalWorld (Header Tile TileRun Terrain)

private def field (j : Json) (key : String) : Json := j.getObjValD key
private def num (j : Json) : Int := j.getInt?.toOption.getD 0
private def dec (j : Json) : Float := match j with
  | .num n => n.toFloat
  | _ => 0
private def str (j : Json) : String := j.getStr?.toOption.getD ""
private def arr (j : Json) : Array Json := j.getArr?.toOption.getD #[]
private def jbool (j : Json) : Bool := j.getBool?.toOption.getD false
private def point (j : Json) : Int × Int :=
  ((dec (arr j)[0]!).toInt64.toInt, (dec (arr j)[1]!).toInt64.toInt)

private def bits (j : Json) : UInt32 :=
  ((str j).toList.drop 2).foldl (fun acc c =>
    16 * acc + (if c.isDigit then c.toNat - 48 else c.toNat - 87).toUInt32) 0

private def vecBits (j : Json) : UInt32 × UInt32 := (bits (arr j)[0]!, bits (arr j)[1]!)
private def vec (v : Vector) : UInt32 × UInt32 := (v.x.toBits, v.y.toBits)

private def arena (j : Json) : Terrain :=
  let hasWall := str (field j "variant") == "wall"
  let header : Header :=
    { name := "combat fixture", seed := toString (num (field j "seed")), generatorVersion := 0
      id := 0, width := 4200, height := 1200, gameMode := 0, spawnX := 2057, spawnY := 296
      surface := dec (field j "surface"), rockLayer := dec (field j "rockLayer")
      sectionOffsets := #[], dayTime := jbool (field j "dayTime") }
  let air : Tile := {}
  let dirt : Tile := { id := some 0 }
  let stone : Tile := { id := some 1 }
  let floor : Array TileRun := #[{endY := 296, tile := air}, {endY := 298, tile := dirt}, {endY := 1200, tile := air}]
  let wall : Array TileRun := #[{endY := 289, tile := air}, {endY := 296, tile := stone},
    {endY := 298, tile := dirt}, {endY := 1200, tile := air}]
  { header, columns := (Array.range 4200).map fun x => if hasWall && x == 2059 then wall else floor }

private def advance (r : UnifiedRandom) (n : Nat) : UnifiedRandom :=
  (List.range n).foldl (fun g _ => g.nextInt.2) r

private def nextSamples (random : UnifiedRandom) : Array Int := Id.run do
  let mut random := random
  let mut samples := #[]
  for _ in [:55] do
    let (sample, next) := random.nextInt
    samples := samples.push sample
    random := next
  return samples

private def nativeSamples (table : Array Int) (last : Nat) : Array Int := Id.run do
  let mut table := table
  let mut samples := #[]
  for i in [:55] do
    let x := (last + i) % 55 + 1
    let y := (x + 20) % 55 + 1
    let sample := table[x]! - table[y]!
    let sample := if sample == 2147483647 then sample - 1
      else if sample < 0 then sample + 2147483647 else sample
    table := table.set! x sample
    samples := samples.push sample
  return samples

private def check [BEq α] [Repr α] (path : String) (index : Nat) (label : String) (actual expected : α) :
    IO Unit := do
  unless actual == expected do
    throw (IO.userError s!"{path} frame {index}: {label} Lean {repr actual} original {repr expected}")

private def replay (path : String) : IO Nat := do
  let test ← IO.ofExcept <| Json.parse (← IO.FS.readFile path)
  let name := str (field test "name")
  let (x, y) := point (field test "slime")
  let (px, py) := point (field test "position")
  let terrain := arena test
  let id := (num (field test "weapon")).toNat.toUInt16
  let variant := str (field test "variant")
  let contact := variant == "contact" || variant == "contact_death"
  let game ← IO.ofExcept (OriginalSession.start terrain)
  let mut game := { game.addGreenSlime x y with
    player := { body := { position := ⟨single px, single py⟩, velocity := ⟨0, 0⟩, fallStart := py / 16 } }
    inventory := (Array.replicate 50 none).set! 0 (some <| OriginalItems.Stack.ofItem id) }
  if contact then
    game := { game with health := { game.health with
      immune := false, immuneTime := 0, immuneNoBlink := false
      statLife := if variant == "contact_death" then 4 else 100 } }
  else
    let actors := game.combat.actors.modify 0 fun actor =>
      match actor with
      | .greenSlime slime =>
        .greenSlime { slime with
          damage := 0, defDamage := 0
          knockBackResist := if variant.startsWith "still" then 0 else slime.knockBackResist
          ai1 := if variant == "still_heart" then 58 else if variant == "still_money" then 71 else 0 }
      | other => other
    let health := if variant == "still_heart" then { game.health with statLife := 70 } else game.health
    game := { game with combat := { game.combat with actors }, health }
  let ticks := arr (field test "ticks")
  let mut playerDraws : Nat := 0
  let mut projectileDraws : Nat := 0
  for idx in [:ticks.size] do
    let t := ticks[idx]!
    let player := field t "P"
    let npc := field t "N"
    let last := field t "J"
    let keys := (arr (field t "keys")).map str
    let (mx, my) := point (field t "mouse_px")
    let tryCheck {α : Type} [BEq α] [Repr α] := @check α _ _ name (idx + 1)
    let old := game
    game := game.step
      { left := keys.contains "Left", right := keys.contains "Right", jump := keys.contains "Jump" }
      0 (keys.contains "MouseLeft") none false (some (single mx, single my))
    let body := game.player.body
    tryCheck "player.position" (vec body.position) (vecBits (field player "pl.position"))
    tryCheck "player.velocity" (vec body.velocity) (vecBits (field player "pl.velocity"))
    tryCheck "player.direction" game.player.direction (num (field player "pl.direction"))
    tryCheck "player.life" game.health.statLife (num (field player "pl.statLife"))
    if contact then
      tryCheck "player.immune" game.health.immune (jbool (field player "pl.immune"))
      tryCheck "player.immuneTime" game.health.immuneTime (num (field player "pl.immuneTime"))
      if variant == "contact_death" then
        tryCheck "player.dead" game.health.dead (jbool (field player "pl.dead"))
        tryCheck "player.deathTimer" game.health.respawnTimer (num (field player "pl.respawnTimer"))
    let use := game.combat.use
    tryCheck "player.animation" (game.itemUse.itemAnimation : Int) (num (field player "pl.itemAnimation"))
    tryCheck "player.animationMax" (game.itemUse.itemAnimationMax : Int) (num (field player "pl.itemAnimationMax"))
    tryCheck "player.itemTime" (game.itemUse.itemTime : Int) (num (field player "pl.itemTime"))
    tryCheck "player.release" use.releaseUseItem (jbool (field player "pl.releaseUseItem"))
    tryCheck "player.attackCooldown" (use.attackCD : Int) (num (field player "pl.attackCD"))
    tryCheck "player.hitCooldown" use.hitCooldown[0]! (num (field player "npc.meleeNPCHitCooldown"))
    if use.itemAnimation > 0 then
      tryCheck "player.itemRotation" use.itemRotation.toBits (bits (field player "pl.itemRotation"))
      tryCheck "player.itemLocation" (vec use.itemLocation) (vecBits (field player "pl.itemLocation"))
      tryCheck "player.frontArm" use.frontArm.enabled (jbool (field player "pl.compositeFrontArm.enabled"))
      if use.frontArm.enabled then
        tryCheck "player.frontArm.stretch" (use.frontArm.stretch : Int) (num (field player "pl.compositeFrontArm.stretch"))
        tryCheck "player.frontArm.rotation" use.frontArm.rotation.toBits (bits (field player "pl.compositeFrontArm.rotation"))
    let slime := game.combat.slimes[0]!
    tryCheck "NPC active after projectiles" slime.active (jbool (field last "npc.active"))
    tryCheck "NPC life after projectiles" slime.life (num (field last "npc.life"))
    tryCheck "NPC position after projectiles" (vec slime.position) (vecBits (field last "npc.position"))
    tryCheck "NPC velocity after projectiles" (vec slime.velocity) (vecBits (field last "npc.velocity"))
    tryCheck "NPC immunity after projectiles" slime.immune[0]! (num (field last "npc.immune1"))
    tryCheck "NPC sprite frame" slime.frameY (26 * num (field last "npc.frameY"))
    for (val, key) in #[(slime.ai0, "npc.ai0"), (slime.ai1, "npc.ai1"), (slime.ai2, "npc.ai2"), (slime.ai3, "npc.ai3")] do
      tryCheck key val.toBits (bits (field last key))
    tryCheck "NPC RNG draws" game.combat.npcRandom.inext
      ((old.combat.npcRandom.inext + (num (field npc "rng_draws")).toNat) % 55)
    let projectile := game.combat.stab
    tryCheck "stab active" projectile.isSome (jbool (field last "pr0.active"))
    if let some stab := projectile then
      tryCheck "stab position" (vec stab.position) (vecBits (field last "pr0.position"))
      tryCheck "stab velocity" (vec stab.velocity) (vecBits (field last "pr0.velocity"))
      tryCheck "stab rotation" stab.rotation.toBits (bits (field last "pr0.rotation"))
      tryCheck "stab alpha" stab.alpha (num (field last "pr0.alpha"))
      tryCheck "stab timeLeft" stab.timeLeft (num (field last "pr0.timeLeft"))
      tryCheck "stab ai0" stab.ai0.toBits (bits (field last "pr0.ai0"))
    let items := game.worldItems.zipIdx.filterMap fun (item, i) => item.map (i, ·)
    let nativeItems := arr (field last "itemsAfter")
    tryCheck "world item count after movement" items.size nativeItems.size
    for ((i, item), native) in items.zip nativeItems do
      let get kind := field last s!"drop{i}.{kind}"
      tryCheck "world item slot" (i : Int) (num (field native "slot"))
      tryCheck "world item type" (item.stack.item.toNat : Int) (num (field native "type"))
      tryCheck "world item stack" (item.stack.count : Int) (num (field native "stack"))
      tryCheck "world item position" (vec item.position) (vecBits (get "position"))
      tryCheck "world item velocity" (vec item.velocity) (vecBits (get "velocity"))
      tryCheck "world item age" (item.age : Int) (num (get "timeSinceItemSpawned"))
      tryCheck "world item grab delay" (item.delays.grabDelay : Int) (num (get "grabDelayTime"))
      tryCheck "world item pulled" item.beingGrabbed (jbool (get "beingGrabbed"))
    let inventory := game.carriedItems.map fun item => match item with
      | none => #[0, 0, 0]
      | some stack => #[(stack.item.toNat : Int), stack.count, stack.prefixId.toNat]
    let nativeInventory := (arr (field last "inventoryAfter")).extract 0 58
    tryCheck "carried inventory" inventory (nativeInventory.map fun j => (arr j).map num)
    playerDraws := playerDraws + (num (field player "rng_draws")).toNat
    projectileDraws := projectileDraws + (num (field last "rng_draws")).toNat
    tryCheck "player RNG including loot and Classic contact death" (nextSamples game.itemRandom)
      (nativeSamples ((arr (field t "rng_P")).map num) playerDraws)
    tryCheck "projectile RNG including loot" (nextSamples game.combat.projectileRandom)
      (nativeSamples ((arr (field t "rng_J")).map num) projectileDraws)
  IO.println s!"{name}: {ticks.size} frames"
  return ticks.size

private def contactBoundary (path : String) : IO Unit := do
  let samples ← IO.ofExcept <| Json.parse (← IO.FS.readFile path)
  for sample in arr samples do
    let name := str (field sample "name")
    let (x, y) := point (field sample "player")
    let (sx, sy) := point (field sample "slime")
    let npc : OriginalGreenSlime.Slime := { position := ⟨single sx - 10.5, single sy - 17⟩ }
    let body : OriginalPlayerCollision.Body := { position := ⟨single x, single y⟩, velocity := ⟨0, 0⟩ }
    let life := num (field sample "life")
    let immunity := num (field sample "immunity")
    let health : OriginalPlayerLiquidHealth.Health :=
      { statLife := life, statLifeMax := life, statLifeMax2 := life, immuneTime := immunity
        immune := immunity > 0, lifeRegenTime := 67 }
    let combat : OriginalCombat.State := { actors := #[.greenSlime npc] }
    let seed := UnifiedRandom.seed (num (field sample "seed"))
    let (body, health, _, rng, _) := combat.contact body health seed (num (field sample "defense"))
    let data := field sample "observed"
    check name 0 "life" health.statLife (num (field data "statLife"))
    check name 0 "immune time" health.immuneTime (num (field data "immuneTime"))
    check name 0 "immune" health.immune (jbool (field data "immune"))
    check name 0 "regeneration delay" health.lifeRegenTime.toBits (bits (field data "lifeRegenTime"))
    check name 0 "knockback" (vec body.velocity) (vecBits (field data "velocity"))
    check name 0 "fall start" body.fallStart (num (field data "fallStart"))
    check name 0 "random draws" rng.nextInt.1 (advance seed (num (field sample "draws")).toNat).nextInt.1
  IO.println s!"Contact boundaries: {(arr samples).size} cases"

def main (args : List String) : IO Unit := do
  let contact :: frames := args | throw (IO.userError "Expected the contact data and frame captures.")
  contactBoundary contact
  let mut total := 0
  for path in frames do total := total + (← replay path)
  IO.println s!"{frames.length} cases, {total} frames"
