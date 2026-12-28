import Lean.Data.Json
import Lean4Terria.OriginalDarkCasterEffects
import Lean4Terria.OriginalTileRules

open Lean Lean4Terria
open OriginalDarkCaster (Enemy Arena)
open OriginalAngryBones (BannerProgress)
open OriginalCollision (Vector Grid)
open OriginalForestGuideArrow (DustPool DustParticle)
open OriginalPlayerLiquidHealth (Health)

private def arr (j : Json) : Array Json := j.getArr?.toOption.getD #[]
private def int (j : Json) : Int := j.getInt?.toOption.getD 0
private def nat (j : Json) : Nat := (int j).toNat
private def flag (j : Json) : Bool := j.getBool?.toOption.getD false
private def f32 (j : Json) : Float32 := Float32.ofBits (nat j).toUInt32

private def vec (j : Json) : Vector :=
  let v := arr j
  ⟨f32 v[0]!, f32 v[1]!⟩

private def bits (v : Vector) : UInt32 × UInt32 := (v.x.toBits, v.y.toBits)

private def rect (j : Json) : Int × Int × Int × Int :=
  let a := arr j
  (int a[0]!, int a[1]!, int a[2]!, int a[3]!)

private def check [BEq α] [Repr α] (field : String) (actual expected : α) : Except String Unit := do
  unless actual == expected do
    throw s!"{field}: Lean {repr actual}, original {repr expected}"

private def readEnemy (j : Json) : Enemy :=
  let f := j.getObjValD
  let ai := (arr (f "ai")).map f32
  { kind := if int (f "netID") == 32 then .caster else .waterSphere, body :=
    { active := flag (f "active"), position := vec (f "position"), velocity := vec (f "velocity")
      oldPosition := vec (f "oldPosition"), oldVelocity := vec (f "oldVelocity")
      width := nat (f "width"), height := nat (f "height")
      direction := int (f "direction"), directionY := int (f "directionY")
      oldDirection := int (f "oldDirection"), oldDirectionY := int (f "oldDirectionY")
      spriteDirection := int (f "spriteDirection"), target := int (f "target"), oldTarget := int (f "oldTarget")
      targetRect := rect (f "targetRect"), aiAction := int (f "aiAction")
      ai0 := ai[0]!, ai1 := ai[1]!, ai2 := ai[2]!, ai3 := ai[3]!
      life := int (f "life"), lifeMax := int (f "lifeMax"), damage := int (f "damage"), defense := int (f "defense")
      collideX := flag (f "collideX"), collideY := flag (f "collideY"), wet := flag (f "wet")
      justHit := flag (f "justHit"), netUpdate := flag (f "netUpdate")
      gfxOffY := f32 (f "gfxOffY"), stepSpeed := f32 (f "stepSpeed"), rotation := f32 (f "rotation")
      knockBackResist := f32 (f "knockBackResist"), value := f32 (f "value"), scale := f32 (f "scale")
      npcSlots := f32 (f "npcSlots"), timeLeft := int (f "timeLeft"), soundDelay := int (f "soundDelay")
      despawnEncouraged := flag (f "despawnEncouraged"), stairFall := flag (f "stairFall")
      immune := (Array.replicate 256 0).set! 0 (int (f "immune"))
      playerInteraction := flag (f "playerInteraction"), frameY := int (f "frameRow")
      frameCounter := (f32 (f "frameCounter")).toFloat } }

private def checkNpc (label : String) (actual expected : Enemy) : Except String Unit := do
  let a := actual.body
  let b := expected.body
  check (label ++ " hp and flags") (a.life, a.active, a.justHit, a.netUpdate) (b.life, b.active, b.justHit, b.netUpdate)
  check (label ++ " position") (bits a.position) (bits b.position)
  check (label ++ " velocity") (bits a.velocity) (bits b.velocity)
  check (label ++ " old position/velocity") (bits a.oldPosition, bits a.oldVelocity)
    (bits b.oldPosition, bits b.oldVelocity)
  check (label ++ " AI") (a.ai0.toBits, a.ai1.toBits, a.ai2.toBits, a.ai3.toBits)
    (b.ai0.toBits, b.ai1.toBits, b.ai2.toBits, b.ai3.toBits)
  check (label ++ " tracking") (a.target, a.oldTarget, a.targetRect, a.direction, a.directionY,
    a.oldDirection, a.oldDirectionY, a.spriteDirection)
    (b.target, b.oldTarget, b.targetRect, b.direction, b.directionY, b.oldDirection, b.oldDirectionY, b.spriteDirection)
  check (label ++ " credit and immunity") (a.playerInteraction, a.immune[0]!)
    (b.playerInteraction, b.immune[0]!)
  check (label ++ " current frame and activity")
    (a.frameY, a.frameCounter.toFloat32.toBits, a.timeLeft, a.despawnEncouraged)
    (b.frameY, b.frameCounter.toFloat32.toBits, b.timeLeft, b.despawnEncouraged)
  check (label ++ " terrain contacts")
    (a.collideX, a.collideY, a.stairFall, a.gfxOffY.toBits, a.stepSpeed.toBits)
    (b.collideX, b.collideY, b.stairFall, b.gfxOffY.toBits, b.stepSpeed.toBits)

