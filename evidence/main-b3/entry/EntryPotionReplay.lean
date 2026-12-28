import Lean4Terria.OriginalSession
import Lean4Terria.OriginalPotionBuffs
import Std.Data.HashMap


/-! main-b3: the PotionBuffProbe corpus (shipped Mono; real ResetEffects / UpdateBuffs / ItemCheck) replayed at the
PRODUCTION entry: every `F` frame is one `OriginalSession.State.step` (Player.Update → potionbuffs-update →
useSelected → potionbuffs-dispatch / air path) on a session started from a real world (`start`, no forest).
Per case the session is seeded from the `C` line: the 44 buff slots in `health`, the potion in inventory slot 0
(selected 0), `itemUse` / release latch / lastItemUseAttemptSuccess, the previous `potionStats`. Before each frame the
body is put back on the probe's position (the probe does not move the player). Compared per frame: stats after
UpdateBuffs (`potionStats`), Shine lights (`potionLights`), slots after ItemCheck (`health`), the use state and the held
stack. Paused frames (Main.gamePaused) and the `addbuff` / `fulldrink` families (direct AddBuff calls, one bare
ItemCheck) have no State.step form and are counted as not-at-entry.
Usage: `EntryPotionReplay WORLD.wld CORPUS [MAX_FAILURE_LINES]`. -/

open Lean4Terria.OriginalPotionBuffs
open Lean4Terria.OriginalCandleBuffs (Slots)

def hexNat (s : String) : Nat :=
  s.foldl (fun acc c =>
    let d := if c.isDigit then c.toNat - '0'.toNat else if 'A' ≤ c ∧ c ≤ 'F' then c.toNat - 'A'.toNat + 10
      else c.toNat - 'a'.toNat + 10
    acc * 16 + d) 0
def f32h (s : String) : Float32 := Float32.ofBits (hexNat s).toUInt32
def strip (s : String) : String :=
  String.ofList ((s.toList.dropWhile (·.isWhitespace)).reverse.dropWhile (·.isWhitespace)).reverse
def int (s : String) : Int := s.toInt?.getD (-999999999)
def hex32 (f : Float32) : String :=
  let s := String.ofList (Nat.toDigits 16 f.toBits.toNat) |>.toUpper
  String.ofList (List.replicate (8 - s.length) '0') ++ s
def words (s : String) : List String := (s.splitOn " ").filter (· ≠ "")
def parts (line : String) : Array String := ((line.splitOn " | ").map strip).toArray

def parseSlots (s : String) : Slots := Id.run do
  let mut types : Array Nat := #[]
  let mut times : Array Int := #[]
  for e in s.splitOn "," do
    match e.splitOn ":" with
    | [a, b] => types := types.push a.toNat!; times := times.push (int b)
    | _ => pure ()
  return { types, times }
def showSlots (s : Slots) : String :=
  ",".intercalate ((List.range s.types.size).map fun i => s!"{s.types[i]!}:{s.times[i]!}")

def bit (s : String) (i : Nat) : Bool := (s.get? ⟨i⟩).getD '0' == '1'

/-- `Use()` of the probe: 12 fields. -/
def parseUse (ws : List String) : Use × Held :=
  let a := ws.toArray
  let n (i : Nat) := int a[i]!
  ({ itemAnimation := n 0, itemAnimationMax := n 1, itemTime := n 2, itemTimeMax := n 3, reuseDelay := n 4,
     controlUseItem := n 5 == 1, releaseUseItem := n 6 == 1, pendingItemReuse := n 7 == 1,
     lastItemUseAttemptSuccess := n 8 == 1, altFunctionUse := n 9 },
   { type := (n 10).toNat, stack := n 11 })
