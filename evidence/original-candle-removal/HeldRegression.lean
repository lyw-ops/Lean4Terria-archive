import Lean.Data.Json
import Lean4Terria.OriginalHeldItemLight
import Lean4Terria.OriginalDarkCasterEffects

/-! Replays the declared timelines of a native run directory through
`Lean4Terria.OriginalHeldItemLight` and compares every update with the original desktop
1.4.5.8 result. Only declared inputs (scenario.json fields, texture sizes) enter the Lean side;
the Lean state (RNG, live dust, itemLocation, spelunker timer) is carried by Lean alone.

usage: replay <run-dir> [scenario ...] -/
open Lean Lean4Terria
open OriginalHeldItemLight
open OriginalCollision (Vector)
open OriginalForestGuideArrow (DustPool DustParticle Viewport)

private def get (j : Json) (key : String) : IO Json :=
  match j.getObjVal? key with
  | .ok value => pure value
  | .error _ => throw (IO.userError s!"native data has no field {key}")
private def arr (j : Json) : IO (Array Json) := IO.ofExcept j.getArr?
private def nat (j : Json) : IO Nat := IO.ofExcept j.getNat?
private def int (j : Json) : IO Int := IO.ofExcept j.getInt?
private def flag (j : Json) : IO Bool := IO.ofExcept j.getBool?
private def str (j : Json) : IO String := IO.ofExcept j.getStr?
private def flt (j : Json) : IO Float32 := do return Float32.ofBits (← nat j).toUInt32
private def vec (j : Json) : IO Vector := do
  let a ← arr j
  return ⟨← flt a[0]!, ← flt a[1]!⟩
private def u32s (j : Json) : IO (Array UInt32) := do (← arr j).mapM fun x => do return (← nat x).toUInt32
private def bits (v : Vector) : Array UInt32 := #[v.x.toBits, v.y.toBits]

private def check [BEq α] [Repr α] (label : String) (lean original : α) : IO Unit := do
  unless lean == original do
    throw (IO.userError s!"MISMATCH {label}: Lean {repr lean}, original {repr original}")

private def random (label : String) (rng : UnifiedRandom) (j : Json) : IO Unit := do
  check (label ++ " RNG cursor") rng.state.2 (← nat (← get j "index"))
  check (label ++ " RNG table") (rng.state.1.map Int32.toInt) (← (← arr (← get j "table")).mapM int)

/-- XNA `Color.PackedValue` of the RGBA word a `DustRequest` carries. -/
private def packed (color : UInt32) : UInt32 :=
  (color >>> 24) ||| (((color >>> 16) &&& 255) <<< 8) ||| (((color >>> 8) &&& 255) <<< 16) ||| ((color &&& 255) <<< 24)

