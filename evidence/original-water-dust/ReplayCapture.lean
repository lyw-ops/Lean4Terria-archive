import Lean.Data.Json
import Std.Data.HashMap
import Lean4Terria.OriginalWaterDust
import Lean4Terria.OriginalBasicDustDraw

/-! Independent replay of `WaterDustProbe` captures.

The model starts from each scenario's DECLARED initial state (seed, statics, fresh table)
and executes every operation itself: `Rain.Update` through the released
`OriginalRainAtmosphere.updateDrop` then `OriginalWaterDust.splash`; `NewDust` of water types
through `OriginalWaterDust.birth` and of the foreign type 0 through the released
`DustPool.create`; `UpdateDust` through `OriginalWaterDust.update` plus the released basic
`advanceParticles`; `DrawDust` through `OriginalWaterDust.draw` plus the released basic
`drawParticles`, merged in slot order. Declared fixture operations (statics, poked objects,
forced active flags) are applied as inputs. Native results are only compared, never
assigned. After every operation, with zero tolerance:

* every table entry 0..6000 that native reports changed equals the model entry (all fields
  for water-owned slots and the sentinel; foreign slots whose last update the basic model
  does not reproduce field-by-field are compared on `active` only, counted separately);
* every entry the model changed is among the native changes;
* the 56-entry random table and cursor, `dCount` bits, `Collision.honey/shimmer`, the
  `Lighting.AddLight` call count (0);
* NewDust return value, rain drop after Update, the full FNA sprite records of DrawDust
  (count, order, all fields), `GetAlpha`/`GetColor` of every active water object. -/

open Lean Lean4Terria Lean4Terria.OriginalWaterDust
open OriginalCollision (Vector Grid TileRules)
open OriginalForestGuideArrow (DustPool DustParticle DustRequest Viewport)
open OriginalRainAtmosphere (WetFlags)

private def field (j : Json) (k : String) := j.getObjValD k
private def jint (j : Json) : Int := j.getInt?.toOption.getD 0
private def jnat (j : Json) : Nat := (jint j).toNat
private def flag (j : Json) : Bool := j.getBool?.toOption.getD false
private def str (j : Json) : String := j.getStr?.toOption.getD ""
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def f32bits (j : Json) : Float32 := Float32.ofBits (jnat j).toUInt32
private def vec (j : Json) : Vector := ⟨f32bits ((arr j)[0]!), f32bits ((arr j)[1]!)⟩
private def has (j : Json) (k : String) : Bool := (j.getObjVal? k).toOption.isSome

initialize failures : IO.Ref Nat ← IO.mkRef 0
initialize checks : IO.Ref Nat ← IO.mkRef 0
initialize activeOnly : IO.Ref Nat ← IO.mkRef 0
initialize firstFailures : IO.Ref (Array String) ← IO.mkRef #[]
initialize coverage : IO.Ref (Std.HashMap String Nat) ← IO.mkRef {}

private def hit (name : String) (n : Nat := 1) : IO Unit :=
  if n == 0 then pure () else coverage.modify fun m => m.insert name (m.getD name 0 + n)

private def fail (msg : String) : IO Unit := do
  failures.modify (· + 1)
  firstFailures.modify fun a => if a.size < 60 then a.push msg else a

private def check [BEq α] [Repr α] (tag : String) (model native : α) : IO Unit := do
  checks.modify (· + 1)
  unless model == native do fail s!"{tag}: model {reprStr model} native {reprStr native}"

/-- Field-exact key of a table entry (bits for every Single). -/
private def key (d : Particle) : String :=
  s!"{d.active}|{d.typeId}|{d.position.x.toBits}|{d.position.y.toBits}|{d.velocity.x.toBits}|{d.velocity.y.toBits}|{d.fadeIn.toBits}|{d.noGravity}|{d.scale.toBits}|{d.rotation.toBits}|{d.noLight}|{d.noLightEmittance}|{d.fullBright}|{d.color}|{d.alpha}|{d.frame.x}|{d.frame.y}|{d.frame.w}|{d.frame.h}|{d.shaderNull}|{d.customDataNull}|{d.firstFrame}"

