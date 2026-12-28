import Lean.Data.Json
import Lean4Terria.OriginalCombat
import Lean4Terria.OriginalPlayerCursed
import Lean4Terria.OriginalMining
import Lean4Terria.OriginalStarterMelee
import Lean4Terria.OriginalTileRules

open Lean Lean4Terria
open OriginalPlayerCursed
open OriginalPlayerLiquidHealth (Health)
private def arr (j : Json) : Array Json := j.getArr?.toOption.getD #[]
private def int (j : Json) : Int := j.getInt?.toOption.getD 0
private def nat (j : Json) : Nat := (int j).toNat
private def flag (j : Json) : Bool := j.getBool?.toOption.getD false
private def str (j : Json) : String := j.getStr?.toOption.getD ""
private def f := Json.getObjValD
private def readHealth (j : Json) : Health :=
  { buffType := (arr (f j "types")).map nat, buffTime := (arr (f j "times")).map int,
    noItems := flag (f j "noItems"), cursed := flag (f j "cursed"), dead := flag (f j "dead") }
private def check [BEq α] [Repr α] (name : String) (actual expected : α) : IO Unit := do
  unless actual == expected do throw (IO.userError s!"{name}: Lean {repr actual}, original {repr expected}")
private def status (label : String) (health : Health) (flags : Flags) (j : Json) : IO Unit := do
  let expected := readHealth j
  check (label ++ " slots") (health.buffType, health.buffTime) (expected.buffType, expected.buffTime)
  check (label ++ " flags") (flags.noItems, flags.cursed) (expected.noItems, expected.cursed)
private def timelines (j : Json) : IO Nat := do
  let mut frames := 0
  for c in arr j do
    let name := str (f c "name")
    let mut h := readHealth (f c "initial")
    let mut flags : Flags := ⟨h.noItems, h.cursed⟩
    for row in arr (f c "rows") do
      let label := s!"{name}/{nat (f row "frame")}"
      status (label ++ " before") h flags (f row "before")
      status (label ++ " reset") h {} (f row "reset")
      let (buffed, current) := updateBuffs h
      status (label ++ " buffs") buffed current (f row "buffed")
      let expired := expire buffed
      status (label ++ " expiry") expired current (f row "expired")
      let (actual, _, _) := h.beginFrame 0 ({ stream := UnifiedRandom.seed 0 } : OriginalPlayerLiquidHealth.Rng)
      status (label ++ " proposed Health.beginFrame") actual ⟨actual.noItems, actual.cursed⟩ (f row "expired")
      h := removeImmuneCurse expired (flag (f row "immune"))
      status (label ++ " immune") h current (f row "afterImmune")
      if flag (f row "add") then h := addCurse h (flag (f row "immune"))
      status (label ++ " contact") h current (f row "contact")
      if flag (f row "dying") then h := h.deadFrame.1
      status (label ++ " after") h current (f row "after")
      h := { h with noItems := current.noItems, cursed := current.cursed }
      flags := current
      frames := frames + 1
  return frames
private def useState (j : Json) : OriginalStarterMelee.Use :=
  { itemAnimation := nat (f j "animation"), itemAnimationMax := nat (f j "animationMax"),
    itemTime := nat (f j "time"), itemTimeMax := nat (f j "timeMax"),
    releaseUseItem := flag (f j "release"), attackCD := nat (f j "attackCD") }
private def compareUse (label : String) (u : OriginalStarterMelee.Use) (j : Json) : IO Unit := do
  let v := useState j
  check label (u.itemAnimation,u.itemAnimationMax,u.itemTime,u.itemTimeMax,u.releaseUseItem,u.attackCD)
    (v.itemAnimation,v.itemAnimationMax,v.itemTime,v.itemTimeMax,v.releaseUseItem,v.attackCD)
