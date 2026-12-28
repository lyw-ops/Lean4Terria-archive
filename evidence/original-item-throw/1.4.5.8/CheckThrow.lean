import Lean.Data.Json
import Lean4Terria.OriginalItemThrow
import Lean4Terria.OriginalWorld
import Lean4Terria.OriginalTileRules

/-! Replays every captured vanilla frame (results/<set>.cases.json) through `OriginalItemThrow.step` and
compares the inventory, the cursor, `noThrow`, `releaseThrow`, `Main.mouseRightRelease`, the started drop
animation, and every new world item (slot, type, stack, prefix, position and velocity bits, wet, age,
grabDelayTime, grabDelayPlayer, enemyGrabDelayTime). In a full-world run it also compares all 401
`Main.item` slots after emergency stacking. It then checks the pickup-delay timelines against `Delays`.
usage: lake env lean --run CheckThrow.lean <dir> <set> [--control <name>]
controls (expected to fail): no-emergency | grab-delay-99 | no-wet | velocity-no-player -/

open Lean Lean4Terria OriginalCollision OriginalItems OriginalItemThrow

private def jn (j : Json) : Int := match j.getInt? with | .ok n => n | .error _ => match j.getBool? with | .ok true => 1 | _ => 0
private def jb (j : Json) : Bool := jn j != 0
private def arr (j : Json) : Array Json := (j.getArr?).toOption.getD #[]
private def get (j : Json) (k : String) : Json := j.getObjValD k
private def f32 (j : Json) : Float32 := Float32.ofBits (jn j).toNat.toUInt32
private def vec (j : Json) : Vector := ⟨f32 (arr j)[0]!, f32 (arr j)[1]!⟩
private def bits (v : Float32) : Nat := v.toBits.toNat

private def stackAt (row : Array Json) (i : Nat) : Option Stack :=
  let t := jn row[i]!
  let n := jn row[i+1]!
  let fav := row.size > i + 3 && jb row[i+3]!
  if t > 0 && n > 0 then
    some { item := t.toNat.toUInt16, count := n.toNat, prefixId := (jn row[i+2]!).toNat.toUInt8, favorite := fav }
  else none

private def inventoryOf (j : Json) : Inventory := Id.run do
  let mut inv : Inventory := Array.replicate 58 none
  for r in arr j do
    let row := arr r
    inv := inv.set! (jn row[0]!).toNat (stackAt row 1)
  return inv

private def invRows (inv : Inventory) : Array (Nat × Nat × Nat × Nat × Bool) := Id.run do
  let mut out := #[]
  for i in [0:min 58 inv.size] do
    if let some s := inv[i]! then out := out.push (i, s.item.toNat, s.count, s.prefixId.toNat, s.favorite)
  return out

private def expRows (j : Json) : Array (Nat × Nat × Nat × Nat × Bool) :=
  (arr j).map fun r => let row := arr r
    ((jn row[0]!).toNat, (jn row[1]!).toNat, (jn row[2]!).toNat, (jn row[3]!).toNat, jb row[4]!)

private def worldOf (j : Json) : WorldItems := Id.run do
  let mut w : WorldItems := Array.replicate 400 none
  for r in arr j do
    let row := arr r
    let some stack := stackAt #[row[1]!, row[2]!, row[3]!] 0 | continue
    let d : Drop := { stack, position := ⟨f32 row[4]!, f32 row[5]!⟩,
                      velocity := ⟨0, 0⟩, age := (jn row[6]!).toNat }
    w := w.set! (jn row[0]!).toNat (some d)
  return w

/-- [slot, type, stack, prefix, pxBits, pyBits, age] -/
private def dropRow (slot : Nat) (d : Drop) : Array Nat :=
  #[slot, d.stack.item.toNat, d.stack.count, d.stack.prefixId.toNat, bits d.position.x, bits d.position.y, d.age]

private def kindOf : Nat → OriginalWorld.LiquidKind
  | 1 => .lava | 2 => .honey | 3 => .shimmer | _ => .water

private def advance (rng : UnifiedRandom) : Nat → UnifiedRandom
  | 0 => rng
  | k + 1 => advance (rng.next 0 2).2 k

structure Tally where
  cases : Nat := 0
  ok : Nat := 0
  fields : Nat := 0
  worldSlots : Nat := 0
  spawns : Nat := 0
  offsets : Array (String × Nat) := #[]
  excluded : Nat := 0

