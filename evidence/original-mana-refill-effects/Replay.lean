import Lean.Data.Json
import Lean4Terria.OriginalManaRefillEffects

open Lean Lean4Terria OriginalManaRefillEffects
open OriginalCollision (Vector single)
open OriginalForestGuideArrow (DustPool Viewport)
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def int (j : Json) := j.getInt?.toOption.getD 0
private def nat (j : Json) := (int j).toNat
private def flag (j : Json) := j.getBool?.toOption.getD false
private def str (j : Json) := j.getStr?.toOption.getD ""
private def f32 (j : Json) : Float32 := Float32.ofBits (nat j).toUInt32
private def number (j : Json) : Float32 :=
  ((j.getNum?.toOption.map fun (n : JsonNumber) => n.toFloat).getD 0).toFloat32
private def vec (j : Json) : Vector := let a := arr j; ⟨f32 a[0]!,f32 a[1]!⟩
private def bits (v : Vector) := (v.x.toBits,v.y.toBits)
private def check [BEq α] [Repr α] (label : String) (a b : α) : IO Unit := do
  unless a == b do throw (IO.userError s!"{label}: Lean {repr a}; native {repr b}")
private def checkRng (tag : String) (r : UnifiedRandom) (j : Json) : IO Unit :=
  check (tag ++ " full RNG") (r.state.1.map Int32.toInt,r.state.2)
    ((arr (j.getObjValD "table")).map int,nat (j.getObjValD "index"))
private def sorted (particles : Array Particle) : Array Particle :=
  particles.filter (·.active) |>.qsort (fun a b => a.dust.slot < b.dust.slot)
private def checkParticles (tag : String) (particles : Array Particle) (j : Json) : IO Unit := do
  let particles := sorted particles
  let expected := arr j
  check (tag ++ " particle count") particles.size expected.size
  for (particle, row) in particles.zip expected do
    let p := particle.dust
    let f := row.getObjValD
    let frame := (arr (f "frame")).map int
    check (tag ++ s!" slot {p.slot} fields")
      (p.slot,p.request.typeId,p.request.alpha,p.noGravity)
      (nat (f "slot"),nat (f "type"),int (f "alpha"),flag (f "noGravity"))
    check (tag ++ " position/velocity") (bits p.position,bits p.velocity) (bits (vec (f "position")),bits (vec (f "velocity")))
    check (tag ++ " scale/rotation") (p.scale.toBits,p.rotation.toBits) ((f32 (f "scale")).toBits,(f32 (f "rotation")).toBits)
    check (tag ++ " frame") (p.frame.x,p.frame.y,p.frame.w,p.frame.h) (frame[0]!,frame[1]!,frame[2]!,frame[3]!)
    check (tag ++ " fixed fields") (flag (f "active"),flag (f "noLight"),flag (f "noLightEmittance"),flag (f "firstFrame"),flag (f "customPlayer"),flag (f "shader"),nat (f "fadeIn"),nat (f "color"))
      (true,true,false,true,false,false,0,0)
private def occupied (kind : String) (slot : Nat) : Bool :=
  kind == "full" || (kind == "last" && slot != 5999) || (kind == "mixed" && slot % 2 == 0) ||
    (kind.startsWith "prefix-" && slot < (kind.drop 7).toString.toNat!)
private def rgbaToFna (c : UInt32) : UInt32 :=
  (c >>> 24) ||| (((c >>> 16) &&& 255) <<< 8) ||| (((c >>> 8) &&& 255) <<< 16) ||| ((c &&& 255) <<< 24)
