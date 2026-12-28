import Lean.Data.Json
import Lean4Terria.OriginalForestBird
import Lean4Terria.OriginalTileRules

open Lean Lean4Terria OriginalForestBird
open OriginalCollision (Grid Vector)
open OriginalWorld (Tile)

private def field (j : Json) (key : String) := j.getObjValD key
private def int (j : Json) := j.getInt?.toOption.getD 0
private def float (j : Json) := (j.getNum?.toOption.map JsonNumber.toFloat).getD 0
private def nat (j : Json) := (int j).toNat
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def str (j : Json) := j.getStr?.toOption.getD ""
private def flag (j : Json) := j.getBool?.toOption.getD false
private def bits (j : Json) : UInt32 := (nat j).toUInt32
private def vec (j : Json) : Vector :=
  let v := arr j
  ⟨Float32.ofBits (bits v[0]!), Float32.ofBits (bits v[1]!)⟩
private def vecBits (v : Vector) := (v.x.toBits, v.y.toBits)

private def check [BEq α] [Repr α] (path : String) (actual expected : α) : IO Unit := do
  unless actual == expected do
    throw (IO.userError s!"{path}: Lean {repr actual}, native {repr expected}")

private structure Patch where
  x : Nat
  y : Nat
  width : Nat
  height : Nat
  tiles : Array Tile

private def tileFromProbe (row : Json) : Tile :=
  let r := arr row
  let id := if int r[0]! < 0 then none else some (nat r[0]!).toUInt16
  let slope := (nat r[1]!).toUInt8
  let shape : OriginalWorld.TileShape := if slope != 0 then .slope slope
    else if flag r[2]! then .halfBlock else .full
  let kind : OriginalWorld.LiquidKind := match nat r[4]! with
    | 1 => .lava
    | 2 => .honey
    | 3 => .shimmer
    | _ => .water
  let amount := (nat r[5]!).toUInt8
  { id, shape, wall := (nat r[6]!).toUInt16, actuated := flag r[3]!
    liquid := if amount == 0 then none else some ⟨kind, amount⟩ }

private def probeGrid (terrain : OriginalWorld.Terrain) (capture : Json) : Grid :=
  let grid := Grid.ofTerrain terrain OriginalTileRules.collision
  let patches : Array Patch := (arr (field capture "tiles")).map fun patch =>
    let box := (arr (field patch "box")).map nat
    ⟨box[0]!, box[1]!, box[2]! - box[0]! + 1, box[3]! - box[1]! + 1,
      (arr (field patch "cells")).map tileFromProbe⟩
  { grid with tileAt := fun x y =>
      match patches.find? (fun p => p.x ≤ x && x < p.x + p.width && p.y ≤ y && y < p.y + p.height) with
      | none => grid.tileAt x y
      | some p => p.tiles[(x - p.x) * p.height + (y - p.y)]! }

open OriginalGreenSlime (Player Rng World)