def main (args : List String) : IO UInt32 := do
  let dir := args[0]!
  let set := args[1]!
  let control := if args.length > 3 && args[2]! == "--control" then args[3]! else ""
  let root ← IO.ofExcept (Json.parse (← IO.FS.readFile s!"{dir}/results/{set}.cases.json"))
  let bytes ← IO.FS.readBinFile s!"{dir}/harness/source/seed42_small.wld"
  let terrain ← IO.ofExcept ((OriginalWorld.decode bytes).mapError IO.userError)
  let mut tally : Tally := {}
  let mut bad : Array String := #[]
  for c in arr (get root "cases") do
    let name := (get c "scenario").getStr?.toOption.getD "?"
    let frame := jn (get c "frame")
    let tag := s!"{name}#{frame}"
    let excluded := (get c "excluded").getStr?.toOption.getD ""
    if !excluded.isEmpty then
      tally := { tally with excluded := tally.excluded + 1 }
      continue
    let mut t := terrain
    for l in arr (get c "liquids") do
      let r := arr l
      let (x, y) := ((jn r[0]!).toNat, (jn r[1]!).toNat)
      let old := (t.tile? x y).getD default
      t := (t.replaceTile x y { old with liquid := some { kind := kindOf (jn r[3]!).toNat, amount := (jn r[2]!).toNat.toUInt8 } }).getD t
    let grid := Grid.ofTerrain t OriginalTileRules.collision
    let ctl := get c "controls"
    let controls : Controls := {
      controlThrow := jb (get ctl "controlThrow"), playerInventory := jb (get ctl "playerInventory")
      drawingPlayerChat := jb (get ctl "drawingPlayerChat"), mouseRight := jb (get ctl "mouseRight")
      mouseRightRelease := jb (get ctl "mouseRightRelease"), mouseInterface := jb (get ctl "mouseInterface") }
    let st := get c "state"
    let state : State := {
      inventory := inventoryOf (get st "inventory"), mouse := stackAt (arr (get st "mouse")) 0
      selected := (jn (get st "selected")).toNat, releaseThrow := jb (get st "releaseThrow"), noThrow := (jn (get st "noThrow")).toNat }
    let b := get c "body"
    let body : OriginalPlayerCollision.Body := {
      position := vec (get b "position"), velocity := vec (get b "velocity")
      width := (jn (get b "width")).toNat, height := (jn (get b "height")).toNat }
    let direction := jn (get c "direction")
    let world := worldOf (get c "world")
    let rngSpec := get c "rng"
    let seed := jn (get rngSpec "seed")
    let direct := jb (get rngSpec "direct")
    let gate := jb (get c "gate")
    let exp := get c "expect"
    let compare := (arr (get c "compare")).map (jn · |>.toNat)
    let expWorld : Std.HashMap Nat (Array Nat) := (arr (get c "expectWorld")).foldl (init := {}) fun m r =>
      let row := (arr r).map (jn · |>.toNat)
      m.insert row[0]! row
    let spawned : Std.HashMap Nat (Array Nat) := (arr (get c "spawned")).foldl (init := {}) fun m r =>
      let row := (arr r).map (jn · |>.toNat)
      m.insert row[0]! row
    let attempt (rng : UnifiedRandom) : OriginalItemThrow.Result × Array String := Id.run do
      let env : Env := { grid, body, direction, world, rng }
      let (env, controls) := match control with
        | "no-wet" => ({ env with grid := Grid.ofTerrain terrain OriginalTileRules.collision }, controls)
        | "velocity-no-player" => ({ env with body := { body with velocity := ⟨0, 0⟩ } }, controls)
        | "no-emergency" => ({ env with shimmering := fun _ => true }, controls)   -- every item excluded from MemoStackableItems
        | _ => (env, controls)
      let r := step gate controls env state
      let r := if control == "grab-delay-99" then
          { r with spawns := r.spawns.map fun s => { s with drop := { s.drop with delays := { s.delays with grabDelay := s.delays.grabDelay.min 99 } } } } else r
      let mut errs : Array String := #[]
      let r := (arr (get c "pickedUp")).foldl (init := r) fun r p =>
        match stackAt (arr p) 0 with
        | some s => { r with state := { r.state with inventory := (OriginalItems.store r.state.inventory s).1 } }
        | none => r
      if invRows r.state.inventory != expRows (get exp "inventory") then
        errs := errs.push s!"inventory lean {invRows r.state.inventory} vanilla {expRows (get exp "inventory")}"
      let m := match r.state.mouse with
        | some s => #[s.item.toNat, s.count, s.prefixId.toNat, if s.favorite then 1 else 0]
        | none => #[0, 0, 0, 0]
      let em := (arr (get exp "mouse")).map (jn · |>.toNat)
      if m != em then errs := errs.push s!"mouse lean {m} vanilla {em}"
      if r.state.noThrow != (jn (get exp "noThrow")).toNat then errs := errs.push s!"noThrow lean {r.state.noThrow}"
      if r.state.releaseThrow != jb (get exp "releaseThrow") then errs := errs.push "releaseThrow"
      if (controls.mouseRightRelease && !r.consumedRightClick) != jb (get exp "mouseRightRelease") then errs := errs.push "mouseRightRelease"
      if r.startedAnimation != jb (get exp "animationStarted") then errs := errs.push s!"animation lean {r.startedAnimation}"
      if r.blockedItemUse && !jb (get exp "delayUseItem") then errs := errs.push "delayUseItem"
      -- world items
      let leanSlots := r.spawns.map (·.slot)
      for s in leanSlots do
        if !compare.contains s then errs := errs.push s!"lean spawned at {s}, vanilla did not"
      for slot in compare do
        let leanRow : Option (Array Nat) :=
          if slot == 400 then (r.spawns.find? (·.slot == 400)).map fun sp => dropRow 400 sp.drop
          else (r.world[slot]?.join).map (dropRow slot)
        if leanRow != expWorld[slot]? then errs := errs.push s!"slot {slot} lean {leanRow} vanilla {expWorld[slot]?}"
      for sp in r.spawns do
        if let some row := spawned[sp.slot]? then
          -- an unseeded frame's random overflow velocity cannot be predicted: compare the rest
          let row := if rngSpec.isNull && sp.ownership == .inventoryOverflow then
              (row.set! 7 (bits sp.drop.velocity.x)).set! 8 (bits sp.drop.velocity.y) else row
          let player := if sp.delays.grabDelayAllPlayers then 255 else if sp.ownership == .inventoryOverflow then 0 else 1
          let got := #[bits sp.drop.velocity.x, bits sp.drop.velocity.y, if sp.drop.liquid.wet then 1 else 0,
                       sp.delays.grabDelay, player, sp.delays.enemyGrabDelay]
          if got != row.extract 7 13 then errs := errs.push s!"spawn {sp.slot} lean {got} vanilla {row.extract 7 13}"
      return (r, errs)
    let mut outcome := attempt (UnifiedRandom.seed (if rngSpec.isNull then 0 else seed))
    if !rngSpec.isNull && !direct then
      -- native Player.Update draws Main.rand before dropItemCheck: find how many
      let mut found := false
      let usesRng := (attempt (UnifiedRandom.seed seed)).1.spawns.any (·.ownership == .inventoryOverflow)
      for k in [0:(if usesRng then 400 else 0)] do
        let o := attempt (advance (UnifiedRandom.seed seed) k)
        if o.2.isEmpty then
          outcome := o; found := true
          tally := { tally with offsets := tally.offsets.push (tag, k) }
          break
      if !found then outcome := attempt (UnifiedRandom.seed seed)
    tally := { tally with cases := tally.cases + 1, fields := tally.fields + 7 + compare.size, worldSlots := tally.worldSlots + compare.size,
                          spawns := tally.spawns + outcome.1.spawns.size }
    if outcome.2.isEmpty then tally := { tally with ok := tally.ok + 1 }
    else bad := bad.push s!"{tag}: {outcome.2.toList.take 4}"
  -- pickup-delay timelines: the item is untouched by GrabItems (no velocity change, still active) while the delay
  -- from the previous item phase is above 0, and the delay/age bookkeeping matches `Delays`
  let mut tl := 0
  let mut tlOk := 0
  let timelines := get root "timelines"
  match timelines with
  | .obj kvs =>
    for (nm, rows) in kvs.toArray do
      let rows := (arr rows).map fun r => (arr r).map jn
      let dropDelay : Nat := if control == "grab-delay-99" then 99 else defaultGrabDelay
      let mut okAll := true
      let mut firstTouch : Option Nat := none
      for i in [1:rows.size] do
        let r := rows[i]!
        let p := rows[i-1]!
        let prevDelay := p[3]!          -- after the previous item phase
        let touched := r[1]! == 0 || r[8]! != r[6]! || r[9]! != r[7]! || r[10]! == 1
        if touched && firstTouch.isNone then firstTouch := some (r[0]!.toNat)
        if prevDelay > 0 && touched then okAll := false
        -- item phase: grabDelay - 1 (floored at 0) and age + 1
        if r[1]! == 1 && (r[3]! != max (0 : Int) (r[2]! - 1) || r[5]! != r[4]! + 1) then okAll := false
      -- spawned in frame 1 with dropDelay, first touchable in the player phase of frame 1 + dropDelay
      if rows[0]![2]! != (dropDelay : Int) then okAll := false
      if firstTouch.any (· < 1 + dropDelay) then okAll := false
      tl := tl + 1
      if okAll then tlOk := tlOk + 1
      else bad := bad.push s!"timeline {nm}: first touch {firstTouch}"
      IO.println s!"timeline {nm}: first grab/pull in player phase of frame {firstTouch} (drop frame 1, grabDelay {rows[0]![2]!})"
  | _ => pure ()
  for line in bad.toList.take 25 do IO.println s!"MISMATCH {line}"
  for (tag, k) in tally.offsets do IO.println s!"rng: {tag} matched after {k} Main.rand draws inside Player.Update before dropItemCheck"
  IO.println s!"{set}{if control.isEmpty then "" else s!" control={control}"}: {tally.ok}/{tally.cases} frames, {tally.spawns} spawns, {tally.worldSlots} world slots compared; delay timelines {tlOk}/{tl}; excluded {tally.excluded} (3822 held)"
  return if tally.ok == tally.cases && tlOk == tl then 0 else 1
