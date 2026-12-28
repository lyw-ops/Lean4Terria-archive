import Lean.Data.Json
import Lean4Terria.OriginalForestGuide
import Lean4Terria.OriginalTileRules

open Lean Lean4Terria OriginalForestGuide
open OriginalCollision (Grid Vector)
open OriginalWorld (Tile)

private def field (j : Json) (key : String) := j.getObjValD key
private def int (j : Json) := j.getInt?.toOption.getD 0
private def nat (j : Json) := (int j).toNat
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def str (j : Json) := j.getStr?.toOption.getD ""
private def flag (j : Json) := j.getBool?.toOption.getD false
private def bits (j : Json) : UInt32 := (nat j).toUInt32
private def vec (j : Json) : Vector :=
  let v := arr j
  ⟨Float32.ofBits (bits v[0]!), Float32.ofBits (bits v[1]!)⟩
private def vecBits (v : Vector) := (v.x.toBits, v.y.toBits)

private def check [BEq α] [Repr α] (path : String) (actual expected : α) : IO Unit :=
  unless actual == expected do
    throw (IO.userError s!"{path}: Lean {repr actual}, native {repr expected}")

private def nativeSamples (table : Array Int) (index : Nat) : Array Int := Id.run do
  let mut table := table
  let mut samples := #[]
  for i in [:55] do
    let x := (index + i) % 55 + 1
    let y := (x + 20) % 55 + 1
    let sample := table[x]! - table[y]!
    let sample := if sample == 2147483647 then sample - 1
      else if sample < 0 then sample + 2147483647 else sample
    table := table.set! x sample
    samples := samples.push sample
  return samples

private def samples (random : UnifiedRandom) : Array Int := Id.run do
  let mut random := random
  let mut values := #[]
  for _ in [:55] do
    let (value, next) := random.nextInt
    random := next
    values := values.push value
  return values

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

