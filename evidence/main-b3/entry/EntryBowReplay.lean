import Lean.Data.Json
import Lean4Terria.OriginalSession

/-! main-b3: the BowUse native corpus (`BowProbe.cs`, native.json) at the PRODUCTION entry: every frame is one
`OriginalSession.State.step` (held = the frame's `use`, a target cell, the cursor in world coordinates, the probe's
screen as the viewport) with the Wooden Bow in slot 0 of a session started from a real world (`start`, no forest),
`selectionLive` with slot 0 selected (so a cursor stack is ammo, not the held item). Seeded per case from frame 0's
`before`: the 58 carried slots + cursor, timing, release latch, lastItemUseAttemptSuccess, direction, itemRotation,
revolverCritChanceBonus, the item stream (`seed`); `Projectile.slotGenerations` carries across cases as in the probe
process. The body is put back on each frame's `before` position / size / gfxOffY (the probe does not move the player).
Compared per frame with `after` / `rngAfter` / `spawned`: timing, reuseDelay, use flags, direction, itemRotation bits,
all 59 slots, the spawned arrow's slot and ProjectileKey generation, and the stream DRAW COUNT: a frame's draws minus the
same frame with an empty hand (Player.Update's other draws + the ItemCheck Next(3) both have) must equal the native
ItemCheck samples − 1. The probe ran ItemCheck alone, so values, itemRotation and revolverCritChanceBonus (aim after this
frame's fall in a real world, the Next(3) roll) are not comparable here; PoolBowReplay checks them at leaf level. NOT at entry (no session producer): ammo-conservation / quiver / archery flags set directly
by the probe (natively equipment or buffs), reversed gravity. The arrow's flight is not compared here (the probe's
arena is not a real world; the flight is the PlayerArrows corpus through the pool).
Usage: `EntryBowReplay WORLD.wld native.json`. -/
open Lean Lean4Terria

private def field (value : Json) := value.getObjValD
private def int (value : Json) := value.getInt?.toOption.getD 0
private def nat (value : Json) := (int value).toNat
private def arr (value : Json) := value.getArr?.toOption.getD #[]
private def str (value : Json) := value.getStr?.toOption.getD ""
private def flag (value : Json) := value.getBool?.toOption.getD false
private def f32 (value : Json) := Float32.ofBits (nat value).toUInt32
private def ints (value : Json) : Array Int := (arr value).map int

def unsupportedFlags : List String :=
  ["ammoPotion", "ammoBox", "ammoCost80", "ammoCost75", "huntressAmmoCost90", "chloroAmmoCost80", "magicQuiver", "archery"]

def stackOf (s : Json) (pre : Nat) : Option OriginalItems.Stack :=
  let t := nat (arr s)[0]!
  let n := int (arr s)[1]!
  if t == 0 || n ≤ 0 then none else some { item := t.toUInt16, count := n.toNat, prefixId := if t == 39 then pre.toUInt8 else 0 }

def slotsOf (st : OriginalSession.State) : Array (Nat × Int) :=
  let one (o : Option OriginalItems.Stack) : Nat × Int := match o with
    | some s => (s.item.toNat, (s.count : Int))
    | none => (0, 0)
  (st.carriedItems.map one).push (one st.mouseItem)

def nativeSlots (n : Json) : Array (Nat × Int) :=
  (arr (field n "inventory")).map fun s =>
    let t := nat (arr s)[0]!
    let c := int (arr s)[1]!
    if t == 0 || c ≤ 0 then (0, 0) else (t, c)

def main (args : List String) : IO UInt32 := do
  let archive ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile args[0]!)).mapError IO.userError)
  let base ← IO.ofExcept ((OriginalSession.start archive.terrain .declared).mapError IO.userError)
  let doc ← IO.ofExcept (Json.parse (← IO.FS.readFile args[1]!))
  let mut generations := base.combat.projectiles.generations
  let mut fails := 0
  let mut cases := 0
  let mut frames := 0
  let mut shots := 0
  let mut sounds := 0
  let mut streamFails := 0
  let mut streamShown := 0
  let mut expectedBoundaries := 0
  let mut genKnown := true
  let mut offsets : Std.HashMap Nat Int := {}
  let mut resynced := 0
  let mut skipped : Array String := #[]
  for c in arr (field doc "cases") do
    let label := str (field c "label")
    let names := (arr (field c "flags")).map str
    let rows := arr (field c "frames")
    let b0 := field rows[0]! "before"
    if names.any unsupportedFlags.contains || (f32 (field b0 "gravDir")).toBits != (1 : Float32).toBits then
      skipped := skipped.push label; continue
    cases := cases + 1
    let pre := nat (field (field (field c "items") "bow") "prefix")
    let inv := arr (field b0 "inventory")
    let carried : OriginalItems.Inventory := (Array.range base.carriedItems.size).map fun i => stackOf inv[i]! pre
    let mut st : OriginalSession.State := { (base.setCarriedItems carried) with
      mouseItem := stackOf inv[base.carriedItems.size]! pre
      selectionLive := true, selection := { base.selection with selected := 0 }
      itemRandom := UnifiedRandom.seed (int (field c "seed"))
      itemUse := { itemAnimation := nat (field b0 "itemAnimation"), itemAnimationMax := nat (field b0 "itemAnimationMax")
                   itemTime := nat (field b0 "itemTime"), itemTimeMax := nat (field b0 "itemTimeMax") }
      lastItemUseAttemptSuccess := flag (field b0 "lastItemUseAttemptSuccess")
      revolverCritChanceBonus := int (field b0 "revolverCritChanceBonus")
      player := { base.player with direction := int (field b0 "direction") }
      health := if names.contains "frozen" then
          { base.health with buffType := base.health.buffType.set! 0 47, buffTime := base.health.buffTime.set! 0 100000 }
        else base.health
      combat := { base.combat with
        projectiles := { base.combat.projectiles with generations }
        use := { base.combat.use with releaseUseItem := flag (field b0 "releaseUseItem"), itemRotation := f32 (field b0 "itemRotation") } } }
    let screen := ints (field c "screen")
    let view : OriginalForestGuideArrow.Viewport :=
      { position := ⟨Float32.ofInt screen[0]!, Float32.ofInt screen[1]!⟩, width := screen[2]!.toNat, height := screen[3]!.toNat }
    -- the audible corpus (bow-arrow-audio v2): the probe's sound gates through the desktop entry (stepClient)
    let a := field c "audio"
    let audio : Option OriginalTileHitEffects.Context := (a.getObj?.toOption).map fun _ =>
      { audioSupported := true, soundVolume := f32 (field a "soundVolume")
        cameraCenter := ⟨f32 (arr (field a "cameraCenter"))[0]!, f32 (arr (field a "cameraCenter"))[1]!⟩
        maxWorldViewWidth := f32 (field a "maxWorldViewWidth"), attenuationDistance := f32 (field a "attenuationDistance") }
    offsets := {}
    let e2e := (label.splitOn "e2e").length > 1 || (label.splitOn "end-to-end").length > 1
    let shotsAtCaseStart := shots
    let mut dead := false
    for row in rows do
      if dead then break
      let tag := s!"{label} frame {nat (field row "frame")}"
      let before := field row "before"
      let pos : OriginalCollision.Vector := ⟨f32 (arr (field before "position"))[0]!, f32 (arr (field before "position"))[1]!⟩
      st := { st with player := { st.player with body := { st.player.body with
        position := pos, velocity := ⟨0, 0⟩, width := nat (field before "width"), height := nat (field before "height")
        gfxOffY := f32 (field before "gfxOffY") } } }
      let mouse := ints (field row "mouse")
      let cell : OriginalMining.Cell := { x := (pos.x / 16).toUInt64.toNat, y := (pos.y / 16).toUInt64.toNat }
      let mouseW := some (Float32.ofInt (screen[0]! + mouse[0]!), Float32.ofInt (screen[1]! + mouse[1]!))
      let run (s : OriginalSession.State) : OriginalSession.State := match audio with
        | none => s.step {} 0 (flag (field row "use")) (some cell) (mouse := mouseW) (projectileViewport := some view)
        | some ctx => s.stepClient {} { mouseLeft := flag (field row "use"), tileHitContext := some ctx } (some cell) {}
            (mouse := mouseW) (projectileViewport := some view)
      let after := run st
      -- the same frame with an empty hand: Player.Update's own draws + the shared ItemCheck Next(3)
      let baseline := run (st.setCarriedItems (st.carriedItems.set! 0 none))
      if let some (_, why) := after.combat.npcBoundary then
        IO.println s!"BOUNDARY {tag}: {why}"
        -- S03's documented boundary: a Flaming Arrow (type 2) has no owner; the probe kept allocating, so the slot
        -- generations of the later cases are resynchronised per slot (offset fixed at the slot's next spawn)
        if (why.splitOn "NewProjectile type 2 ").length > 1 then expectedBoundaries := expectedBoundaries + 1; genKnown := false
        else fails := fails + 1
        dead := true; continue
      let n := field row "after"
      let mut diffs : Array String := #[]
      let t := after.itemUse
      let lt : List Int := [t.itemAnimation, t.itemAnimationMax, t.itemTime, t.itemTimeMax, 0]
      let nt : List Int := [int (field n "itemAnimation"), int (field n "itemAnimationMax"), int (field n "itemTime"),
        int (field n "itemTimeMax"), int (field n "reuseDelay")]
      if lt != nt then diffs := diffs.push s!"timing lean {lt} native {nt}"
      -- itemRotation / revolverCritChanceBonus: aim after this frame's fall and the stream position (see header)
      let lf := (after.combat.use.releaseUseItem, after.lastItemUseAttemptSuccess, after.player.direction)
      let nf := (flag (field n "releaseUseItem"), flag (field n "lastItemUseAttemptSuccess"), int (field n "direction"))
      if lf != nf then diffs := diffs.push s!"flags lean {repr lf} native {repr nf}"
      if slotsOf after != nativeSlots n then diffs := diffs.push "inventory"
      let drawn := after.itemRandom.state.2 - st.itemRandom.state.2
      let base := baseline.itemRandom.state.2 - st.itemRandom.state.2
      let samples := (arr (field row "samples")).size
      -- an empty hand's native ItemCheck draws the shared Next(3) unless crowd-controlled (frozen: ItemCheck returns first)
      let shared : Int := if names.contains "frozen" then 0 else 1
      if drawn - base != (samples : Int) - shared then
        streamFails := streamFails + 1
        if streamShown < 3 then
          streamShown := streamShown + 1
          IO.println s!"STREAM {tag}: bow frame {drawn}, empty hand {base}, native ItemCheck samples {samples} (expected difference {(samples : Int) - shared})"
      for sp in arr (field row "spawned") do
        let slot := nat (field sp "whoAmI")
        match after.combat.projectileAt slot with
        | .woodenArrow _ =>
          let g : Int := after.combat.projectiles.generations.getD slot 0
          let ng : Int := nat (field (field sp "key") "generation")
          -- cases the entry skips still allocated in the probe process: the offset is fixed per case at the slot's
          -- first spawn, later spawns of the case must follow it
          let off := offsets[slot]?
          -- end-to-end cases: after the first shot, slot reuse depends on the arrow's flight into the probe's NPC,
          -- which the real world does not have (flight = PlayerArrows corpus through the pool, leaf level)
          let flightDependent := e2e && shots > shotsAtCaseStart
          match off with
          | some o => if g + o != ng && !flightDependent then diffs := diffs.push s!"slot {slot} generation lean {g}+{o} native {ng}"
          | none => offsets := offsets.insert slot (ng - g); resynced := resynced + 1
          shots := shots + 1
        | _ => diffs := diffs.push s!"no Wooden Arrow in slot {slot}"
      if audio.isSome then
        let plays := (arr (field row "voiceOps")).filter fun o => str (field o "kind") == "play" && str (field o "asset") == "Sounds/Item_5"
        -- pitch = Next(-6, 7) on the UpdatePlayers stream: not comparable at the entry (see header); volume / pan are
        let np := plays.map fun o => ((f32 (field o "volume")).toBits, (f32 (field o "pan")).toBits)
        let lp := after.bowUseSounds.map fun x => (x.volume.toBits, x.pan.toBits)
        if np != lp then diffs := diffs.push s!"Item_5 plays lean {repr lp} native {repr np}"
        sounds := sounds + lp.size
      if diffs.isEmpty then
        frames := frames + 1; st := after
      else
        fails := fails + 1; dead := true
        IO.println s!"FAIL {tag}: {"; ".intercalate diffs.toList}"
    generations := st.combat.projectiles.generations
  IO.println s!"stream draw-count mismatches: {streamFails} frames"
  IO.println s!"documented boundaries (Flaming Arrow, no owner): {expectedBoundaries}; generation offsets resynced {resynced}"
  IO.println s!"entry bow: cases {cases}, frames {frames}, shots {shots}, Item_5 plays {sounds}, failures {fails}; not at entry {skipped.size}: {skipped}"
  return if fails == 0 && streamFails == 0 then 0 else 1