def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "native JSON required")
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let mut phases := 0
  let mut births := 0
  let mut observations := 0
  let mut updates := 0
  let mut lightCount := 0
  for trace in arr (data.getObjValD "traces") do
    let f := trace.getObjValD
    let name := str (f "name")
    let pos := arr (f "position")
    let mut position : Vector := ⟨number pos[0]!,number pos[1]!⟩
    let view : Viewport := { position := ⟨0,0⟩,width := 1120,height := 704 }
    let mut pool : DustPool := {
      viewport := some view,enabled := flag (f "enabled")
      density := number (f "density")
      occupied := (Array.range 6000).map (occupied (str (f "occupied"))) }
    let mut random := UnifiedRandom.seed (int (f "seed"))
    let mut particles : Array Particle := #[]
    let mut mana : Int := if f "initialMana" == Json.null then 19 else int (f "initialMana")
    let mut count : Int := 119
    for row in arr (f "rows") do
      let q := row.getObjValD
      let tag := name ++ s!" tick {nat (q "tick")}:"
      mana := mana + int (q "delta")
      let before := (q "before").getObjValD
      checkRng (tag ++ " entry") random (before "random")
      check (tag ++ " entry mana/count") (mana,count) (int (before "mana"),int (before "count"))
      checkParticles (tag ++ " entry") particles (q "particlesBefore")
      -- Independent ordinary numerical regeneration; only declared mana deltas
      -- are applied. No recorded per-tick value is assigned to this state.
      let fraction : Float32 := single mana / 20
      let regen := max 2 ((14 * (0.5 + 0.5 * fraction) : Float32).toInt32.toInt)
      let total := count + regen
      let priorMana := mana
      mana := min 20 (mana + total / 120)
      count := total % 120
      let input : Input := {
        restored := mana > priorMana,mana,maximum := 20
        localPlayer := flag (f "local"),manaV2 := flag (f "manaV2")
        itemAnimation := int (q "animation"),reuseDelay := int (q "reuse")
        position }
      let emitted := emit input pool random
      pool := emitted.pool
      random := emitted.random
      births := births + emitted.particles.size
      particles := particles ++ emitted.particles
      let after := (q "after").getObjValD
      check (tag ++ " numerical regen") (mana,count,regen) (int (after "mana"),int (after "count"),int (after "regen"))
      check (tag ++ " sound request") emitted.sound.isSome (nat (q "sounds") == 1)
      checkRng (tag ++ " after emit") random (after "random")
      checkParticles (tag ++ " after emit") particles (q "particlesAfter")
      let movement := vec (q "movement")
      position := position + movement
      let mut lights : Array (Int × Int × UInt32 × UInt32 × UInt32) := #[]
      if flag (f "updates") then
        let mut next := #[]
        for p in sorted particles do
          let advanced := p.advance movement (flag (f "wet")) view
          if let some light := advanced.light then lights := lights.push (light.x,light.y,light.r.toBits,light.g.toBits,light.b.toBits)
          if advanced.particle.active then next := next.push advanced.particle
          else pool := { pool with occupied := pool.occupied.set! p.dust.slot false }
          updates := updates + 1
        particles := next
      checkParticles (tag ++ " after dust") particles (q "particlesAfterDust")
      checkRng (tag ++ " after dust") random ((q "afterDust").getObjValD "random")
      let expectedLights := (arr (q "lights")).map fun j =>
        let a := arr (j.getObjValD "rgb")
        (int (j.getObjValD "x"),int (j.getObjValD "y"),(nat a[0]!).toUInt32,(nat a[1]!).toUInt32,(nat a[2]!).toUInt32)
      check (tag ++ " light requests") lights expectedLights
      let colors := (arr (q "colors")).map fun j => (nat (j.getObjValD "slot"),(nat (j.getObjValD "value")).toUInt32)
      check (tag ++ " GetAlpha") ((sorted particles).map fun p => (p.dust.slot,rgbaToFna (p.getAlpha 0x6080c0ff))) colors
      phases := phases + 1
      observations := observations + particles.size
      lightCount := lightCount + lights.size
  IO.println s!"PASS {phases} original UpdateManaRegen phases; {births} dust45 births; {updates} continuous particle updates; {observations} live/GetAlpha observations; {lightCount} lighting requests; complete RNG at every phase"