private def particleOf (j : Json) : Particle := {
  active := flag (field j "active"), typeId := jnat (field j "type"), position := vec (field j "position"),
  velocity := vec (field j "velocity"), fadeIn := f32bits (field j "fadeIn"), noGravity := flag (field j "noGravity"),
  scale := f32bits (field j "scale"), rotation := f32bits (field j "rotation"), noLight := flag (field j "noLight"),
  noLightEmittance := flag (field j "noLightEmittance"), fullBright := flag (field j "fullBright"),
  color := (jnat (field j "color")).toUInt32, alpha := jint (field j "alpha"),
  frame := let f := (arr (field j "frame")).map jint; ⟨f[0]!, f[1]!, f[2]!, f[3]!⟩,
  shaderNull := flag (field j "shaderNull"), customDataNull := flag (field j "customNull"),
  firstFrame := flag (field j "firstFrame") }

inductive Owner | none | water | foreign | fixture deriving BEq, Repr, Inhabited

structure Entry where
  dust : Particle := {}
  exact : Bool := true
  owner : Owner := .none
  deriving Inhabited

structure Statics where
  maxDust : Nat := 6000
  menu : Bool := false
  paused : Bool := false
  net : Int := 0
  generating : Bool := false
  childSafety : Bool := true
  gfx : Float32 := 1
  waterStyle : Int := 0
  remix : Bool := false
  screenX : Float32 := 1000
  screenY : Float32 := 1700
  screenW : Int := 1920
  screenH : Int := 1080
  light : String := "uniform"

structure Model where
  water : State
  foreign : Array DustParticle := #[]
  table : Array Entry := Array.replicate 6001 {}
  rng : UnifiedRandom
  wet : WetFlags := {}
  st : Statics := {}
  lights : Std.HashMap String (Array UInt32) := {}

private def applyStatics (m : Model) (j : Json) : Model := Id.run do
  let mut st := m.st
  let mut water := m.water
  for (k, v) in (j.getObj?.toOption.getD {}).toArray do
    match k with
    | "maxDustToDraw" => st := { st with maxDust := jnat v }; water := { water with pool := { water.pool with drawBudget := jnat v } }
    | "dCount" => water := { water with pool := { water.pool with density := f32bits v } }
    | "gameMenu" => st := { st with menu := flag v }
    | "gamePaused" => st := { st with paused := flag v }
    | "netMode" => st := { st with net := jint v }
    | "generating" => st := { st with generating := flag v }
    | "childSafetyDisabled" => st := { st with childSafety := flag v }
    | "gfxQuality" => st := { st with gfx := f32bits v }
    | "waterStyle" => st := { st with waterStyle := jint v }
    | "remixWorld" => st := { st with remix := flag v }
    | "screenX" => st := { st with screenX := f32bits v }
    | "screenY" => st := { st with screenY := f32bits v }
    | "screenWidth" => st := { st with screenW := jint v }
    | "screenHeight" => st := { st with screenH := jint v }
    | "light" => st := { st with light := str v }
    | _ => st := st
  return { m with st, water }

private def camera (st : Statics) : Vector := ⟨st.screenX, st.screenY⟩
private def view (st : Statics) : Viewport := { position := camera st, width := st.screenW.toNat, height := st.screenH.toNat }
private def birthContext (st : Statics) : BirthContext := {
  gameMenu := st.menu, gamePaused := st.paused, generatingOrLoading := st.generating, netMode := st.net,
  screenPosition := camera st, screenWidth := st.screenW, screenHeight := st.screenH, childSafetyDisabled := st.childSafety }

/-- Shared occupancy = active flags of the model table (all cohorts). -/
private def syncPool (m : Model) : Model :=
  let occupied := (m.table.extract 0 6000).map (·.dust.active)
  { m with water := { m.water with pool := { m.water.pool with occupied } } }

private def rgbaOfPacked (p : UInt32) : UInt32 :=
  ((p &&& 255) <<< 24) ||| (((p >>> 8) &&& 255) <<< 16) ||| (((p >>> 16) &&& 255) <<< 8) ||| (p >>> 24)
private def packedOfRgba (c : UInt32) : UInt32 := rgbaOfPacked (rgbaOfPacked (rgbaOfPacked c))

