import Lean.Data.Json
import Std.Data.HashMap
import Lean4Terria.OriginalCavernEnemies

namespace CavernReplay.Bat

/-! Independent replay of `EnemyProbe` captures (real, unmodified `Spawner.SpawnNPC`, `NPC.UpdateNPC`,
`NPC.HitEffect`, `NPC.checkDead` / `NPCLoot`, desktop client mode).

Per case the model rebuilds the declared arena (tile cells; rules: tile 1 solid, tile 19 solid-top
platform, as `Main.tileSolid` / `tileSolidTop` say), starts from the native birth call arguments
(`Bottom = (16 x + 8, 16 y)`), and runs one model update per native frame with the declared player
position of that frame. Compared with zero tolerance after every frame: every NPC field the probe
records (bits of floats and of the double frame counter), `NPC.gravity`, the player's
`nearbyActiveNPCs`, and `Main.rand` (table and cursor). At a declared hit: `life -= damage`, the model's
`hitEffect` (dust and gore, slot order, all fields; dust pool and viewport as the probe left them), and
on death the model's `dropLoot` (items in slot order: type, stack, prefix, position, velocity) and the
stream after each. The first divergent frame of a case stops that case (later frames would only repeat
it). Nothing native is assigned to the model state. -/

open Lean Lean4Terria
open OriginalCollision (Grid Vector single)
open OriginalGreenSlime (Rng Slime)
open OriginalCavernEnemies

private def field (j : Json) (k : String) := j.getObjValD k
private def jint (j : Json) : Int := j.getInt?.toOption.getD 0
private def jnat (j : Json) : Nat := (jint j).toNat
private def flag (j : Json) : Bool := j.getBool?.toOption.getD false
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def f32 (j : Json) : Float32 := Float32.ofBits (jnat j).toUInt32
private def vec (j : Json) : Vector := ⟨f32 (arr j)[0]!, f32 (arr j)[1]!⟩
private def bits (v : Vector) : UInt32 × UInt32 := (v.x.toBits, v.y.toBits)
private def nbits (j : Json) : UInt32 × UInt32 := ((jnat (arr j)[0]!).toUInt32, (jnat (arr j)[1]!).toUInt32)

initialize failures : IO.Ref Nat ← IO.mkRef 0
initialize checks : IO.Ref Nat ← IO.mkRef 0
initialize firstFailures : IO.Ref (Array String) ← IO.mkRef #[]
initialize coverage : IO.Ref (Std.HashMap String Nat) ← IO.mkRef {}

private def hit (k : String) : IO Unit := coverage.modify fun m => m.insert k (m.getD k 0 + 1)

/-- Returns whether it matched. -/
private def check [BEq α] [Repr α] (tag : String) (model native : α) : IO Bool := do
  checks.modify (· + 1)
  if model == native then return true
  failures.modify (· + 1)
  firstFailures.modify fun a => if a.size < 80 then a.push s!"{tag}: model {reprStr model} native {reprStr native}" else a
  return false

private def rngOf (j : Json) : Rng := ⟨(arr (field j "table")).map (fun v => Int32.ofInt (jint v)), jnat (field j "index")⟩
private def urOf (j : Json) : UnifiedRandom := ⟨(arr (field j "table")).map (fun v => Int32.ofInt (jint v)), jnat (field j "index")⟩
private def rngState (r : Rng) : Array Int × Nat := (r.table.map (·.toInt), r.inext)
private def urState (r : UnifiedRandom) : Array Int × Nat := (r.state.1.map (·.toInt), r.state.2)
private def stateOf (j : Json) : Array Int × Nat := ((arr (field j "table")).map jint, jnat (field j "index"))

private def gridOf (cells : Array Json) : Grid := Id.run do
  let mut m : Std.HashMap (Nat × Nat) OriginalWorld.Tile := {}
  for c in cells do
    let v := (arr c).map jint
    let shape : OriginalWorld.TileShape := if v[4]! != 0 then .halfBlock
      else if v[3]! != 0 then .slope v[3]!.toNat.toUInt8 else .full
    m := m.insert (v[0]!.toNat, v[1]!.toNat) { id := some v[2]!.toNat.toUInt16, shape }
  let rules : UInt16 → OriginalCollision.TileRules := fun id =>
    if id == 1 then { solid := true } else if id == 19 then { solid := true, solidTop := true, platform := true } else {}
  return ⟨400, 600, fun x y => m.getD (x, y) {}, rules⟩