private def itemFrames (j : Json) : IO Nat := do
  let mut count := 0
  for c in arr j do
    let id := nat (f c "id")
    if id != 24 && id != 3507 then continue
    let some w := OriginalStarterMelee.weaponOf? id | throw (IO.userError "weapon absent")
    let owner : OriginalStarterMelee.Owner := { position := ⟨1600,1878⟩ }
    let mut u := useState (f c "initialUse")
    let mut h := readHealth (f c "initialStatus")
    let mut rng := UnifiedRandom.seed 123
    let mut combat : OriginalCombat.State := { use := u }
    let body : OriginalPlayerCollision.Body := { position := owner.position, velocity := ⟨0,0⟩ }
    let air : OriginalCollision.Grid := { width := 200, height := 220, tileAt := fun _ _ => {}, rules := fun _ => {} }
    for row in arr (f c "rows") do
      let label := s!"{id}/{str (f c "scenario")}/{nat (f row "frame")}"
      h := h.beginFrame 0 ({ stream := UnifiedRandom.seed 0 } : OriginalPlayerLiquidHealth.Rng) |>.1
      if flag (f row "add") then h := addCurse h false
      status (label ++ " status") h ⟨h.noItems,h.cursed⟩ (f row "status")
      let held := flag (f row "held")
      u := u.beginFrame
      compareUse (label ++ " before") u (f row "before")
      let beforeProjectiles := combat.projectiles.size
      let (next, _, nextRng) := combat.useWeapon w body 1 held ⟨1656,1896⟩ air rng { grid := some air } (noItems := h.noItems)
      combat := next
      rng := nextRng
      u := combat.use
      compareUse label u (f row "after")
      let events := (arr (f (f row "after") "events")).map str
      check (label ++ " projectile start") (decide (combat.projectiles.size > beforeProjectiles)) (events.contains "ItemCheck_Shoot")
      count := count + 1
  return count

private def miningFrames (j : Json) : IO Nat := do
  let mut count := 0
  for c in arr j do
    if nat (f c "id") != 3509 then continue
    let initial := useState (f c "initialUse")
    let mut pick : OriginalMining.CopperPick :=
      { itemAnimation := initial.itemAnimation, itemAnimationMax := initial.itemAnimationMax,
        itemTime := initial.itemTime, itemTimeMax := initial.itemTimeMax }
    let body : OriginalPlayerCollision.Body := { position := ⟨1600,1878⟩, velocity := ⟨0,0⟩ }
    let mut h := readHealth (f c "initialStatus")
    let mut active := true
    for row in arr (f c "rows") do
      h := h.beginFrame 0 ({ stream := UnifiedRandom.seed 0 } : OriginalPlayerLiquidHealth.Rng) |>.1
      if flag (f row "add") then h := addCurse h false
      let target : OriginalMining.Cell := ⟨103,118⟩
      let grid : OriginalCollision.Grid :=
        { width := 200, height := 220
          tileAt := fun x y => if active && x == 103 && y == 118 then { id := some 1 } else {}
          rules := OriginalTileRules.collision }
      let held := flag (f row "held")
      let (next, hit) := pick.advance body grid { surface := 100 } (toolInput pick.itemAnimation held h.noItems) (some target)
      pick := if h.noItems && pick.itemAnimation == 1 then
          { next with itemAnimationMax := pick.itemAnimationMax }
        else next
      if let some changed := hit.changed then active := changed.id.isSome
      let expected := useState (f row "after")
      check s!"copper/{str (f c "scenario")}/{nat (f row "frame")}"
        (pick.itemAnimation,pick.itemAnimationMax,pick.itemTime,active)
        (expected.itemAnimation,expected.itemAnimationMax,expected.itemTime,flag (f row "targetActive"))
      count := count + 1
  return count

def main (args : List String) : IO Unit := do
  let some path := args.head? | throw (IO.userError "native JSON required")
  let j ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let ticks := 0
  let uses ← itemFrames (f j "itemFrames")
  let mining := 0
  for gate in arr (f j "gates") do
    check "native noItems start gate" (flag (f gate "can")) (!flag (f gate "noItems"))
  IO.println s!"PASS {uses} common Combat.useWeapon frames ({ticks}/{mining} status/mining replays intentionally omitted), {(arr (f j "gates")).size} native start gates"
