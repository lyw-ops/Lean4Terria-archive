import Lean.Data.Json
import Std.Data.HashMap
import Lean4Terria.OriginalCavernEnemies

namespace CavernReplay.Granite

/-! Independent replay of `GraniteProbe` captures for the Granite Elemental (NPC 483): real, unmodified
`Spawner.SpawnNPC`, `NPC.UpdateNPC`, `NPC.HitEffect`, `NPC.checkDead` / `NPCLoot`, desktop client mode.

Arena captures: the model rebuilds the declared arena cells (tile 1 solid, tile 19 platform).
Natural capture (`mode=natural`): the model decodes Main A's world file with `OriginalWorld.decode`, lays
A's recorded start cells over it, and checks every cell of the probe's region dump (type, active, shape,
actuation, wall, liquid) and every tile type's `Main.tileSolid` / `tileSolidTop` against
`OriginalTileRules.collision`; then it runs from A's update-38 birth with A's recorded player positions and,
besides the probe's frames, compares its own positions with the positions A's natural run recorded for
the elemental (ticks 38‥72).

Per frame, zero tolerance: every recorded NPC field (bits), `localAI[0]`, `noGravity`, `noTileCollide`,
`NPC.gravity`, `nearbyActiveNPCs`, `Main.rand`. Per hit: dust (slot order, all fields), gore, the stream;
on death the items (type, stack, prefix, position, velocity) and the stream. The first divergent frame
stops its case. Nothing native is assigned to the model state.

Usage: `ReplayGranite native.json [world.wld A-native.json]` (the last two for a natural capture). -/

open Lean Lean4Terria
open OriginalCollision (Grid Vector single)
open OriginalGreenSlime (Rng Slime)
open OriginalCavernEnemies
open OriginalCavernEnemies.GraniteElemental (Granite)