private def actorMatches (tag : String) (n : Bird) (row : Json) : IO Unit := do
  let f := field row
  check (tag ++ " type") (n.kind.typeId, n.kind.typeId, 24) (int (f "type"), int (f "netID"), int (f "aiStyle"))
  check (tag ++ " position") (vecBits n.position) (vecBits (vec (f "position")))
  check (tag ++ " velocity") (vecBits n.velocity) (vecBits (vec (f "velocity")))
  check (tag ++ " oldPosition") (vecBits n.oldPosition) (vecBits (vec (f "oldPosition")))
  check (tag ++ " oldVelocity") (vecBits n.oldVelocity) (vecBits (vec (f "oldVelocity")))
  check (tag ++ " flags") (n.active, n.friendly, n.noGravity, n.justHit, n.netUpdate)
    (flag (f "active"), flag (f "friendly"), flag (f "noGravity"), flag (f "justHit"), flag (f "netUpdate"))
  check (tag ++ " collision") (n.collideX, n.collideY, n.wet, n.stairFall)
    (flag (f "collideX"), flag (f "collideY"), flag (f "wet"), flag (f "stairFall"))
  check (tag ++ " current target/aspect") (n.target, n.direction, n.directionY, n.spriteDirection)
    (int (f "target"), int (f "direction"), int (f "directionY"), int (f "spriteDirection"))
  check (tag ++ " previous target/aspect") (n.oldTarget, n.oldDirection, n.oldDirectionY)
    (int (f "oldTarget"), int (f "oldDirection"), int (f "oldDirectionY"))
  check (tag ++ " dimensions/life") (n.width, n.height, n.life, n.lifeMax, n.npcSlots.toBits)
    (nat (f "width"), nat (f "height"), int (f "life"), int (f "lifeMax"), bits (f "npcSlots"))
  check (tag ++ " counters") (n.soundDelay, n.timeLeft, n.catchableNPCTempImmunityCounter)
    (int (f "soundDelay"), int (f "timeLeft"), int (f "catchableNPCTempImmunityCounter"))
  check (tag ++ " frame") (n.textureFrame, n.frameCounter.toBits, n.rotation.toBits)
    ((0, 24 * nat (f "frameY"), 30, 24), (nat (f "frameCounter")).toUInt64, bits (f "rotation"))
  check (tag ++ " offsets") (n.gfxOffY.toBits, n.stepSpeed.toBits) (bits (f "gfxOffY"), bits (f "stepSpeed"))
  check (tag ++ " AI") (#[n.ai0.toBits, 0, 0, 0], (#[0, 0, 0, if n.dropped then 1065353216 else 0] : Array UInt32))
    ((arr (f "ai")).map bits, (arr (f "localAI")).map bits)

private def replay (worldFile captureFile : String) (savedTerrain : Bool) : IO Unit := do
  let archive ← IO.ofExcept (OriginalWorld.decodeArchive (← IO.FS.readBinFile worldFile))
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile captureFile))
  let env := field data "environment"
  let grid := if savedTerrain then Grid.ofTerrain archive.terrain OriginalTileRules.collision else probeGrid archive.terrain data
  let world : World := {
    grid, worldSurface := archive.terrain.header.surface, rockLayer := archive.terrain.header.rockLayer
    screenWidth := int (field env "sWidth"), screenHeight := int (field env "sHeight")
    activeRangeX := int (field env "activeRangeX"), activeRangeY := int (field env "activeRangeY")
    activeTime := int (field env "activeTime") }
  let rows := arr (field data "frames")
  let initial := field rows[0]! "before"
  let position := vec (field initial "position")
  let some kind := Kind.ofTypeId (int (field initial "type")) | throw (IO.userError "Expected Bird or Blue Jay")
  let slot := nat (field data "npcSlot")
  let mut bird := spawn world kind (position.x.toInt32.toInt + 7) (position.y.toInt32.toInt + 14)
  actorMatches "natural spawn" bird initial
  let mut rng : Rng := ⟨(arr (field data "initialRandom")).map (Int32.ofInt ∘ int), nat (field data "initialCursor")⟩
  let mut birdDraws := 0
  let mut wake := none
  for row in rows do
    let frame := nat (field row "frame")
    let tag := s!"frame {frame}"
    let f := field row "player"
    let player : Player := {
      index := 1, active := flag (field f "active"), position := vec (field f "position")
      width := nat (field f "width"), height := nat (field f "height") }
    actorMatches (tag ++ " before update") bird (field row "before")
    let rolls := field row "rolls"
    let mut draws := 0
    for i in [:8] do
      let observations := arr (field rolls (toString i))
      if i == slot then
        let time := float (field row "time")
        let result := update { world with dayTime := flag (field row "day") } #[player] rng bird time
        check (tag ++ " boundary") result.unsupported none
        let (sample, afterFirst) := rng.next 400
        let (choice, afterChoice) := afterFirst.next 3
        let expected := if sample == 0 && kind == .bird then #[(0, 400, sample), (0, 3, choice)] else #[(0, 400, sample)]
        check (tag ++ " bird RNG calls") expected
          (observations.map fun j => let a := arr j; (nat a[0]!, nat a[1]!, nat a[2]!))
        check (tag ++ " bird RNG state") result.rng (if expected.size == 2 then afterChoice else afterFirst)
        let sound := if sample == 0 then some (if kind == .blueJay then 16 else if choice == 0 then 18 else 14) else none
        check (tag ++ " chirp style") (result.chirp.map (·.style)) sound
        check (tag ++ " nearby slots") (result.nearby.map fun (i, slots) => (i, slots.toBits)) #[(1, bits (field initial "npcSlots"))]
        check (tag ++ " noSpawnCycle") result.noSpawnCycle false
        if bird.ai0 == 0 && result.bird.ai0 == 1 then wake := some frame
        bird := result.bird
        rng := result.rng
        draws := draws + observations.size
        birdDraws := birdDraws + observations.size
      else
        for observation in observations do
          let a := arr observation
          let (value, next) := rng.nextRange (int a[0]!) (int a[1]!)
          check (tag ++ s!" slot {i} RNG value") value (int a[2]!)
          rng := next
          draws := draws + 1
    actorMatches (tag ++ " after update") bird (field row "after")
    check (tag ++ " shared draw order/count") draws (nat (field row "npcDraws"))
    check (tag ++ " shared RNG table") rng.table ((arr (field row "npcRng")).map (Int32.ofInt ∘ int))
    check (tag ++ " shared RNG cursor") rng.inext (nat (field row "npcCursor"))
  IO.println s!"{str (field data "case")}: NPC {kind.typeId} slot {slot}, {rows.size} updates, {birdDraws} bird RNG calls, takeoff {repr wake}, saved terrain {savedTerrain}"