private def readRng (j : Json) : Array Int32 × Nat :=
  ((arr (j.getObjValD "table")).map (Int32.ofInt ∘ int), nat (j.getObjValD "index"))

private def checkRand (label : String) (rng : UnifiedRandom) (j : Json) : Except String Unit := do
  let (table, cursor) := rng.state
  let (originalTable, originalCursor) := readRng j
  check (label ++ " RNG cursor") cursor originalCursor
  unless table == originalTable do
    throw (label ++ " RNG seed table differs")

private def grid : Grid :=
  { width := 360, height := 600
    tileAt := fun _ y => if y ≥ 151 then { id := some 44, wall := 96 } else { wall := 96 }
    rules := OriginalTileRules.collision }

private def checkDrop (actual : OriginalItems.Drop) (j : Json) : Except String Unit := do
  let f := j.getObjValD
  check "drop item, count and prefix"
    (actual.stack.item.toNat, actual.stack.count, actual.stack.prefixId.toNat)
    (nat (f "type"), nat (f "count"), nat (f "prefix"))
  check "drop position" (bits actual.position) (bits (vec (f "position")))
  check "drop velocity" (bits actual.velocity) (bits (vec (f "velocity")))

private def checkDrops (actual : Array OriginalItems.Drop) (expected : Json) : Except String Unit := do
  let list := arr expected
  check "number of drops" actual.size list.size
  for i in [:list.size] do
    let some drop := actual[i]? | throw "expected drop"
    checkDrop drop list[i]!

private def readBanner (j : Json) : BannerProgress :=
  let f := j.getObjValD
  ⟨nat (f "kills"), nat (f "claimable"), flag (f "fresh")⟩

private def checkDust (actual : Array DustParticle) (expected : Json) : Except String Unit := do
  let list := arr expected
  check "number of dust spawns" actual.size list.size
  for i in [:list.size] do
    let some n := actual[i]? | throw "expected dust"
    let f := list[i]!.getObjValD
    check "dust type and alpha" (n.request.typeId, n.request.alpha) (nat (f "type"), int (f "alpha"))
    check "dust positions" (bits n.position) (bits (vec (f "position")))
    check "dust velocities" (bits n.velocity) (bits (vec (f "velocity")))
    check "dust scale" n.scale.toBits (f32 (f "scale")).toBits

private def pool (visible : Bool) : DustPool :=
  { capacity := 6000
    viewport := some ⟨if visible then ⟨1750, 1980⟩ else ⟨10, 40⟩, 1120, 704⟩ }

private def color (j : Json) : UInt32 :=
  let a := arr j
  (nat a[0]!).toUInt32 <<< 24 ||| (nat a[1]!).toUInt32 <<< 16 |||
    (nat a[2]!).toUInt32 <<< 8 ||| (nat a[3]!).toUInt32

private def particle (j : Json) : DustParticle :=
  let f := j.getObjValD
  let r := arr (f "frame")
  { slot := nat (f "slot"), request := {
      position := vec (f "position"), width := 0, height := 0, typeId := nat (f "type")
      alpha := int (f "alpha"), color := color (f "color") }
    position := vec (f "position"), velocity := vec (f "velocity")
    scale := f32 (f "scale"), rotation := f32 (f "rotation"), noGravity := flag (f "noGravity")
    frame := ⟨int r[0]!, int r[1]!, int r[2]!, int r[3]!⟩ }