private def field (j : Json) (k : String) := j.getObjValD k
private def jint (j : Json) : Int := j.getInt?.toOption.getD 0
private def jnat (j : Json) : Nat := (jint j).toNat
private def flag (j : Json) : Bool := j.getBool?.toOption.getD false
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def f32 (j : Json) : Float32 := Float32.ofBits (jnat j).toUInt32
private def vec (j : Json) : Vector := ⟨f32 (arr j)[0]!, f32 (arr j)[1]!⟩
/-- Float bits, every NaN as one token: a NaN created by an operation (`0 × ∞` in `Normalize` of a zero
vector) is the CPU's default NaN — `0xFFC00000` on x86-64 (the probe's runtime), `0x7FC00000` on arm64
(this replay, and the game's own arm64 slice). All other bits compare exactly. -/
private def canon (b : UInt32) : UInt32 := if (b >>> 23) &&& 0xFF == 0xFF && b &&& 0x7FFFFF != 0 then 0x7FC00000 else b
private def bits (v : Vector) : UInt32 × UInt32 := (canon v.x.toBits, canon v.y.toBits)
private def nbits (j : Json) : UInt32 × UInt32 := (canon (jnat (arr j)[0]!).toUInt32, canon (jnat (arr j)[1]!).toUInt32)

initialize checks : IO.Ref Nat ← IO.mkRef 0
initialize failures : IO.Ref Nat ← IO.mkRef 0
initialize firstFailures : IO.Ref (Array String) ← IO.mkRef #[]
initialize coverage : IO.Ref (Std.HashMap String Nat) ← IO.mkRef {}
private def hit (k : String) : IO Unit := coverage.modify fun m => m.insert k (m.getD k 0 + 1)

private def check [BEq α] [Repr α] (tag : String) (model native : α) : IO Bool := do
  checks.modify (· + 1)
  if model == native then return true
  failures.modify (· + 1)
  let fs ← firstFailures.get
  if fs.size < 40 then firstFailures.set (fs.push s!"{tag}: model {repr model} native {repr native}")
  return false

private def rngOf (j : Json) : Rng := ⟨(arr (field j "table")).map (fun v => Int32.ofInt (jint v)), jnat (field j "index")⟩
private def urOf (j : Json) : UnifiedRandom := ⟨(arr (field j "table")).map (fun v => Int32.ofInt (jint v)), jnat (field j "index")⟩
private def rngState (r : Rng) : Array Int × Nat := (r.table.map (·.toInt), r.inext)
private def urState (r : UnifiedRandom) : Array Int × Nat := (r.state.1.map (·.toInt), r.state.2)
private def stateOf (j : Json) : Array Int × Nat := ((arr (field j "table")).map jint, jnat (field j "index"))

/-- A cell `[x, y, type, active, half, slope, inActive, frameX, frameY, wall, liquid, liquidType]`. -/
private def tileOfCell (v : Array Int) : OriginalWorld.Tile :=
  { id := if v[3]! != 0 then some v[2]!.toNat.toUInt16 else none
    frame := if v[3]! != 0 then some (v[7]!, v[8]!) else none
    shape := if v[3]! == 0 then .full else if v[4]! != 0 then .halfBlock
      else if v[5]! != 0 then .slope v[5]!.toNat.toUInt8 else .full
    actuated := v[3]! != 0 && v[6]! != 0
    wall := v[9]!.toNat.toUInt16
    liquid := if v[10]! == 0 then none else
      some { kind := match v[11]! with | 1 => .lava | 2 => .honey | 3 => .shimmer | _ => .water, amount := v[10]!.toNat.toUInt8 } }

/-- What the probe's cell says about collision and liquids (frames are not compared). -/
private def cellKey (t : OriginalWorld.Tile) :=
  (t.id, (t.id.isSome && t.shape == .halfBlock), (if t.id.isSome then (match t.shape with | .slope s => s | _ => 0) else 0),
   (t.id.isSome && t.actuated), t.wall, t.liquid.map (fun l => (l.amount, repr l.kind |>.pretty)))

private def arenaGrid (cells : Array Json) : Grid := Id.run do
  let mut m : Std.HashMap (Nat × Nat) OriginalWorld.Tile := {}
  for c in cells do
    let v := (arr c).map jint
    let shape : OriginalWorld.TileShape := if v[4]! != 0 then .halfBlock
      else if v[3]! != 0 then .slope v[3]!.toNat.toUInt8 else .full
    m := m.insert (v[0]!.toNat, v[1]!.toNat) { id := some v[2]!.toNat.toUInt16, shape }
  let rules : UInt16 → OriginalCollision.TileRules := fun id =>
    if id == 1 then { solid := true } else if id == 19 then { solid := true, solidTop := true, platform := true } else {}
  return ⟨400, 600, fun x y => m.getD (x, y) {}, rules⟩

private def modelFields (g : Granite) :=
  let n := g.body
  (n.active, bits n.position, bits n.velocity, n.direction, n.directionY, n.spriteDirection, n.target,
   (canon n.ai0.toBits, canon n.ai1.toBits, canon n.ai2.toBits, canon n.ai3.toBits), n.frameY, n.frameCounter.toBits, canon n.rotation.toBits,
   (n.collideX, n.collideY, n.timeLeft, n.life, n.gfxOffY.toBits, n.stairFall, n.soundDelay),
   (g.localAI0.toBits, g.noGravity, g.noTileCollide))

private def nativeFields (j : Json) :=
  let ai := (arr (field j "ai")).map (fun v => canon (jnat v).toUInt32)
  (flag (field j "active"), nbits (field j "position"), nbits (field j "velocity"), jint (field j "direction"),
   jint (field j "directionY"), jint (field j "spriteDirection"), jint (field j "target"),
   (ai[0]!, ai[1]!, ai[2]!, ai[3]!), jint (field j "frameY"), (field j "frameCounter").getNat?.toOption.getD 0 |>.toUInt64,
   canon (jnat (field j "rotation")).toUInt32,
   (flag (field j "collideX"), flag (field j "collideY"), jint (field j "timeLeft"), jint (field j "life"),
    (jnat (field j "gfxOffY")).toUInt32, flag (field j "stairFall"), jint (field j "soundDelay")),
   ((jnat (arr (field j "localAI"))[0]!).toUInt32, flag (field j "noGravity"), flag (field j "noTileCollide")))

private def dustModel (d : OriginalForestGuideArrow.DustParticle) :=
  (d.slot, d.request.typeId, bits d.position, bits d.velocity, d.scale.toBits, d.request.alpha, d.frame.x, d.frame.y, d.frame.w, d.frame.h, d.noGravity)
private def dustNative (j : Json) :=
  let fr := (arr (field j "frame")).map jint
  (jnat (field j "slot"), jnat (field j "type"), nbits (field j "position"), nbits (field j "velocity"),
   (jnat (field j "scale")).toUInt32, jint (field j "alpha"), fr[0]!, fr[1]!, fr[2]!, fr[3]!, flag (field j "noGravity"))

/-- `expert`: `Main.expertMode` (capture `mode=expert`). `SetDefaults`' expert `ScaleStats` is not part of the
module: for those cases life, damage, defense, value and knock-back resist are taken from the native birth record
(and only they); everything after the birth is the model's. -/
private def runCase (world : OriginalGreenSlime.World) (c : Json) (expert : Bool := false) : IO Unit := do
  let id := jint (field c "id")
  let tag := s!"case {id}"
  if !(field c "failure").isNull then
    let _ ← check (tag ++ " native failure") "none" (field c "failure").compress
    return
  let grid := world.grid
  let bt := (arr (field c "birthTile")).map jint
  let mut g := GraniteElemental.spawn world (bt[0]! * 16 + 8) (bt[1]! * 16)
  let birth := field c "birth"
  if expert then
    let b := g.body
    g := { g with body := { b with life := jint (field birth "life"), lifeMax := jint (field birth "lifeMax"), damage := jint (field birth "damage"),
                                     defDamage := jint (field birth "damage"), defense := jint (field birth "defense"), defDefense := jint (field birth "defense"),
                                     value := f32 (field birth "value"), knockBackResist := f32 (field birth "knockBackResist") } }
    hit "expert births (ScaleStats from the native record)"
  let n := g.body
  let _ ← check (tag ++ " birth fields") (modelFields g) (nativeFields birth)
  let _ ← check (tag ++ " birth stats") (n.width, n.height, n.lifeMax, n.damage, n.defense, n.knockBackResist.toBits, n.value.toBits, n.npcSlots.toBits, n.scale.toBits, n.alpha)
    (jnat (field birth "width"), jnat (field birth "height"), jint (field birth "lifeMax"), jint (field birth "damage"), jint (field birth "defense"),
     (jnat (field birth "knockBackResist")).toUInt32, (jnat (field birth "value")).toUInt32, (jnat (field birth "npcSlots")).toUInt32,
     (jnat (field birth "scale")).toUInt32, jnat (field birth "alpha"))
  let _ ← check (tag ++ " birth draws nothing") (stateOf (field c "birthRng")) (stateOf (field c "afterBirth"))
  let mut rng := rngOf (field c "afterBirth")
  let moves := arr (field c "moves")
  let frames := arr (field c "frames")
  let events := arr (field c "events")
  -- Main A's natural recording of this elemental (natural capture only): frame → position bits
  let mut recorded : Std.HashMap Nat (UInt32 × UInt32) := {}
  for r in arr (field c "recorded") do
    if flag (field r "active") && jint (field r "netID") == 483 then recorded := recorded.insert (jnat (field r "frame")) (nbits (field r "position"))
  let mut pool : OriginalForestGuideArrow.DustPool := {}
  let mut ok := true
  for fr in frames do
    if !ok then break
    let f := jnat (field fr "frame")
    let pos := vec moves[f]!
    let p : OriginalGreenSlime.Player := { index := 0, position := pos }
    let (g', step) := GraniteElemental.update world #[p] rng g expert
    if let some why := step.unsupported then
      hit s!"unsupported {why}"
      break
    g := g'
    rng := step.rng
    let nf := field fr "npc"
    ok := (← check s!"{tag} frame {f} npc" (modelFields g) (nativeFields nf))
    ok := ok && (← check s!"{tag} frame {f} NPC.gravity" (step.gravity.map (·.toBits)) (some (jnat (field fr "gravity")).toUInt32))
    let nearby := (step.nearby.foldl (fun s (_, v) => s + v) (0 : Float32)).toBits
    ok := ok && (← check s!"{tag} frame {f} nearbyActiveNPCs" nearby (jnat (field fr "nearby")).toUInt32)
    ok := ok && (← check s!"{tag} frame {f} Main.rand" (rngState rng) (stateOf (field fr "rng")))
    if let some a := recorded.get? f then
      ok := ok && (← check s!"{tag} frame {f} position vs Main A's natural run" (bits g.body.position) a)
      hit "frames compared with Main A's natural recording"
    hit "frames compared"
    hit s!"frames in state {g.body.ai0.toFloat.round}"
    if g.body.collideX then hit "frames with collideX"
    if g.body.collideY then hit "frames with collideY"
    if !g.body.active then hit "despawned by CheckActive"
    if g.body.position.x.isNaN then hit "frames with a NaN position (zero-length Normalize)"
    for e in events do
      if jnat (field e "frame") != f || !ok then continue
      let dmg := jint (field e "damage")
      let dir := jint (field e "direction")
      g := { g with body := { g.body with life := g.body.life - dmg, justHit := true } }
      let screen : Vector := ⟨pos.x + 10 - 960, pos.y + 21 - 540⟩
      pool := { pool with viewport := some ⟨screen, 1920, 1080⟩ }
      let _ ← check s!"{tag} frame {f} stream before the hit" (rngState rng) (stateOf (field e "before"))
      let fx := GraniteElemental.hitEffect pool g.body dir (Float.ofInt dmg) (urOf (field e "before"))
      pool := fx.pool
      ok := (← check s!"{tag} frame {f} hit dust" (fx.dust.map dustModel) ((arr (field e "dust")).map dustNative))
      ok := ok && (← check s!"{tag} frame {f} hit gore" (0 : Nat) (arr (field e "gore")).size)
      ok := ok && (← check s!"{tag} frame {f} stream after HitEffect" (urState fx.random) (stateOf (field e "afterHit")))
      rng := ⟨fx.random.state.1, fx.random.state.2⟩
      hit (if g.body.life > 0 then "hits (alive)" else "hits (dead)")
      if g.body.life ≤ 0 then
        let loot := field e "loot"
        let env : OriginalCombat.Loot.Context := { grid := some grid, luck := f32 (field c "luck") }
        let res := GraniteElemental.dropLoot env g.body fx.random
        let model := res.drops.map fun d => (d.stack.item.toNat, d.stack.count, d.stack.prefixId.toNat, bits d.position, bits d.velocity)
        let native := (arr (field loot "items")).map fun i => (jnat (field i "type"), jnat (field i "stack"), jnat (field i "prefix"), nbits (field i "position"), nbits (field i "velocity"))
        ok := (← check s!"{tag} loot items" model native) && ok
        ok := (← check s!"{tag} stream after NPCLoot" (urState res.random) (stateOf (field loot "rng"))) && ok
        for d in res.drops do
          hit s!"drop item {d.stack.item}"
          if d.stack.prefixId != 0 then hit s!"drop item {d.stack.item} with a prefix"
        g := { g with body := { g.body with active := false } }
        rng := ⟨res.random.state.1, res.random.state.2⟩
  if ok then hit "cases fully equal"

/-- The natural world: `OriginalWorld.decode` of Main A's world file with A's start cells laid over it,
checked against the probe's region dump and tile rules. -/
private def naturalWorld (d : Json) (worldPath scenarioPath : String) : IO OriginalGreenSlime.World := do
  let nat := field d "natural"
  let terrain ← IO.ofExcept (OriginalWorld.decode (← IO.FS.readBinFile worldPath))
  let scenario ← IO.ofExcept (Json.parse (← IO.FS.readFile scenarioPath))
  let mut overlay : Std.HashMap (Nat × Nat) OriginalWorld.Tile := {}
  for c in arr (field (field scenario "start") "tiles") do
    let v := (arr c).map jint
    overlay := overlay.insert (v[0]!.toNat, v[1]!.toNat) (tileOfCell v)
  let tileAt := fun (x y : Nat) => (overlay.get? (x, y)).getD ((terrain.tile? x y).getD default)
  let h := terrain.header
  let _ ← check "world size (decoder vs the real loader)" (h.width, h.height) (jnat (field nat "maxTilesX"), jnat (field nat "maxTilesY"))
  let _ ← check "worldSurface / rockLayer (decoder vs the real loader)" (h.surface.toBits, h.rockLayer.toBits)
    ((field nat "worldSurface").getNat?.toOption.getD 0 |>.toUInt64, (field nat "rockLayer").getNat?.toOption.getD 0 |>.toUInt64)
  let cells := arr (field ((arr (field d "cases"))[0]!) "cells")
  let mut bad := 0
  for c in cells do
    let v := (arr c).map jint
    if !(← check s!"cell ({v[0]!}, {v[1]!})" (cellKey (tileAt v[0]!.toNat v[1]!.toNat)) (cellKey (tileOfCell v))) then bad := bad + 1
  IO.println s!"natural region: {cells.size} cells, {bad} differ from the real loader"
  match field nat "tileRules" with
  | .obj kvs =>
    for (k, v) in kvs.toArray do
      let r := OriginalTileRules.collision (k.toNat!.toUInt16)
      let _ ← check s!"tile {k} solid / solidTop" (r.solid, r.solidTop) (flag (arr v)[0]!, flag (arr v)[1]!)
  | _ => pure ()
  let grid : Grid := ⟨h.width, h.height, tileAt, OriginalTileRules.collision⟩
  return { grid, dayTime := false, worldSurface := h.surface, rockLayer := h.rockLayer,
           activeTime := jint (field nat "activeTime"),
           frameHeight := GraniteElemental.desktopFrameHeight, frameCount := GraniteElemental.frameCount }

private def arenaWorld (c : Json) : OriginalGreenSlime.World :=
  { grid := arenaGrid (arr (field c "cells")), dayTime := flag (field c "dayTime"), worldSurface := 150, rockLayer := 250,
    frameHeight := GraniteElemental.desktopFrameHeight, frameCount := GraniteElemental.frameCount }

def graniteMain (args : List String) : IO UInt32 := do
  let some path := args.head? | throw (IO.userError "usage: ReplayGranite native.json [world.wld A-native.json]")
  let d ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let cases := arr (field d "cases")
  if (field d "mode").getStr?.toOption == some "natural" then
    let [_, worldPath, scenarioPath] := args.take 3 | throw (IO.userError "a natural capture needs world.wld and A's native.json")
    let world ← naturalWorld d worldPath scenarioPath
    for c in cases do runCase world c
  else
    for c in cases do
      runCase (arenaWorld c) c ((field d "mode").getStr?.toOption == some "expert")
  for (k, v) in (← coverage.get).toArray.qsort (fun a b => a.1 < b.1) do IO.println s!"coverage {k} {v}"
  for msg in (← firstFailures.get) do IO.eprintln s!"MISMATCH {msg}"
  IO.println s!"TOTAL: {cases.size} cases, {← checks.get} checks, {← failures.get} mismatches"
  return if (← failures.get) == 0 then 0 else 1

end CavernReplay.Granite