private def replayEdges (worldFile captureFile : String) : IO Unit := do
  let archive ← IO.ofExcept (OriginalWorld.decodeArchive (← IO.FS.readBinFile worldFile))
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile captureFile))
  let world : World := {
    grid := Grid.ofTerrain archive.terrain OriginalTileRules.collision
    worldSurface := archive.terrain.header.surface, rockLayer := archive.terrain.header.rockLayer }
  let time := float (field data "time")
  let rows := arr (field data "rows")
  for row in rows do
    let tag := str (field row "name")
    let overhead := tag.contains "overhead"
    let some kind := Kind.ofTypeId (int (field row "kind")) | throw (IO.userError tag)
    let world := { world with dayTime := flag (field row "day") }
    let player : Player := { index := 1, position := ⟨(float (field row "x")).toFloat32, (float (field row "y")).toFloat32⟩ }
    let bird := spawn world kind 32408 (if overhead then 4640 else 4736)
    let bird := { bird with
      timeLeft := int (field row "timeLeft")
      ai0 := if overhead then 1 else 0, target := if overhead then 1 else 255 }
    let rng := Rng.seed (int (field row "seed"))
    let config : DropTarget := { luck := if tag.contains "bad-luck-" then -1 else 0, isCenx := tag.endsWith "cenx" }
    let result := update world #[player] rng bird time (fun _ => config)
    check (tag ++ " boundary") result.unsupported none
    check (tag ++ " active") result.bird.active (flag (field row "afterActive"))
    check (tag ++ " timeLeft") result.bird.timeLeft (int (field row "afterTimeLeft"))
    let nearby := result.nearby.foldl (fun total (_, slots) => total + slots) (0 : Float32)
    check (tag ++ " nearbyActiveNPCs") nearby.toBits (bits (field row "nearby"))
    check (tag ++ " noSpawnCycle") result.noSpawnCycle (flag (field row "noSpawnCycle"))
    check (tag ++ " overhead projectile") (result.overheadProjectile.map vecBits)
      (if flag (field row "overhead") then some (vecBits ⟨32408, 4633⟩) else none)
    check (tag ++ " localAI[3]") result.bird.dropped (flag (field row "overhead"))
    check (tag ++ " RNG table") result.rng.table ((arr (field row "rng")).map (Int32.ofInt ∘ int))
    let style := if tag == "bird-chirp-18" then some 18 else if tag == "bird-chirp-14" then some 14
      else if tag == "jay-chirp-16" then some 16 else none
    check (tag ++ " chirp style") (result.chirp.map (·.style)) style
    if style.isSome then
      let (pitch, next) := result.rng.nextRange (-70) 26
      let played := update world #[player] rng bird time (fun _ => config) (fun _ => true)
      check (tag ++ " played chirp pitch") (played.chirp.bind (·.pitch))
        (some (OriginalCollision.single pitch * 0.01))
      check (tag ++ " played chirp pitch draw") played.rng next
    let late := update world #[player] rng bird 18000 (fun _ => config)
    check (tag ++ " chirp ends at 18000") (late.chirp.map (·.style)) none
  IO.println s!"{rows.size} isolated native updates matched. Active/screen edges, timeout, spawn-cycle flag, chirp and overhead projectile RNG checked."

def main (args : List String) : IO Unit := do
  match args with
  | ["--edges", world, capture] => replayEdges world capture
  | world :: capture :: flags => replay world capture (flags.contains "--saved-terrain")
  | _ => throw (IO.userError "Expected world and native capture")