/-- The recorded NPC fields, model side. -/
private def modelFields (n : Slime) :=
  (n.active, bits n.position, bits n.velocity, n.direction, n.directionY, n.spriteDirection, n.target,
   (n.ai0.toBits, n.ai1.toBits, n.ai2.toBits, n.ai3.toBits), n.frameY, n.frameCounter.toBits, n.rotation.toBits,
   (n.collideX, n.collideY, n.timeLeft, n.life, n.gfxOffY.toBits, n.stairFall, n.soundDelay))

private def nativeFields (j : Json) :=
  let ai := (arr (field j "ai")).map (fun v => (jnat v).toUInt32)
  (flag (field j "active"), nbits (field j "position"), nbits (field j "velocity"), jint (field j "direction"),
   jint (field j "directionY"), jint (field j "spriteDirection"), jint (field j "target"),
   (ai[0]!, ai[1]!, ai[2]!, ai[3]!), jint (field j "frameY"), (field j "frameCounter").getNat?.toOption.getD 0 |>.toUInt64,
   (jnat (field j "rotation")).toUInt32,
   (flag (field j "collideX"), flag (field j "collideY"), jint (field j "timeLeft"), jint (field j "life"),
    (jnat (field j "gfxOffY")).toUInt32, flag (field j "stairFall"), jint (field j "soundDelay")))

private def dustModel (d : OriginalForestGuideArrow.DustParticle) :=
  (d.slot, d.request.typeId, bits d.position, bits d.velocity, d.scale.toBits, d.request.alpha, d.frame.x, d.frame.y, d.frame.w, d.frame.h, d.noGravity)
private def dustNative (j : Json) :=
  let fr := (arr (field j "frame")).map jint
  (jnat (field j "slot"), jnat (field j "type"), nbits (field j "position"), nbits (field j "velocity"),
   (jnat (field j "scale")).toUInt32, jint (field j "alpha"), fr[0]!, fr[1]!, fr[2]!, fr[3]!, flag (field j "noGravity"))