def showUse (u : Use) (h : Held) : String :=
  s!"{u.itemAnimation} {u.itemAnimationMax} {u.itemTime} {u.itemTimeMax} {u.reuseDelay} {if u.controlUseItem then 1 else 0} " ++
  s!"{if u.releaseUseItem then 1 else 0} {if u.pendingItemReuse then 1 else 0} {if u.lastItemUseAttemptSuccess then 1 else 0} " ++
  s!"{u.altFunctionUse} {h.type} {h.stack}"

/-- `Stats()` of the probe: ints, floats, a 19-char bool string, the immune list, oldLuckPotion, luckPotion. -/
def parseStats (ws : List String) : Stats :=
  let a := ws.toArray
  let b := a[8]!
  { statDefense := int a[0]!, lifeRegen := int a[1]!, moveSpeed := f32h a[2]!, magicDamage := f32h a[3]!,
    thorns := f32h a[4]!, arrowDamage := f32h a[5]!, pickSpeed := f32h a[6]!, lavaOpacity := f32h a[7]!,
    lavaImmune := bit b 0, fireWalk := bit b 1, gills := bit b 2, manaRegenBuff := bit b 3, slowFall := bit b 4,
    findTreasure := bit b 5, invis := bit b 6, nightVision := bit b 7, enemySpawns := bit b 8, waterWalk := bit b 9,
    archery := bit b 10, detectCreature := bit b 11, gravControl := bit b 12, ignoreWater := bit b 13,
    accFlipper := bit b 14, noItems := bit b 15, cursed := bit b 16, onFire := bit b 17, luckNeedsSync := bit b 18,
    immuneOnFire := a[9]! == "24;_", oldLuckPotion := (int a[10]!).toNat, luckPotion := (int a[11]!).toNat }
def bs (x : Bool) : String := if x then "1" else "0"
def showStats (s : Stats) : String :=
  s!"{s.statDefense} {s.lifeRegen} {hex32 s.moveSpeed} {hex32 s.magicDamage} {hex32 s.thorns} {hex32 s.arrowDamage} " ++
  s!"{hex32 s.pickSpeed} {hex32 s.lavaOpacity} " ++
  String.join ([s.lavaImmune, s.fireWalk, s.gills, s.manaRegenBuff, s.slowFall, s.findTreasure, s.invis, s.nightVision,
    s.enemySpawns, s.waterWalk, s.archery, s.detectCreature, s.gravControl, s.ignoreWater, s.accFlipper, s.noItems,
    s.cursed, s.onFire, s.luckNeedsSync].map bs) ++
  s!" {if s.immuneOnFire then "24;_" else "_"} {s.oldLuckPotion} {s.luckPotion}"
def showLights (ls : Array Light) : String :=
  " ".intercalate (toString ls.size :: ls.toList.map fun l => s!"{l.x}:{l.y}:{hex32 l.r}:{hex32 l.g}:{hex32 l.b}")

open Lean4Terria

structure Case where
  id : String := ""
  family : String := ""
  state : Option OriginalSession.State := none
  pos : OriginalCollision.Vector := ⟨0, 0⟩
  dead : Bool := false

def bump (m : Std.HashMap String Nat) (k : String) (n : Nat := 1) := m.insert k (m.getD k 0 + n)