private def foreignRecord (p : DustParticle) : Particle := {
  active := true, typeId := p.request.typeId, position := p.position, velocity := p.velocity, scale := p.scale,
  rotation := p.rotation, noGravity := p.noGravity, frame := p.frame, alpha := p.request.alpha,
  color := packedOfRgba p.request.color, firstFrame := true }

/-- Copy cohort states into the table (water records only where water owns the slot). -/
private def syncTable (m : Model) (foreignDiedExact : Bool) : Model := Id.run do
  let mut table := m.table
  for o in m.water.water do
    if table[o.slot]!.owner == .water then table := table.set! o.slot { dust := o.dust, owner := .water }
  table := table.set! 6000 { dust := m.water.sentinel, owner := .water }
  let live := m.foreign.map (·.slot)
  for i in [0:6000] do
    if table[i]!.owner == .foreign && table[i]!.dust.active && !live.contains i then
      table := table.set! i { table[i]! with dust := { table[i]!.dust with active := false }, exact := table[i]!.exact && foreignDiedExact }
  for p in m.foreign do table := table.set! p.slot { dust := foreignRecord p, owner := .foreign }
  return syncPool { m with table }

private def putWater (water : State) (slot : Nat) (d : Particle) : State :=
  let rest := water.water.filter (·.slot != slot)
  { water with water := (rest.push ⟨slot, d⟩).qsort (fun a b => a.slot < b.slot) }

private def lightAt (m : Model) (x y : Int) : UInt32 :=
  let table := m.lights.getD m.st.light #[]
  if x < 0 || y < 0 || x ≥ 260 || y ≥ 320 then 0xDEADBEEF else table.getD (x.toNat * 320 + y.toNat) 0xDEADBEEF

private def compareState (tag : String) (prev : Array Entry) (m : Model) (state : Json) : IO Unit := do
  let changed := arr (field state "changed")
  let mut nativeSlots : Std.HashSet Nat := {}
  for c in changed do
    let slot := jnat (field c "slot")
    nativeSlots := nativeSlots.insert slot
    let e := m.table[slot]!
    let native := particleOf c
    if e.exact then check s!"{tag} slot {slot}" (key e.dust) (key native)
    else
      activeOnly.modify (· + 1)
      check s!"{tag} slot {slot} active (foreign, fields not modelled)" e.dust.active native.active
  for i in [0:6001] do
    if key prev[i]!.dust != key m.table[i]!.dust && !nativeSlots.contains i then
      fail s!"{tag}: model changed slot {i} ({reprStr m.table[i]!.dust.active}) but native did not"
  check s!"{tag} random" (m.rng.state.1.map (·.toInt), m.rng.state.2)
    ((arr (field (field state "random") "table")).map jint, jnat (field (field state "random") "index"))
  check s!"{tag} dCount" m.water.pool.density.toBits (jnat (field state "density")).toUInt32
  check s!"{tag} Collision.honey/shimmer" (m.wet.honey, m.wet.shimmer) (flag (field state "honey"), flag (field state "shimmer"))
  check s!"{tag} Lighting.AddLight calls" 0 (jnat (field state "lights"))

/-- The shared occupancy the module RETURNED must equal the model table's active flags
(all cohorts) after the operation: the module may only write its own active slots. -/
private def checkOccupancy (tag : String) (returned : Array Bool) (m : Model) : IO Unit := do
  let mut bad := 0
  let mut firstBad := none
  for i in [0:6000] do
    if returned.getD i false != m.table[i]!.dust.active then
      bad := bad + 1
      if firstBad.isNone then firstBad := some i
  check s!"{tag} returned shared occupancy (first differing slot {firstBad})" 0 bad

private def spriteCheck (tag : String) (actual : OriginalForestChatLayout.Sprite) (expected : Json) : IO Unit := do
  check (tag ++ " texture") actual.tex (str (field expected "texture"))
  let values := field expected "values"
  let fields := #[actual.sourceX, actual.sourceY, actual.sourceW, actual.sourceH, actual.destX, actual.destY,
    actual.destW, actual.destH, actual.originX, actual.originY, actual.rotSin, actual.rotCos, actual.depth]
  let names := #["sourceX", "sourceY", "sourceW", "sourceH", "destinationX", "destinationY",
    "destinationW", "destinationH", "originX", "originY", "rotationSin", "rotationCos", "depth"]
  for k in [:fields.size] do check (tag ++ " " ++ names[k]!) fields[k]!.toBits (jnat (field values names[k]!)).toUInt32
  check (tag ++ " color/effects") (actual.color, actual.effects) ((jnat (field values "color")).toUInt32, jnat (field values "effects"))

