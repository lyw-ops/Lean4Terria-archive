import Lean.Data.Json
import Lean4Terria.OriginalMiningTools
import Lean4Terria.OriginalItemUse
import Lean4Terria.OriginalPlayerActions
/-! main-B copy: every frame goes through `OriginalPlayerActions.actionOf` + `usePickaxe` (the session entry)
instead of the inline caller recipe; everything compared is unchanged from the leaf replay.

Frame-by-frame replay of the native pickaxe capture (replay-input.json, from compact.py).
Injected from native per frame: Main.rand and the dust-pool occupancy at
ItemCheck_UseMiningTools entry (ItemCheck's swing sound and the Nightmare Pickaxe's swing dust are
outside this module). Carried by Lean across frames: swing timing (OriginalItemUse.Timing), poundRelease,
terrain, frame numbers, HitTile, world items, KillTile effect state.
Compared per frame: entry timing, events between entry and exit (bits), RNG at exit, player outputs,
all 501 HitTile slots + order + buffer, the box cells, world items. -/
open Lean Lean4Terria OriginalCollision OriginalForestGuideArrow OriginalWorld
open OriginalMiningTools

private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def n (j : Json) := j.getNat?.toOption.getD 0
private def i (j : Json) := j.getInt?.toOption.getD 0
private def b (j : Json) := j.getBool?.toOption.getD false
private def s (j : Json) := j.getStr?.toOption.getD ""
private def f := Json.getObjValD
private def bits (j : Json) : Float32 := Float32.ofBits (n j).toUInt32
private def vec (j : Json) : Vector := ⟨bits (arr j)[0]!, bits (arr j)[1]!⟩

private def rngOf (j : Json) : UnifiedRandom :=
  let a := arr j
  ⟨(a.extract 0 56).map fun x => Int32.ofInt (i x), n a[56]!⟩
private def rngList (r : UnifiedRandom) : Array Int := (r.state.1.map Int32.toInt).push r.state.2

private def tileOf (c : Array Json) : Tile :=
  let active := n c[2]! == 1
  let liquid := n c[4]!
  { id := if active then some (n c[3]!).toUInt16 else none
    liquid := if liquid > 0 then some ⟨if n c[5]! == 1 then .lava else .water, liquid.toUInt8⟩ else none
    shape := if n c[6]! == 1 then .halfBlock else if n c[7]! != 0 then .slope (n c[7]!).toUInt8 else .full }