def main (args : List String) : IO UInt32 := do
  let world := args[0]!
  let lines ← IO.FS.lines args[1]!
  let maxShow := (args.getD 2 "20").toNat!
  let archive ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile world)).mapError IO.userError)
  let base ← IO.ofExcept ((OriginalSession.start archive.terrain .declared).mapError IO.userError)
  let mut c : Case := {}
  let mut fails := 0
  let mut shown := 0
  let mut frames := 0
  let mut drinks := 0
  let mut consumed := 0
  let mut lights := 0
  let mut cursedPress := 0
  let mut pendingFrames := 0
  let mut zeroStackFrames := 0
  let mut cases : Std.HashMap String (Nat × Nat × Nat) := {}
  let mut notEntry : Std.HashMap String Nat := {}
  let mut oos : Std.HashMap String Nat := {}
  for line in lines do
    let p := parts line
    let ws := words (p.getD 0 "")
    if line.startsWith "C " then
      let fam := ws.getD 2 ""
      let (n, f, o) := cases.getD fam (0, 0, 0)
      cases := cases.insert fam (n + 1, f, o)
      c := { id := ws.getD 1 "", family := fam }
      if fam == "addbuff" || fam == "fulldrink" then
        notEntry := bump notEntry s!"{fam} cases"; c := { c with dead := true }; continue
      let bodyA := (words (p.getD 1 "")).toArray
      if bodyA[4]! == "1" then
        notEntry := bump notEntry "paused cases (Main.gamePaused)"; c := { c with dead := true }; continue
      let slots := parseSlots (p.getD 2 "")
      let (use, held) := parseUse (words (p.getD 3 ""))
      -- probe fuzz no session item reaches: a pending reuseDelay (no potion sets one; the session has no field),
      -- a body that is not the player's 20×42 (Player.Update restores it before UpdateBuffs)
      if use.altFunctionUse != 0 then
        notEntry := bump notEntry "initial altFunctionUse ≠ 0"; c := { c with dead := true }; continue
      if use.reuseDelay != 0 then
        notEntry := bump notEntry "initial reuseDelay ≠ 0"; c := { c with dead := true }; continue
      if int bodyA[2]! != 20 || int bodyA[3]! != 42 then
        notEntry := bump notEntry "body not 20×42"; c := { c with dead := true }; continue
      let stats := parseStats (words (p.getD 4 ""))
      let body := { base.player.body with
        position := ⟨f32h bodyA[0]!, f32h bodyA[1]!⟩, velocity := ⟨0, 0⟩
        width := (int bodyA[2]!).toNat, height := (int bodyA[3]!).toNat }
      let stack : Option OriginalItems.Stack :=
        if held.type == 0 || held.stack ≤ 0 then none else some { item := held.type.toUInt16, count := held.stack.toNat }
      let st : OriginalSession.State := { base with
        player := { base.player with body }
        health := { base.health with buffType := slots.types, buffTime := slots.times }
        inventory := base.inventory.set! 0 stack
        itemUse := { itemAnimation := use.itemAnimation.toNat, itemAnimationMax := use.itemAnimationMax.toNat
                     itemTime := use.itemTime.toNat, itemTimeMax := use.itemTimeMax.toNat }
        lastItemUseAttemptSuccess := use.lastItemUseAttemptSuccess
        potionStats := stats
        combat := { base.combat with use := { base.combat.use with releaseUseItem := use.releaseUseItem } } }
      c := { c with state := some st, pos := body.position }
      continue
    if line.startsWith "F " && !c.dead then
      let some st := c.state | continue
      let ctrl := ws.getD 3 "0" == "1"
      -- the probe does not move the player: put the body back where the case declared it
      let pos := c.pos
      let st := { st with player := { st.player with body := { st.player.body with position := pos, velocity := ⟨0, 0⟩ } } }
      let cell : OriginalMining.Cell := { x := (pos.x / 16).toUInt64.toNat, y := (pos.y / 16).toUInt64.toNat }
      let before := st
      let after := st.step {} 0 ctrl (some cell)
      -- headless (silent) potion ItemCheck: no draw beyond the same frame with an empty hand (the shared Next(3))
      let emptyHand : OriginalSession.State := { st with inventory := st.inventory.set! 0 none }
      let empty := emptyHand.step {} 0 ctrl (some cell)
      let extra := (after.itemRandom.state.2 - st.itemRandom.state.2) - (empty.itemRandom.state.2 - st.itemRandom.state.2)
      if let some (_, why) := after.combat.npcBoundary then
        let (n, f, o) := cases.getD c.family (0, 0, 0)
        cases := cases.insert c.family (n, f, o + 1); oos := bump oos why; c := { c with dead := true }; continue
      frames := frames + 1
      let heldAfter : Held := match after.inventory[0]?.join with
        | some s => { type := s.item.toNat, stack := s.count }
        | none => { type := 0, stack := 0 }
      let u : Use := { itemAnimation := after.itemUse.itemAnimation, itemAnimationMax := after.itemUse.itemAnimationMax
                       itemTime := after.itemUse.itemTime, itemTimeMax := after.itemUse.itemTimeMax
                       controlUseItem := ctrl, releaseUseItem := after.combat.use.releaseUseItem
                       lastItemUseAttemptSuccess := after.lastItemUseAttemptSuccess }
      let (nu, nh) := parseUse (words (p.getD 5 ""))
      -- LIMIT (counted, reported): the session has no Player.pendingItemReuse (declared false) and no stack-0 item
      -- (native keeps the drunk potion's type with stack 0 until the animation ends, IL_0783 TurnToAir)
      if nu.pendingItemReuse then pendingFrames := pendingFrames + 1
      if nh.type != 0 && nh.stack == 0 then zeroStackFrames := zeroStackFrames + 1
      let nu := { nu with pendingItemReuse := false }
      let nh : Held := if nh.stack == 0 then { type := 0, stack := 0 } else nh
      let slotsAfter : Slots := { types := after.health.buffType, times := after.health.buffTime }
      let mut diffs : Array String := #[]
      if showStats after.potionStats != strip (p.getD 1 "") then
        diffs := diffs.push s!"stats\n  lean   {showStats after.potionStats}\n  native {p.getD 1 ""}"
      if showLights after.potionLights != strip (p.getD 2 "") then
        diffs := diffs.push s!"lights lean {showLights after.potionLights} native {p.getD 2 ""}"
      if showSlots slotsAfter != p.getD 6 "" then
        diffs := diffs.push s!"slots after ItemCheck\n  lean   {showSlots slotsAfter}\n  native {p.getD 6 ""}"
      if extra != 0 then diffs := diffs.push s!"stream: the potion frame drew {extra} beyond an empty hand"
      if showUse u heldAfter != showUse nu nh then
        diffs := diffs.push s!"use lean {showUse u heldAfter} native {p.getD 5 ""}"
      if diffs.isEmpty then
        lights := lights + after.potionLights.size
        if showSlots slotsAfter != p.getD 4 "" then drinks := drinks + 1
        let hb := (before.inventory[0]?.join).map (·.count) |>.getD 0
        if heldAfter.stack < hb then consumed := consumed + 1
        if ctrl && after.potionStats.noItems && before.itemUse.itemAnimation == 0 then cursedPress := cursedPress + 1
        c := { c with state := some after }
      else
        fails := fails + 1
        let (n, f, o) := cases.getD c.family (0, 0, 0)
        cases := cases.insert c.family (n, f + 1, o)
        if shown < maxShow then
          shown := shown + 1
          IO.println s!"FAIL case {c.id} {c.family} frame {ws.getD 2 ""} ctrl {ctrl}: {"; ".intercalate diffs.toList}"
        c := { c with dead := true }
  for (k, (n, f, o)) in cases.toList.mergeSort (fun x y => x.1 ≤ y.1) do
    IO.println s!"{k}: cases {n} failed {f} boundary {o}"
  for (k, n) in notEntry.toList do IO.println s!"  not at entry: {k}: {n}"
  for (k, n) in oos.toList do IO.println s!"  boundary {k}: {n}"
  IO.println s!"entry frames compared {frames}: drinks {drinks} consumptions {consumed} lights {lights} cursedBlockedPresses {cursedPress}"
  IO.println s!"limits (masked, counted): native pendingItemReuse true {pendingFrames} frames; native stack-0 held potion {zeroStackFrames} frames"
  IO.println s!"TOTAL failures {fails}"
  return if fails == 0 then 0 else 1