private def grid (world : Json) : Grid := Id.run do
  let mut tiles : Std.HashMap (Nat × Nat) OriginalWorld.Tile := {}
  for t in arr (field world "tiles") do
    let kind : OriginalWorld.LiquidKind := match jint (field t "liquidType") with
      | 1 => .lava | 2 => .honey | 3 => .shimmer | _ => .water
    let amount := jnat (field t "liquid")
    let shape : OriginalWorld.TileShape :=
      if flag (field t "half") then .halfBlock else if jnat (field t "slope") > 0 then .slope (jnat (field t "slope")).toUInt8 else .full
    tiles := tiles.insert (jnat (field t "x"), jnat (field t "y")) {
      id := if flag (field t "active") then some (jnat (field t "type")).toUInt16 else none,
      liquid := if amount > 0 then some ⟨kind, amount.toUInt8⟩ else none, shape, actuated := flag (field t "actuated") }
  let mut rules : Std.HashMap UInt16 TileRules := {}
  for r in arr (field world "rules") do
    rules := rules.insert (jnat (field r "type")).toUInt16 { solid := flag (field r "solid"), solidTop := flag (field r "solidTop") }
  let rules' := rules
  let tiles' := tiles
  return { width := jnat (field world "width"), height := jnat (field world "height"),
           tileAt := fun x y => tiles'.getD (x, y) {}, rules := fun id => rules'.getD id {} }