private def dusts (label : String) (lean : Array DustParticle) (json : Json) : IO Unit := do
  let lean := lean.qsort (·.slot < ·.slot)
  let original ← arr json
  check (label ++ " live dust slots") (lean.map (·.slot)) (← original.mapM fun d => do nat (← get d "slot"))
  for p in lean, d in original do
    let tag := s!"{label} dust slot {p.slot}"
    check (tag ++ " type") p.request.typeId (← nat (← get d "type"))
    check (tag ++ " position") (bits p.position) (← u32s (← get d "position"))
    check (tag ++ " velocity") (bits p.velocity) (← u32s (← get d "velocity"))
    check (tag ++ " frame") #[p.frame.x, p.frame.y, p.frame.w, p.frame.h] (← (← arr (← get d "frame")).mapM int)
    check (tag ++ " scale") p.scale.toBits (← nat (← get d "scale")).toUInt32
    check (tag ++ " rotation") p.rotation.toBits (← nat (← get d "rotation")).toUInt32
    check (tag ++ " alpha") p.request.alpha (← int (← get d "alpha"))
    check (tag ++ " color") (packed p.request.color) (← nat (← get d "color")).toUInt32
    check (tag ++ " noGravity") p.noGravity (← flag (← get d "noGravity"))
    -- Fields the shared DustParticle does not carry: they must hold their NewDust values.
    check (tag ++ " fadeIn/noLight/noLightEmittance/fullBright/shader")
      ((0 : Nat), false, false, false, false)
      (← nat (← get d "fadeIn"), ← flag (← get d "noLight"), ← flag (← get d "noLightEmittance"),
       ← flag (← get d "fullBright"), ← flag (← get d "shader"))
    check (tag ++ " customData") "null" (← str (← get d "customData"))
    -- Dust.GetAlpha for the three declared light colours of HeldProbe.probeColors (as RGBA words).
    check (tag ++ " Dust.GetAlpha") (#[0xffffffff, 0x285ac8ff, 0x0a141e3c].map fun light => packed (dustAlpha p light))
      (← u32s (← get d "getAlpha"))

private def lightKinds (json : Json) (kinds : List String) : IO (Array Json) := do
  (← arr json).filterM fun light => do return kinds.contains (← str (← get light "kind"))

structure Stats where
  ticks : Nat := 0
  created : Nat := 0
  observed : Nat := 0
  emitLights : Nat := 0
  dustLights : Nat := 0
  updates : Nat := 0
  located : Nat := 0
  shared : Nat := 0

private def Stats.add (a b : Stats) : Stats :=
  ⟨a.ticks + b.ticks, a.created + b.created, a.observed + b.observed, a.emitLights + b.emitLights,
   a.dustLights + b.dustLights, a.updates + b.updates, a.located + b.located, a.shared + b.shared⟩

private def scenario (path : System.FilePath) (textures : Json) : IO Stats := do
  let j ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let sc ← get j "scenario"
  let name ← str (← get sc "name")
  let mode ← str (← get sc "mode")
  let real := (← str (← get sc "hold")) == "real"
  let updates ← flag (← get sc "updates")
  let dedServ ← flag (← get sc "dedServ")
  let screen ← arr (← get sc "screen")
  let view : Viewport := ⟨⟨← flt screen[0]!, ← flt screen[1]!⟩, ← nat screen[2]!, ← nat screen[3]!⟩
  let st ← get sc "statics"
  let surface ← IO.ofExcept (fromJson? (← get st "worldSurface") : Except String Float)
  let ambient : Ambient := {
    discoR := ← nat (← get st "discoR"), discoG := ← nat (← get st "discoG"), discoB := ← nat (← get st "discoB")
    demonTorch := ← flt (← get st "demonTorch"), mouseTextColor := ← nat (← get st "mouseTextColor")
    worldSurface := surface, underworldLayer := (← int (← get st "maxTilesY")) - 200
    remixWorld := ← flag (← get st "remixWorld") }
  let occupied ← get sc "occupied"
  let filled ← nat (← get occupied "prefix")
  let free ← (← arr (← get occupied "free")).mapM nat
  let filler := (Array.range 6000).map fun slot => slot < filled && !free.contains slot
  let ticks ← arr (← get sc "ticks")
  let rows ← arr (← get j "rows")
  check s!"{name} row count" ticks.size rows.size
  let mut rng := UnifiedRandom.seed (← int (← get sc "seed"))
  random s!"{name} initial" rng (← get j "initial")
  let mut live : Array DustParticle := #[]
  let mut location : Vector := ⟨0, 0⟩
  let mut timer := 0
  let mut density : Float32 := 0
  let mut stats : Stats := {}
  for t in ticks, row in rows do
    let tag := s!"{name} tick {← nat (← get row "tick")}"
    let item ← nat (← get t "item")
    let zones ← get t "zones"
    let zone := fun (key : String) => do flag (← get zones key)
    let biome : Biome := {
      usingBiomeTorches := ← flag (← get t "biomeTorches"), shimmer := ← zone "ZoneShimmer"
      dungeon := ← zone "ZoneDungeon", lihzhardTemple := ← zone "ZoneLihzhardTemple"
      glowshroom := ← zone "ZoneGlowshroom", hallow := ← zone "ZoneHallow", corrupt := ← zone "ZoneCorrupt"
      crimson := ← zone "ZoneCrimson", snow := ← zone "ZoneSnow", jungle := ← zone "ZoneJungle"
      desert := ← zone "ZoneDesert", undergroundDesert := ← zone "ZoneUndergroundDesert" }
    let previous : Holder := {
      position := ← vec (← get t "position"), velocity := ← vec (← get t "velocity")
      direction := ← int (← get t "direction"), gravDir := ← flt (← get t "gravDir")
      gfxOffY := ← flt (← get t "gfxOffY"), fullRotation := ← flt (← get t "fullRotation")
      wet := ← flag (← get t "wet"), pulley := ← flag (← get t "pulley")
      happyFunTorchTime := ← flag (← get t "happyFunTorchTime"), stealth := ← flt (← get t "stealth")
      itemAnimation := ← int (← get t "itemAnimation"), itemLocation := location, spelunkerTimer := timer }
    let located ←
      if real then
        let size ← get textures (toString item)
        let frame : ItemFrame := ⟨← nat (← get size "width"), ← nat (← get size "height")⟩
        let box ← (← arr (← get row "hitbox")).mapM nat
        check (tag ++ " Item.GetDrawHitbox") (if dedServ then #[0, 0, 0, 0] else #[0, 0, frame.width, frame.height]) box
        -- The idle pickaxe (hold style 0, never swung in a timeline) leaves Player.itemLocation alone.
        if coverage item == .untouched then pure previous.itemLocation
        else pure (locate dedServ item frame previous (← int (← get t "itemAnimationMax")))
      else vec (← get t "itemLocation")
    check (tag ++ " itemLocation before the call") (bits located) (← u32s (← get row "located"))
    if real && coverage item != .untouched then stats := { stats with located := stats.located + 1 }
    let holder := { previous with itemLocation := located }
    let pool : DustPool := {
      viewport := some view, enabled := mode == "client", density
      occupied := live.foldl (fun slots p => slots.set! p.slot true) filler }
    let out := emit item holder ambient biome pool rng
    if real && coverage item != .untouched then
      -- The one-call entry point must be the same computation as locate followed by emit.
      let size ← get textures (toString item)
      let whole := update dedServ item ⟨← nat (← get size "width"), ← nat (← get size "height")⟩ previous
        (← int (← get t "itemAnimationMax")) ambient biome pool rng
      check (tag ++ " update = locate then emit")
        (whole.random.state.2, bits whole.itemLocation, whole.dust.map (·.slot), whole.spelunkerTimer, whole.light)
        (out.random.state.2, bits out.itemLocation, out.dust.map (·.slot), out.spelunkerTimer, out.light)
    for p in out.dust do
      check (tag ++ s!" handlesDust {p.request.typeId}") (handlesDust p.request.typeId) true
    rng := out.random
    density := out.pool.density
    location := out.itemLocation
    timer := out.spelunkerTimer
    live := live ++ out.dust
    let e ← get row "emit"
    random (tag ++ " after emit") rng (← get e "random")
    check (tag ++ " itemLocation after the call") (bits location) (← u32s (← get e "itemLocation"))
    check (tag ++ " spelunkerTimer") timer (← nat (← get e "spelunkerTimer"))
    check (tag ++ " Dust.dCount after emit") density.toBits (← nat (← get e "density")).toUInt32
    let requested ← lightKinds (← get e "lights") ["v", "v3"]
    let expected ← requested.mapM fun light => do
      return (← u32s (← get light "pos"), ← u32s (← get light "rgb"), (← str (← get light "kind")) == "v3")
    let actual := out.light.toArray.map fun light =>
      (bits light.position, #[light.r.toBits, light.g.toBits, light.b.toBits], light.spread)
    check (tag ++ " Lighting.AddLight(Vector2) requests") actual expected
    dusts (tag ++ " after emit") live (← get e "dusts")
    stats := { stats with
      ticks := stats.ticks + 1, created := stats.created + out.dust.size
      observed := stats.observed + live.size, emitLights := stats.emitLights + actual.size }
    if updates then
      let u ← get row "update"
      let ordered := live.qsort (·.slot < ·.slot)
      let steps := ordered.map fun p => advance p view ambient
      let asked ← lightKinds (← get u "lights") ["i", "t"]
      let expected ← asked.mapM fun light => do
        return (← int (← get light "x"), ← int (← get light "y"), ← u32s (← get light "rgb"))
      let actual := steps.filterMap fun step => step.light.map fun light =>
        (light.x, light.y, #[light.r.toBits, light.g.toBits, light.b.toBits])
      check (tag ++ " UpdateDust Lighting.AddLight requests") actual expected
      live := (steps.filter (·.active)).map (·.particle)
      density := 0
      random (tag ++ " after UpdateDust") rng (← get u "random")
      check (tag ++ " Dust.dCount after UpdateDust") density.toBits (← nat (← get u "density")).toUInt32
      dusts (tag ++ " after UpdateDust") live (← get u "dusts")
      -- The session already advances types 172 and 6 with OriginalDarkCaster.advanceDust:
      -- on these particles it must agree with this module (and so with the original).
      for p in ordered, step in steps do
        if p.request.typeId == 172 || p.request.typeId == 6 then
          let other := OriginalDarkCaster.advanceDust p view
          let q := other.particle
          check (tag ++ s!" shared advanceDust slot {p.slot}")
            (bits q.position, bits q.velocity, q.scale.toBits, q.rotation.toBits, q.noGravity, other.active,
             some (other.light.x, other.light.y, other.light.r.toBits, other.light.g.toBits, other.light.b.toBits))
            (bits step.particle.position, bits step.particle.velocity, step.particle.scale.toBits,
             step.particle.rotation.toBits, step.particle.noGravity, step.active,
             step.light.map fun l => (l.x, l.y, l.r.toBits, l.g.toBits, l.b.toBits))
          stats := { stats with shared := stats.shared + 1 }
      stats := { stats with updates := stats.updates + 1, dustLights := stats.dustLights + actual.size
                            observed := stats.observed + live.size }
  IO.println s!"PASS {name}: {stats.ticks} updates, {stats.created} dust created, {stats.observed} live dust observations, {stats.emitLights} held lights, {stats.updates} UpdateDust, {stats.dustLights} dust lights, {stats.located} located"
  return stats

private def tables (j : Json) : IO Unit := do
  let t ← get j "tables"
  check "ItemID.Sets.Torches" torches.toArray (← (← arr (← get t "torches")).mapM nat)
  check "ItemID.Sets.WaterTorches" waterTorches.toArray (← (← arr (← get t "waterTorches")).mapM nat)
  check "TorchID.Dust" torchDust (← (← arr (← get t "torchDust")).mapM nat)
  check "TorchID.Count" torchDust.size (← nat (← get t "torchCount"))
  let mut colours := 0
  for set in ← arr (← get t "torchColors") do
    let ambient : Ambient := { discoR := 255, discoG := 40, discoB := 120, demonTorch := ← flt (← get set "demonTorch")
                               mouseTextColor := ← nat (← get set "mouseTextColor") }
    let rows ← arr (← get set "rgb")
    for row in rows, index in [0:rows.size] do
      let (r, g, b) := torchColor ((index : Int) - 1) ambient
      check s!"TorchID.TorchColor {(index : Int) - 1} (mouseTextColor {ambient.mouseTextColor})"
        #[r.toBits, g.toBits, b.toBits] (← u32s row)
      colours := colours + 1
  let mut items := 0
  for info in ← arr (← get t "items") do
    let item ← nat (← get info "type")
    if coverage item == .untouched then continue
    -- The location branches assume exactly these SetDefaults / set-table facts.
    check s!"item {item} holdStyle/useStyle/useAnimation/fishingPole"
      ((1 : Int), (1 : Int), (15 : Int), (0 : Int))
      (← int (← get info "holdStyle"), ← int (← get info "useStyle"), ← int (← get info "useAnimation"),
       ← int (← get info "fishingPole"))
    check s!"item {item} claw/betterMelee/isFood/animated" (false, false, false, false)
      (← flag (← get info "claw"), ← flag (← get info "betterMelee"), ← flag (← get info "isFood"),
       ← flag (← get info "animated"))
    items := items + 1
  check "ChildSafety.Disabled default" true (← flag (← get j "childSafetyDefault"))
  check "Main.maxDustToDraw default" 6000 (← nat (← get j "maxDustDefault"))
  IO.println s!"PASS tables: torch sets, TorchID.Dust, {colours} TorchColor values, {items} item definitions"

def main (args : List String) : IO Unit := do
  let dir :: wanted := args | throw (IO.userError "usage: replay <run-dir> [scenario ...]")
  let j ← IO.ofExcept (Json.parse (← IO.FS.readFile (dir ++ "/native.json")))
  tables j
  let textures ← get j "textures"
  let mut total : Stats := {}
  let mut count := 0
  for entry in ← arr (← get j "scenarios") do
    let name ← str entry
    if !wanted.isEmpty && !wanted.contains name then continue
    total := total.add (← scenario (dir ++ "/native/" ++ name ++ ".json") textures)
    count := count + 1
  IO.println s!"PASS {count} scenarios: {total.ticks} original ItemCheck_EmitHeldItemLight calls, {total.created} dust created, {total.observed} live dust observations, {total.emitLights} held lights, {total.updates} UpdateDust calls, {total.dustLights} dust lights, {total.located} itemLocation checks, {total.shared} shared advanceDust cross-checks; full RNG table and cursor after every call"