private def compareDust (a : DustParticle) (b : Json) : Except String Unit := do
  let f := b.getObjValD
  let expected := particle b
  check "dust slot" a.slot expected.slot
  checkDust #[a] (.arr #[b])
  check "dust noGravity" a.noGravity expected.noGravity
  check "dust rotation" a.rotation.toBits expected.rotation.toBits
  check "dust frame" (a.frame.x, a.frame.y, a.frame.w, a.frame.h)
    (expected.frame.x, expected.frame.y, expected.frame.w, expected.frame.h)
  check "ordinary particle fadeIn" (f32 (f "fadeIn")).toBits (0 : Float32).toBits
  for (input, index) in (#[(0xffffffff,0), (0x204080ff,1), (0x03070b19,2)] : Array (UInt32 × Nat)) do
    check "dust GetAlpha" (OriginalDarkCaster.dustAlpha a input) (color (arr (f "rgba"))[index]!)

private def view : OriginalForestGuideArrow.Viewport := ⟨⟨1750, 1980⟩, 1120, 704⟩

private def world : Arena :=
  { grid, worldSurface := 115, rockLayer := 170, screenWidth := 1120, screenHeight := 704 }

private def birth (row : Json) : Except String Unit := do
  let f := row.getObjValD
  let source := (f "source").getStr?.toOption.getD ""
  if source == "fire6" then return
  let enemy := readEnemy (f "enemyBefore")
  let rng := UnifiedRandom.seed 732
  let pool : DustPool := { viewport := some view }
  let expected := f "initial"
  let trace := (f "birth").getObjValD
  checkRand "dust birth entry" rng (trace "before")
  let (dust, random) ← if source == "impact" then
    let result := OriginalDarkCaster.hitEffects enemy pool 5 1 6 enemy.toCombatNpc rng
    pure (result.dust, result.random)
  else do
    let player : OriginalGreenSlime.Player := { index := 0, position := ⟨2188, 2374⟩ }
    let step ← OriginalDarkCaster.update world #[player] rng enemy pool
    let step ← if source == "ambient" && step.dust.isEmpty then
        OriginalDarkCaster.update world #[player] step.random step.enemy step.dustPool
      else pure step
    pure (step.dust, step.random)
  check "birth dust count" dust.size (arr expected).size
  for i in [:dust.size] do
    let some particle := dust[i]? | throw "missing generated particle"
    compareDust particle (arr expected)[i]!
  checkRand "dust birth exit" random (trace "after")

private def particles (row : Json) : Except String Nat := do
  birth row
  let f := row.getObjValD
  let mut prior := (arr (f "initial")).map fun j => (particle j, flag (j.getObjValD "active"))
  check "nonempty particle source" (!prior.isEmpty) true
  let mut count := 0
  for fr in arr (f "frames") do
    let x := fr.getObjValD
    let nodes := arr (x "nodes")
    let mut lights := #[]
    let mut next := #[]
    for i in [:prior.size] do
      let some (p, wasActive) := prior[i]? | throw "missing prior particle"
      let (p, active) ← if wasActive then do
        let r := OriginalDarkCaster.advanceDust p view
        lights := lights.push r.light
        count := count + 1
        pure (r.particle, r.active)
      else pure (p, false)
      compareDust p nodes[i]!
      check "dust lifetime" active (flag (nodes[i]!.getObjValD "active"))
      next := next.push (p, active)
    let native := arr (x "lights")
    check "light request count" lights.size native.size
    for i in [:lights.size] do
      let some light := lights[i]? | throw "missing native light"
      let b := native[i]!.getObjValD
      check "light tiles" (light.x, light.y) (int (b "x"), int (b "y"))
      let rgb := (arr (b "rgb")).map f32
      check "light RGB" (light.r.toBits, light.g.toBits, light.b.toBits) (rgb[0]!.toBits, rgb[1]!.toBits, rgb[2]!.toBits)
    let trace := (x "trace").getObjValD
    check "particle update has no RNG draw" (readRng (trace "before")) (readRng (trace "after"))
    check "low particle pressure" (f32 (x "density")).toBits (0 : Float32).toBits
    prior := next
  return count

private def drawCase (row : Json) : Except String Unit := do
  let f := row.getObjValD
  let enemy := readEnemy (f "before")
  let heights := arr (f "texture")
  let frameHeight := if enemy.kind == .caster then 56 else 16
  let rawFrame := rect ((f "before").getObjValD "frame")
  let enemy := { enemy with body.frameY := rawFrame.2.1 / frameHeight }
  let sprite := OriginalDarkCaster.npcSprite enemy (vec (f "screen")) (nat heights[0]!) frameHeight.toNat (color (f "light"))
  let draws := arr (f "draws")
  check "native NPC draw count" draws.size 1
  let draw := draws[0]!.getObjValD
  check "NPC sprite position" (bits sprite.position) (bits (vec (draw "position")))
  check "NPC sprite origin" (bits sprite.origin) (bits (vec (draw "origin")))
  check "NPC sprite source" (sprite.source.x, sprite.source.y, sprite.source.w, sprite.source.h) (rect (draw "source"))
  check "NPC sprite color" sprite.rgba (color (draw "rgba"))
  check "NPC sprite rotation and scale" (sprite.rotation.toBits, sprite.scale.toBits)
    ((f32 (draw "rotation")).toBits, (f32 (draw "scale")).toBits)
  check "NPC flip" sprite.flip (int (draw "effects") == 1)

private def replay (mode path : String) : IO Unit := do
  let parsed ← IO.ofExcept ((Json.parse (← IO.FS.readFile path)).mapError IO.userError)
  let rows := arr (parsed.getObjValD "result")
  let mut updates := 0
  for i in [:rows.size] do
    let result := if mode == "particles" then particles rows[i]! else do
      drawCase rows[i]!
      pure 0
    match result with
    | .ok count => updates := updates + count
    | .error reason =>
      throw (IO.userError s!"{mode} case {i}: {reason}")
  IO.println s!"PASS {mode} {rows.size} native cases, {updates} particle updates"

def main (args : List String) : IO Unit := do
  let mut remaining := args
  while let mode :: path :: rest := remaining do
    replay mode path
    remaining := rest
  unless remaining.isEmpty do throw (IO.userError "expected mode/file pairs")