private def emptyTerrain (w h : Nat) : Terrain :=
  { header := { name := "mining-tools fixture", seed := "", generatorVersion := 0, id := 0, width := w, height := h,
                gameMode := 0, spawnX := 0, spawnY := 0, surface := 100, rockLayer := 150, sectionOffsets := #[] }
    columns := Array.replicate w #[{ endY := h, tile := default }] }

/-- Native event → comparable string; Lean event → the same rendering. -/
private def nativeEvent (e : Json) : String :=
  match s (f e "kind") with
  | "actual" => s!"actual {i (f e "x")},{i (f e "y")}"
  | "pick" => s!"pick {i (f e "x")},{i (f e "y")} {n (f e "power")}"
  | "addDamage" => s!"addDamage slot{n (f e "slot")} {i (f e "damage")} update={b (f e "update")}"
  | "addDamageResult" => s!"= {i (f e "result")}"
  | "kill" => s!"kill {i (f e "x")},{i (f e "y")} fail={b (f e "fail")}"
  | "soundRequest" => s!"sound type{n (f e "type")} {i (f e "x")},{i (f e "y")} style{n (f e "style")} vol{n (f e "volume")} pitch{n (f e "pitch")}"
  | "soundReturn" => if b (f e "played") then s!"played vol{n (f e "volume")} pan{n (f e "pan")} pitch{n (f e "pitch")}" else "silent"
  | "dust" => s!"dust slot{n (f e "slot")} type{n (f e "type")} p{(arr (f e "position")).map n} v{(arr (f e "velocity")).map n} s{n (f e "scale")} r{n (f e "rotation")} a{i (f e "alpha")} g{b (f e "noGravity")} c{n (f e "color")} f{(arr (f e "frame")).map i}"
  | "item" => s!"item slot{n (f e "slot")} type{n (f e "type")} x{n (f e "stack")} p{(arr (f e "position")).map n} v{(arr (f e "velocity")).map n}"
  | "square" => s!"square {i (f e "x")},{i (f e "y")}"
  | "tileFrameReset" => s!"frameReset {i (f e "x")},{i (f e "y")}"
  | "addWater" => s!"addWater {i (f e "x")},{i (f e "y")}"
  | k => s!"?{k}"

private def leanEvents (st : State) (es : Array Event) : Array String := Id.run do
  let mut out := #[]
  for e in es do
    match e with
    | .actual x y => out := out.push s!"actual {x},{y}"
    | .pick x y p => out := out.push s!"pick {x},{y} {p}"
    | .addDamage slot d u r => out := (out.push s!"addDamage slot{slot} {d} update={u}").push s!"= {r}"
    | .kill x y fl => out := out.push s!"kill {x},{y} fail={fl}"
    | .sound req played =>
      out := out.push s!"sound type{req.typeId} {req.x},{req.y} style{req.style} vol{req.volumeScale.toBits} pitch{req.pitchOffset.toBits}"
      out := out.push (match played with
        | some p => s!"played vol{p.volume.toBits} pan{p.pan.toBits} pitch{p.pitch.toBits}"
        | none => "silent")
    | .dust p =>
      out := out.push s!"dust slot{p.slot} type{p.request.typeId} p{#[p.position.x.toBits.toNat, p.position.y.toBits.toNat]} v{#[p.velocity.x.toBits.toNat, p.velocity.y.toBits.toNat]} s{p.scale.toBits} r{p.rotation.toBits} a{p.request.alpha} g{p.noGravity} c{p.request.color} f{#[p.frame.x, p.frame.y, p.frame.w, p.frame.h]}"
    | .drop slot item =>
      let d := (st.items[slot]?).join
      let (pos, vel) := match d with
        | some d => (#[d.position.x.toBits.toNat, d.position.y.toBits.toNat], #[d.velocity.x.toBits.toNat, d.velocity.y.toBits.toNat])
        | none => (#[], #[])
      out := out.push s!"item slot{slot} type{item} x{(d.map (·.stack.count)).getD 0} p{pos} v{vel}"
    | .square x y => out := out.push s!"square {x},{y}"
    | .centreFrame x y => out := out.push s!"frameReset {x},{y}"
    | .addWater x y => out := out.push s!"addWater {x},{y}"
  return out

def main (args : List String) : IO UInt32 := do
  let [path] := args | throw (IO.userError "usage: miningreplay replay-input.json")
  let j ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let mut total := 0
  let mut passed := 0
  let mut outsideDraws := 0
  for sc in arr (f j "scenarios") do
    let name := s (f sc "name")
    let item := f sc "item"
    let pick : Pickaxe := Pickaxe.mk (n (f item "type")) (n (f item "pick")) (n (f item "axe"))
      (n (f item "hammer")) (n (f item "useTime")) (n (f item "useAnimation")) (i (f item "tileBoost"))
    match OriginalPlayerActions.actionOf pick.itemType with
    | .pickaxe p => unless p == pick do throw (IO.userError s!"{name}: actionOf stats differ from native SetDefaults")
    | _ => throw (IO.userError s!"{name}: actionOf does not dispatch item {pick.itemType} as a pickaxe")
    let rules : Rules :=
      { maxTilesX := n (f sc "maxTilesX"), maxTilesY := n (f sc "maxTilesY"),
        worldSurface := ((f sc "worldSurface").getNum?.toOption.map (·.toFloat)).getD 0,
        tileRangeX := i (f sc "tileRangeX"), tileRangeY := i (f sc "tileRangeY"),
        getGoodWorld := b (f sc "getGoodWorld") }
    let screen := vec (f sc "screenPosition")
    let ctx : OriginalTileHitEffects.Context :=
      { audioSupported := true, soundVolume := bits (f j "soundVolume"),
        cameraCenter := ⟨screen.x + 960, screen.y + 540⟩ }
    let view : Viewport := { position := screen, width := 1920, height := 1080 }
    let mut terrain := emptyTerrain rules.maxTilesX rules.maxTilesY
    for c in arr (f sc "startBox") do
      let c := arr c
      terrain := (terrain.replaceTile (n c[0]!) (n c[1]!) (tileOf c)).getD terrain
    let mut st : State :=
      { terrain, items := #[], random := UnifiedRandom.seed 0,
        effects := some { context := ctx, pool := { viewport := some view } } }
    let mut timing : OriginalItemUse.Timing := {}
    let mut poundRelease := b (f sc "startPoundRelease")
    let mut prevExit : Option UnifiedRandom := none
    let mut scPass := 0
    let mut firstDiff : Option String := none
    let frames := arr (f sc "frames")
    for fr in frames do
      total := total + 1
      let t := n (f fr "t")
      let hold := b (f fr "hold")
      let entry := f fr "entry"
      let mut diffs : Array String := #[]
      if poundRelease != b (f entry "poundRelease") then diffs := diffs.push s!"entry poundRelease Lean {poundRelease}"
      -- inject Main.rand and the dust occupancy at entry
      let injected := rngOf (f entry "rng")
      if let some prev := prevExit then
        if rngList prev != rngList injected then outsideDraws := outsideDraws + 1
      let occupied := (Array.range 6000).map fun k => (arr (f entry "dust")).any (n · == k)
      let reset := fun (e : OriginalTileHitRuntime.State) =>
        { e with pool := { e.pool with occupied }, particles := #[], soundRequests := #[], resolvedSounds := #[] }
      st := { st with random := injected, effects := st.effects.map reset }
      let target := (i (arr (f fr "target"))[0]!, i (arr (f fr "target"))[1]!)
      let r := OriginalPlayerActions.usePickaxe rules pick
        { timing, held := hold, poundRelease, position := vec (f sc "position"), width := n (f sc "width"),
          height := n (f sc "height"), pickSpeed := bits (f sc "pickSpeed"), noBuilding := false, target } st
      if (r.swing.itemAnimation, r.swing.toolTime) != (n (f entry "itemAnimation"), n (f entry "toolTime")) then
        diffs := diffs.push s!"entry timing Lean anim{r.swing.itemAnimation}/tool{r.swing.toolTime} native anim{n (f entry "itemAnimation")}/tool{n (f entry "toolTime")}"
      let o := r.outcome
      if let some u := o.unsupported then diffs := diffs.push s!"unsupported: {u}"
      st := o.state
      poundRelease := o.poundRelease
      timing := r.timing
      -- events
      let ne := (arr (f fr "events")).map nativeEvent
      let le := leanEvents st o.events
      if ne != le then
        let k := (List.range (max ne.size le.size)).find? (fun k => ne[k]? != le[k]?) |>.getD 0
        diffs := diffs.push s!"event {k}: Lean {le[k]?} native {ne[k]?} (Lean {le.size}, native {ne.size})"
      if rngList st.random != (arr (f fr "exitRng")).map i then
        diffs := diffs.push s!"exit RNG Lean inext {st.random.state.2} native {n (arr (f fr "exitRng"))[56]!}"
      prevExit := some st.random
      -- player outputs
      let a := f fr "after"
      let mine := (timing.itemAnimation, timing.itemTime, timing.itemTimeMax, poundRelease, o.cursorItemIconEnabled)
      let theirs := (n (f a "itemAnimation"), n (f a "itemTime"), n (f a "itemTimeMax"), b (f a "poundRelease"), b (f a "cursorItemIconEnabled"))
      if mine != theirs then diffs := diffs.push s!"player Lean {repr mine} native {repr theirs}"
      if timing.itemAnimationMax != n (f a "itemAnimationMax") then diffs := diffs.push "itemAnimationMax"
      -- HitTile: all 501 slots, order, buffer
      let mut native : Array (Int × Int × Int × Nat × Int) := Array.replicate 501 (0, 0, 0, 0, 0)
      for sl in arr (f a "hitSlots") do
        let sl := arr sl
        native := native.set! (n sl[0]!) (i sl[1]!, i sl[2]!, i sl[3]!, n sl[4]!, i sl[5]!)
      let leanSlots := st.hits.data.map fun e => (e.x, e.y, e.damage, e.type, e.timeToLive)
      if leanSlots != native then
        let k := (List.range 501).find? (fun k => leanSlots[k]! != native[k]!) |>.getD 0
        diffs := diffs.push s!"HitTile slot {k}: Lean {repr leanSlots[k]!} native {repr native[k]!}"
      if st.hits.order != (arr (f a "order")).map n then diffs := diffs.push "HitTile order"
      if st.hits.bufferLocation != n (f a "buffer") then diffs := diffs.push s!"HitTile buffer Lean {st.hits.bufferLocation}"
      -- box cells (frameX/frameY are not part of this module's output)
      for c in arr (f a "box") do
        let c := arr c
        let x := n c[0]!; let y := n c[1]!
        let lt := (st.terrain.tile? x y).getD default
        let nt := tileOf c
        let fnum := (st.frameNumbers.get? (x, y)).getD 0
        if lt.id != nt.id || lt.liquid != nt.liquid || lt.shape != nt.shape || fnum != n c[8]! then
          diffs := diffs.push s!"cell {x},{y}: Lean {repr lt.id}/{fnum} native {repr nt.id}/{n c[8]!}"
      -- world items
      let li := (st.items.toList.zipIdx.filterMap fun (d, k) => d.map fun d =>
        #[k, d.stack.item.toNat, d.stack.count, d.position.x.toBits.toNat, d.position.y.toBits.toNat,
          d.velocity.x.toBits.toNat, d.velocity.y.toBits.toNat]).toArray
      let ni := (arr (f a "items")).map fun r => (arr r).map n
      if li != ni then diffs := diffs.push s!"items Lean {li} native {ni}"
      if diffs.isEmpty then
        passed := passed + 1; scPass := scPass + 1
      else if firstDiff.isNone then firstDiff := some s!"t{t}: {diffs.toList.take 3}"
    IO.println s!"{if scPass == frames.size then "ok  " else "FAIL"} {name} {scPass}/{frames.size}{(firstDiff.map (" first " ++ ·)).getD ""}"
  IO.println s!"total {passed}/{total} frames; frames whose entry RNG differs from the previous Lean exit (draws outside the module, injected): {outsideDraws}"
  return if passed == total then 0 else 1