private def scenario (g : Grid) (s : Json) : IO (Nat × Nat) := do
  let name := str (field s "name")
  let initial := field s "initial"
  check s!"{name} fresh new Dust() = default Particle" (key {}) (key (particleOf (field initial "freshDust")))
  check s!"{name} all 6001 entries fresh" true (flag (field initial "allSlotsFresh"))
  let mut m : Model := { water := { pool := { capacity := 6000, drawBudget := 6000 } }, rng := UnifiedRandom.seed (jint (field s "seed")) }
  m := applyStatics m (field initial "statics")
  m := { m with lights := m.lights.insert "uniform" ((arr (field initial "lightTable")).map (fun v => (jnat v).toUInt32)) }
  check s!"{name} initial random" (m.rng.state.1.map (·.toInt), m.rng.state.2)
    ((arr (field (field initial "random") "table")).map jint, jnat (field (field initial "random") "index"))
  check s!"{name} initial dCount" m.water.pool.density.toBits (jnat (field initial "density")).toUInt32
  m := syncPool m
  let ops := arr (field s "ops")
  let mut sprites := 0
  for h : k in [0:ops.size] do
    let op := ops[k]
    let kind := str (field op "kind")
    let input := field op "input"
    let result := field op "result"
    let tag := s!"{name} op{k} {kind}"
    let prev := m.table
    match kind with
    | "statics" =>
      m := applyStatics m input
      if has result "lightTable" && !(field result "lightTable").isNull then
        m := { m with lights := m.lights.insert m.st.light ((arr (field result "lightTable")).map (fun v => (jnat v).toUInt32)) }
      m := syncPool m
    | "newDust" =>
      let request : Request := {
        position := vec (field input "position"), width := jint (field input "width"),
        height := jint (field input "height"), typeId := jnat (field input "type"), speed := vec (field input "speed"),
        alpha := jint (field input "alpha"), color := (jnat (field input "color")).toUInt32, scale := f32bits (field input "scale") }
      if supports request.typeId then
        let r ← IO.ofExcept (birth m.water (birthContext m.st) request m.rng)
        hit s!"birth.{reprStr r.outcome}"
        let returnedOcc := r.state.pool.occupied
        if r.outcome == .born then hit s!"birth.type{request.typeId}"
        if r.outcome == .born && r.returnedSlot.toFloat > m.st.maxDust.toFloat * 0.5 then hit "birth.keptUnderPressure"
        if r.outcome == .born && r.returnedSlot ≥ m.st.maxDust then hit "birth.atOrAboveBudget"
        check (tag ++ " returned slot") r.returnedSlot (jnat (field result "slot"))
        m := { m with water := r.state, rng := r.random }
        if r.returnedSlot < 6000 then m := { m with table := m.table.set! r.returnedSlot { m.table[r.returnedSlot]! with owner := .water } }
        m := syncTable m true
        checkOccupancy tag returnedOcc m
      else
        let enabled := !(m.st.menu || m.st.paused || m.st.generating || m.st.net == 2)
        let pool := { m.water.pool with viewport := some (view m.st), enabled }
        let dr : DustRequest := {
          position := request.position, width := request.width.toNat, height := request.height.toNat,
          typeId := request.typeId, speed := request.speed, alpha := request.alpha, color := rgbaOfPacked request.color, scale := request.scale }
        let (pool', created, rng) := pool.create dr m.rng
        check (tag ++ " returned slot (foreign)") ((created.map (·.slot)).getD 6000) (jnat (field result "slot"))
        m := { m with rng, water := { m.water with pool := { m.water.pool with density := pool'.density } } }
        if let some p := created then
          -- No `release`: the module must tolerate its stale inactive record in a reused slot.
          m := { m with foreign := m.foreign.push p, table := m.table.set! p.slot { m.table[p.slot]! with owner := .foreign } }
      m := syncTable m true
    | "rain" =>
      let drop : OriginalRainAtmosphere.Drop := {
        position := vec (field input "position"), velocity := vec (field input "velocity"),
        scale := f32bits (field input "scale"), rotation := f32bits (field input "rotation"), alpha := jint (field input "alpha"),
        active := true, type := (jnat (field input "type")).toUInt8 }
      let c : OriginalRainAtmosphere.RainContext := {
        netMode := m.st.net, gamePaused := m.st.paused, gameMenu := m.st.menu,
        gfxQuality := m.st.gfx, waterStyle := m.st.waterStyle, screenPosition := camera m.st, screenWidth := m.st.screenW,
        screenHeight := m.st.screenH, remixWorld := m.st.remix }
      let u := OriginalRainAtmosphere.updateDrop drop c g m.wet m.rng
      m := { m with rng := u.random, wet := u.wetFlags }
      if let some request := u.pendingSplash then
        check (tag ++ " splash type = dustWater(waterStyle)") request.typeId (dustWater m.st.waterStyle)
        let r ← IO.ofExcept (splash m.water (birthContext m.st) request m.rng)
        hit s!"splash.{reprStr r.outcome}"
        hit s!"splash.type{request.typeId}"
        m := { m with water := r.state, rng := r.random }
        if r.returnedSlot < 6000 then m := { m with table := m.table.set! r.returnedSlot { m.table[r.returnedSlot]! with owner := .water } }
        m := syncTable m true
        checkOccupancy tag r.state.pool.occupied m
      let d := field result "drop"
      check (tag ++ " drop") ((u.drop.position.x.toBits, u.drop.position.y.toBits), (u.drop.velocity.x.toBits, u.drop.velocity.y.toBits), u.drop.active)
        (((vec (field d "position")).x.toBits, (vec (field d "position")).y.toBits),
         ((vec (field d "velocity")).x.toBits, (vec (field d "velocity")).y.toBits), flag (field d "active"))
      m := syncTable m true
    | "update" =>
      m := syncPool m
      if m.st.net == 2 then hit "update.server"
      let mut running := m.water.pool.density
      for i in [0:min 6000 m.st.maxDust] do
        if m.table[i]!.dust.active then
          running := running + 1
          if let some d := (m.water.water.find? (·.slot == i)).map (·.dust) then
            if d.active && m.table[i]!.owner == .water && m.st.net != 2 then
              let p : Vector := ⟨d.position.x + d.velocity.x, d.position.y + d.velocity.y⟩
              let vy := if d.noGravity then d.velocity.y else d.velocity.y + 0.1
              let (wet, flags) := wetCollision g p 4 4
              hit "update.active"
              hit s!"update.type{d.typeId}"
              if d.scale > 10 then hit "update.scaleOver10"
              if d.velocity.x == 0 then hit "update.vx0"
              if d.velocity.x == 0 && solidCollision g p 2 2 then hit "update.vx0.solid"
              if wet then hit "update.wet"
              if wet && flags.honey then hit "update.wet.honey"
              if wet && flags.shimmer then hit "update.wet.shimmer"
              if d.alpha + 2 + (if wet then 20 else 0) > 255 then hit "update.alphaOver255"
              if vy > 4 then hit "update.vyCap"
              hit (if d.noGravity then (if d.velocity.x < 0 then "update.noGravity.vxNeg" else "update.noGravity.vxNonNeg") else "update.gravity")
              hit (if d.fadeIn > 0 && d.fadeIn < 100 then "update.fadeIn.grow" else "update.fadeIn.shrink")
              if d.noGravity && d.fadeIn != 0 then hit "update.noGravity.fadeInNonzero"
              if running.toFloat == 0.5 then hit "update.dCount0.5"
              if p.y > m.st.screenY + Float32.ofInt m.st.screenH then hit "update.belowScreen"
      for o in m.water.water do
        if o.dust.active && o.slot ≥ m.st.maxDust && m.table[o.slot]!.owner == .water then hit "update.budgetClear"
      let r ← IO.ofExcept (update m.water g { netMode := m.st.net, screenPosition := camera m.st, screenHeight := m.st.screenH } m.wet)
      m := { m with water := r.state, wet := r.wetFlags }
      if m.st.net != 2 then
        m := { m with foreign := OriginalForestGuideArrow.advanceParticles m.foreign m.st.maxDust (view m.st) }
      -- Foreign removals are applied to the table first so the occupancy check sees them.
      m := syncTable m false
      checkOccupancy tag r.state.pool.occupied m
      if m.table.any (·.owner == .fixture) && (m.table.extract 0 6000).any (fun e => e.owner == .fixture && e.dust.active) then
        fail s!"{tag}: fixture-active foreign slots during UpdateDust are not modelled"
      m := syncTable m false
    | "draw" =>
      m := syncPool m
      let r ← IO.ofExcept (draw m.water { screenPosition := camera m.st, screenWidth := m.st.screenW, screenHeight := m.st.screenH } (lightAt m))
      for o in m.water.water do
        if o.dust.active && o.slot < m.st.maxDust && m.table[o.slot]!.owner == .water then
          let n := (r.sprites.filter (·.1 == o.slot)).size
          let after := (r.state.water.find? (·.slot == o.slot)).map (·.dust.active)
          hit (if n == 0 then "draw.offscreenRemoved" else if after == some false then "draw.blackRemoved" else "draw.drawn")
          if n == 2 then hit "draw.overlay"
          if n > 0 && o.dust.fullBright then hit "draw.fullBright"
        if o.dust.active && o.slot ≥ m.st.maxDust then hit "draw.skippedAboveBudget"
      m := { m with water := r.state }
      let mut tagged : Array (Nat × Nat × OriginalForestChatLayout.Sprite) := r.sprites.mapIdx fun i (s, sp) => (s, i, sp)
      let mut live := #[]
      for p in m.foreign do
        if p.slot < m.st.maxDust then
          let out := OriginalBasicDustDraw.drawParticles #[p] m.st.maxDust (view m.st) (fun x y => rgbaOfPacked (lightAt m x y))
          tagged := tagged ++ out.sprites.mapIdx (fun i sp => (p.slot, i, sp))
          live := live ++ out.particles
        else live := live.push p
      m := { m with foreign := live }
      m := syncTable m true
      checkOccupancy tag r.state.pool.occupied m
      let sorted := tagged.qsort (fun a b => a.1 < b.1 || (a.1 == b.1 && a.2.1 < b.2.1))
      let expected := arr (field result "sprites")
      check (tag ++ " sprite count") sorted.size expected.size
      for h : i in [0:min sorted.size expected.size] do spriteCheck s!"{tag} sprite{i} slot{sorted[i]!.1}" sorted[i]!.2.2 expected[i]!
      check (tag ++ " GPU restore applies") 1 (jnat (field result "gpuRestoreCalls"))
      sprites := sprites + expected.size
      m := syncTable m true
    | "poke" =>
      let d := particleOf input
      let slot := jnat (field input "slot")
      unless supports d.typeId do fail s!"{tag}: poked foreign object not modelled"
      m := { m with water := putWater m.water slot d, table := m.table.set! slot { dust := d, owner := .water } }
      m := syncTable m true
    | "clearActive" =>
      m := { m with water := { m.water with water := m.water.water.map fun o => { o with dust := { o.dust with active := false } } },
                    foreign := #[] }
      m := { m with table := m.table.mapIdx fun i e => if i < 6001 then { e with dust := { e.dust with active := false } } else e }
      m := syncTable m true
    | "fillForeignActive" =>
      let fields := (arr (field input "setFields")).map str
      unless fields.contains "active" && fields.contains "type" do fail s!"{tag}: undeclared fixture fields"
      for i in [0:jnat (field input "count")] do
        let e := m.table[i]!
        let mut d := { e.dust with active := true, typeId := 0 }
        if fields.contains "position" then d := { d with position := ⟨1500, 2000⟩ }
        if fields.contains "scale" then d := { d with scale := 1 }
        m := { m with table := m.table.set! i { dust := d, owner := .fixture, exact := e.exact } }
      m := syncTable m true
    | "freeOne" =>
      let slot := jnat (field input "slot")
      m := { m with table := m.table.set! slot { m.table[slot]! with dust := { m.table[slot]!.dust with active := false } } }
      m := syncTable m true
    | "colors" =>
      for c in arr (field result "colors") do
        let slot := jnat (field c "slot")
        let e := m.table[slot]!
        if e.owner == .water then
          let light := (jnat (field c "light")).toUInt32
          let a := getAlpha e.dust light
          check s!"{tag} slot {slot} GetAlpha" a (jnat (field c "alpha")).toUInt32
          check s!"{tag} slot {slot} GetColor" (getColor e.dust a) (jnat (field c "overlay")).toUInt32
    | other => fail s!"{tag}: unknown op {other}"
    compareState tag prev m (field result "state")
  return (ops.size, sprites)

def main (args : List String) : IO UInt32 := do
  let some path := args.head? | throw (IO.userError "usage: ReplayCapture native.json")
  let json ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let world := field json "world"
  let g := grid world
  for c in arr (field json "childSafety") do check s!"type {jint (field c "type")} not DangerousDust" false (flag (field c "dangerous"))
  check "Main.NoPooling" false (flag (field json "noPooling"))
  let mut totalOps := 0
  let mut totalSprites := 0
  for s in arr (field json "scenarios") do
    let before ← failures.get
    let (n, sp) ← scenario g s
    totalOps := totalOps + n
    totalSprites := totalSprites + sp
    IO.println s!"{str (field s "name")}: {n} ops, {sp} sprites, {(← failures.get) - before} mismatches"
  let mut matrix := 0
  for e in arr (field json "alphaMatrix") do
    let d : Particle := {
      typeId := jnat (field e "type"), alpha := jint (field e "alpha"), fullBright := flag (field e "fullBright"),
      color := (jnat (field e "color")).toUInt32 }
    let light := (jnat (field e "light")).toUInt32
    let a := getAlpha d light
    check s!"alphaMatrix {reprStr (d.typeId, d.alpha, d.fullBright, light, d.color)} GetAlpha" a (jnat (field e "result")).toUInt32
    check s!"alphaMatrix {reprStr (d.typeId, d.alpha, d.fullBright, light, d.color)} GetColor" (getColor d a) (jnat (field e "overlay")).toUInt32
    check "alphaMatrix GetVisualScale/Rotation of fresh object" (d.scale.toBits, d.rotation.toBits)
      ((jnat (field e "visualScale")).toUInt32, (jnat (field e "visualRotation")).toUInt32)
    matrix := matrix + 1
  for (k, v) in (← coverage.get).toArray.qsort (fun a b => a.1 < b.1) do IO.println s!"coverage {k} {v}"
  for msg in (← firstFailures.get) do IO.eprintln s!"MISMATCH {msg}"
  IO.println s!"TOTAL: {totalOps} ops, {totalSprites} sprites, {matrix} colour-matrix rows, {← checks.get} checks ({← activeOnly.get} foreign active-only), {← failures.get} mismatches"
  return if (← failures.get) == 0 then 0 else 1