private def residentMatch (tag : String) (slot : Nat) (n : Resident) (r : Json) : IO Unit := do
  let f := field r
  check (tag ++ " slot") slot (nat (f "whoAmI"))
  check (tag ++ " type/netID") (n.kind.typeId, n.kind.typeId) (int (f "type"), int (f "netID"))
  check (tag ++ " active/town/friendly") (n.active, true, true)
    (flag (f "active"), flag (f "townNPC"), flag (f "friendly"))
  check (tag ++ " home") (n.homeTile, n.homeless, n.homelessDespawn)
    ((int (f "homeTileX"), int (f "homeTileY")), flag (f "homeless"), flag (f "homelessDespawn"))
  check (tag ++ " target and directions") (n.target, n.direction, n.directionY, n.spriteDirection)
    (int (f "target"), int (f "direction"), int (f "directionY"), int (f "spriteDirection"))
  check (tag ++ " position") (vecBits n.position) (vecBits (vec (f "position")))
  check (tag ++ " velocity") (vecBits n.velocity) (vecBits (vec (f "velocity")))
  check (tag ++ " oldPosition") (vecBits n.oldPosition) (vecBits (vec (f "oldPosition")))
  check (tag ++ " oldVelocity") (vecBits n.oldVelocity) (vecBits (vec (f "oldVelocity")))
  check (tag ++ " body") (n.width, n.height, n.life, n.lifeMax, n.defense, n.damage, n.timeLeft, n.npcSlots.toBits)
    (nat (f "width"), nat (f "height"), int (f "life"), int (f "lifeMax"), int (f "defense"),
      int (f "damage"), int (f "timeLeft"), bits (f "npcSlots"))
  check (tag ++ " collision") (n.collideX, n.collideY, n.wet, n.stairFall)
    (flag (f "collideX"), flag (f "collideY"), flag (f "wet"), flag (f "stairFall"))
  check (tag ++ " ledges") (n.gfxOffY.toBits, n.stepSpeed.toBits)
    (bits (f "gfxOffY"), bits (f "stepSpeed"))
  let frame := nat (f "frameY")
  check (tag ++ " XNB source rectangle") n.textureFrame (0, frame * 56, 40, 56)
  check (tag ++ " animation timer") n.frameCounter.toBits (nat (f "frameCounter")).toUInt64
  let ai := (if n.walking then 1 else 0 : Float32)
  check (tag ++ " AI style/state") (7, #[ai.toBits, n.timer.toBits, 0, 0])
    (int (f "aiStyle"), (arr (f "ai")).map bits)
  let stuck := OriginalCollision.single n.stuckTimer
  check (tag ++ " localAI") (#[0, 0, stuck.toBits, n.turnTimer.toBits] : Array UInt32)
    ((arr (f "localAI")).map bits)

private def readPlayer (p : Json) : Player :=
  { position := vec (field p "position"), width := nat (field p "width"),
    height := nat (field p "height"), active := flag (field p "active") }

private def playerCenter (p : Player) : Vector :=
  let px := OriginalCollision.single
  p.position + ⟨px (p.width / 2 : Nat), px (p.height / 2 : Nat)⟩

private def readRolls (row : Json) (slot : Nat) : Array Roll :=
  (arr (field (field row "rolls") (toString slot))).map fun roll =>
    let r := arr roll
    ⟨int r[0]!, int r[1]!, int r[2]!⟩

private def replay (worldFile captureFile : String) (savedTerrain : Bool) : IO Unit := do
  let archive ← IO.ofExcept (OriginalWorld.decodeArchive (← IO.FS.readBinFile worldFile))
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile captureFile))
  let records ← IO.ofExcept archive.readNpcs
  let slots ← IO.ofExcept (load archive)
  check "saved town slots with no persistent NPCs" (slots.size, records.persistent.size) (2, 0)
  let residents := slots.filterMap id
  check "known residents" residents.size 2
  for (n, slot) in residents.zipIdx do
    let r := (arr (field data "load"))[slot]!
    residentMatch "load" slot n r
    let counts := (arr (field (field data "animation") (toString n.kind.typeId))).map nat
    check "native total and extra frames" #[n.kind.frameCount, n.kind.extraFrameCount] counts
    check "saved name and variation" (n.name, n.variation) (str (field r "name"), int (field r "townNpcVariationIndex"))
  let grid := if savedTerrain then Grid.ofTerrain archive.terrain OriginalTileRules.collision
    else probeGrid archive.terrain data
  let world : World := { grid, dungeon := residents[0]!.homeTile, players := #[] }
  let pre := readPlayer (field data "preSpawn")
  let player := readPlayer (field data "player")
  check "towns before spawn" (townCount (playerCenter pre) residents) 0
  let mut towns := townCount (playerCenter player) residents
  check "towns after initial scan" towns (nat (field data "initialTown"))
  let seed := OriginalWorld.numericSeed archive.terrain.header.seed
  let mut random := UnifiedRandom.seed seed
  check "initial NPC RNG" (samples random) (nativeSamples ((arr (field data "npcInitial")).map int) 0)
  let mut residents := residents
  let mut draws := #[0, 0]
  let mut hostDraws := 0
  let mut actualSpawns : Array (Nat × Nat × Int) := #[]
  let frames := arr (field data "frames")
  for (row, index) in frames.zipIdx do
    let frame := index + 1
    let p := readPlayer (field row "player")
    let world := { world with players := #[p] }
    let mut frameDraws := 0
    check s!"frame {frame} previous scene scan" (toString towns) (str (field (field row "player") "town"))
    for (body, slot) in residents.zipIdx do
      let tag := s!"frame {frame} slot {slot}"
      let pre := (arr (field row "S"))[slot]!
      check (tag ++ " spawn-phase slot") (body.active, body.kind.typeId, vecBits body.position)
        (flag (field pre "active"), int (field pre "netID"), vecBits (vec (field pre "position")))
      let result ← match step world random body with
        | .ok result => pure result
        | .error gap => throw (IO.userError s!"{tag} boundary {repr gap}, state {repr body}")
      let r := (arr (field row "residents"))[slot]!
      try
        residentMatch tag slot result.resident r
        check (tag ++ " RNG draws") result.rolls (readRolls row slot)
      catch e =>
        IO.eprintln s!"Previous state at {tag}: {repr body}"
        IO.eprintln s!"Result at {tag}: {repr result.resident}"
        throw e
      residents := residents.set! slot result.resident
      random := result.random
      draws := draws.set! slot (draws[slot]! + result.rolls.size)
      frameDraws := frameDraws + result.rolls.size
    -- Other actor behavior is covered independently. Consume its captured call
    -- arguments through the same generator without replacing the random state.
    for slot in [2:6] do
      for roll in readRolls row slot do
        let (value, updated) := random.next roll.lower roll.upper
        check s!"frame {frame} observed slot {slot} roll" value roll.value
        random := updated
        hostDraws := hostDraws + 1
        frameDraws := frameDraws + 1
    let rng := field row "npc"
    check s!"frame {frame} NPC draw count" frameDraws (nat (field rng "draws"))
    check s!"frame {frame} NPC RNG next 55" (samples random)
      (nativeSamples ((arr (field rng "rng")).map int) (nat (field rng "index")))
    towns := townCount (playerCenter p) residents
    check s!"frame {frame} town scan" towns (nat (field row "townAfterScan"))
    for spawn in arr (field row "spawns") do
      let r := arr spawn
      actualSpawns := actualSpawns.push (frame, nat r[0]!, int r[1]!)
    if (frame == 1 || frame == 17 || frame == 50 || frame == 148 || frame == 251 || frame == 401 ||
      frame == frames.size) then
      IO.println s!"Frame {frame}: town count {towns}, resident rolls {draws}, next 55 samples matched"
  check "opening native spawns" actualSpawns #[(148, 2, 46), (534, 3, -3)]
  IO.println s!"Seed {seed}: {frames.size} continuous frames, {frames.size * 2} resident updates, {draws[0]! + draws[1]!} resident draws matched"
  IO.println s!"Other NPCs used {hostDraws} captured bounds. NPC next-55 samples matched every frame."
  let terrain := if savedTerrain then "saved terrain" else "loaded native terrain"
  IO.println s!"Terrain: {terrain}. Town count, slot order and Float32 state matched throughout."

def main (args : List String) : IO Unit := do
  match args with
  | world :: capture :: rest => replay world capture (rest.contains "--saved-terrain")
  | _ => throw (IO.userError "Expected world and native capture")