private def runCase (c : Json) : IO Unit := do
  let id := jint (field c "id")
  let tag := s!"case {id}"
  let type := jint (field c "type")
  if !(field c "failure").isNull then
    let _ ← check (tag ++ " native failure") "none" (field c "failure").compress
    return
  let grid := gridOf (arr (field c "cells"))
  let world : OriginalGreenSlime.World := { grid := grid, dayTime := flag (field c "dayTime"), worldSurface := 150, rockLayer := 250, frameHeight := CaveBat.desktopFrameHeight, frameCount := CaveBat.frameCount }
  let bt := (arr (field c "birthTile")).map jint
  let mut n := CaveBat.spawn world (bt[0]! * 16 + 8) (bt[1]! * 16)
  let birth := field c "birth"
  -- SetDefaults / NewNPC fields at birth
  let _ ← check (tag ++ " birth fields") (modelFields n) (nativeFields birth)
  let _ ← check (tag ++ " birth stats") (n.width, n.height, n.lifeMax, n.damage, n.defense, n.knockBackResist.toBits, n.value.toBits, n.npcSlots.toBits, n.scale.toBits, n.alpha)
    (jnat (field birth "width"), jnat (field birth "height"), jint (field birth "lifeMax"), jint (field birth "damage"), jint (field birth "defense"),
     (jnat (field birth "knockBackResist")).toUInt32, (jnat (field birth "value")).toUInt32, (jnat (field birth "npcSlots")).toUInt32,
     (jnat (field birth "scale")).toUInt32, jnat (field birth "alpha"))
  let _ ← check (tag ++ " birth draws nothing") (stateOf (field c "birthRng")) (stateOf (field c "afterBirth"))
  let mut rng := rngOf (field c "afterBirth")
  let moves := arr (field c "moves")
  let frames := arr (field c "frames")
  let events := arr (field c "events")
  let mut pool : OriginalForestGuideArrow.DustPool := {}
  let mut goreOcc : Array Bool := Array.replicate 600 false
  let mut items : Nat := 0
  let mut ok := true
  for fr in frames do
    if !ok then break
    let f := jnat (field fr "frame")
    let pos := vec moves[f]!
    let p : OriginalGreenSlime.Player := { index := 0, position := pos }
    let step := CaveBat.update world #[p] rng n
    if let some why := step.unsupported then
      hit s!"unsupported {why}"
      break
    n := step.slime
    rng := step.rng
    let nf := field fr "npc"
    ok := (← check s!"{tag} frame {f} npc" (modelFields n) (nativeFields nf))
    ok := ok && (← check s!"{tag} frame {f} NPC.gravity" (step.gravity.map (·.toBits)) (some (jnat (field fr "gravity")).toUInt32))
    let nearby := (step.nearby.foldl (fun s (_, v) => s + v) (0 : Float32)).toBits
    ok := ok && (← check s!"{tag} frame {f} nearbyActiveNPCs" nearby (jnat (field fr "nearby")).toUInt32)
    ok := ok && (← check s!"{tag} frame {f} Main.rand" (rngState rng) (stateOf (field fr "rng")))
    hit "frames compared"
    if n.collideX then hit "frames with collideX"
    if n.collideY then hit "frames with collideY"
    if n.ai1 > 200 then hit "frames erratic (ai1 > 200)"
    -- a declared hit after this frame
    for e in events do
      if jnat (field e "frame") != f || !ok then continue
      let dmg := jint (field e "damage")
      let dir := jint (field e "direction")
      n := { n with life := n.life - dmg }
      let screen : Vector := ⟨pos.x + 10 - 960, pos.y + 21 - 540⟩
      pool := { pool with viewport := some ⟨screen, 1920, 1080⟩ }
      let _ ← check s!"{tag} frame {f} stream before the hit" (rngState rng) (stateOf (field e "before"))
      let fx := CaveBat.hitEffect grid pool goreOcc n dir (Float.ofInt dmg) (urOf (field e "before"))
      pool := fx.pool
      goreOcc := fx.goreOccupied
      ok := (← check s!"{tag} frame {f} hit dust" (fx.dust.map dustModel) ((arr (field e "dust")).map dustNative))
      ok := ok && (← check s!"{tag} frame {f} hit gore" (fx.gore.map fun g => (g.slot, g.typeId, bits g.position, bits g.velocity))
        ((arr (field e "gore")).map fun g => (jnat (field g "slot"), jnat (field g "type"), nbits (field g "position"), nbits (field g "velocity"))))
      ok := ok && (← check s!"{tag} frame {f} stream after HitEffect" (urState fx.random) (stateOf (field e "afterHit")))
      rng := ⟨fx.random.state.1, fx.random.state.2⟩
      hit (if n.life > 0 then "hits (alive)" else "hits (dead)")
      if n.life ≤ 0 then
        let loot := field e "loot"
        let env : OriginalCombat.Loot.Context := { grid := some grid, luck := f32 (field c "luck") }
        let res := CaveBat.dropLoot env n fx.random
        let model := res.drops.map fun d => (d.stack.item.toNat, d.stack.count, d.stack.prefixId.toNat, bits d.position, bits d.velocity)
        let native := (arr (field loot "items")).map fun i => (jnat (field i "type"), jnat (field i "stack"), jnat (field i "prefix"), nbits (field i "position"), nbits (field i "velocity"))
        ok := (← check s!"{tag} loot items" model native) && ok
        ok := (← check s!"{tag} stream after NPCLoot" (urState res.random) (stateOf (field loot "rng"))) && ok
        for d in res.drops do hit s!"drop item {d.stack.item}"
        items := items + res.drops.size
        n := { n with active := false }
        rng := ⟨res.random.state.1, res.random.state.2⟩
  if ok then hit "cases fully equal"
  let _ := items

def batMain (args : List String) : IO UInt32 := do
  let some path := args.head? | throw (IO.userError "usage: ReplayCavern native.json")
  let d ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let cases := arr (field d "cases")
  for c in cases do runCase c
  for (k, v) in (← coverage.get).toArray.qsort (fun a b => a.1 < b.1) do IO.println s!"coverage {k} {v}"
  for msg in (← firstFailures.get) do IO.eprintln s!"MISMATCH {msg}"
  IO.println s!"TOTAL: {cases.size} cases, {← checks.get} checks, {← failures.get} mismatches"
  return if (← failures.get) == 0 then 0 else 1

end CavernReplay.Bat
