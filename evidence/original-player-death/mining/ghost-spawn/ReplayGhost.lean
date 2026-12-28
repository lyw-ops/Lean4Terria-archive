import Lean.Data.Json
import Lean4Terria.OriginalGhostSpawn
import Lean4Terria.OriginalTileRules

open Lean Lean4Terria OriginalGhostSpawn
open OriginalCollision (Grid Vector)
open OriginalPlayerCollision (Body)
open OriginalWorld (Tile)

private def field (j : Json) (key : String) := j.getObjValD key
private def int (j : Json) := j.getInt?.toOption.getD 0
private def nat (j : Json) := (int j).toNat
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def str (j : Json) := j.getStr?.toOption.getD ""
private def flag (j : Json) := j.getBool?.toOption.getD false
private def bits (j : Json) : UInt32 :=
  (str j).toList.drop 2 |>.foldl
    (fun n c => n * 16 + (if c.isDigit then c.toNat - 48 else c.toNat - 87).toUInt32) 0
private def vec (j : Json) : Vector :=
  let contents := arr j
  ⟨Float32.ofBits (bits contents[0]!), Float32.ofBits (bits contents[1]!)⟩
private def vecBits (v : Vector) := (v.x.toBits, v.y.toBits)

private def check [BEq α] [Repr α] (path field : String) (actual expected : α) : IO Unit :=
  unless actual == expected do
    throw (IO.userError s!"{path}: {field}: Lean {repr actual}, native {repr expected}")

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
  let mut stream := random
  let mut values := #[]
  for _ in [:55] do
    let (value, next) := stream.nextInt
    stream := next
    values := values.push value
  return values

private def readGrid (data : Json) : Grid :=
  let box := (arr (field data "box")).map nat
  let width := box[2]! - box[0]! + 1
  let height := box[3]! - box[1]! + 1
  let native := (arr (field data "grid")).map fun row =>
    let row := arr row
    let id := if int row[0]! < 0 then none else some (nat row[0]!).toUInt16
    let amount := if let some amount := row[3]? then nat amount else if flag row[2]! then 255 else 0
    let liquid := if amount == 0 then none
      else some ⟨if flag row[2]! then OriginalWorld.LiquidKind.lava else .water, amount.toUInt8⟩
    ({ id, wall := (nat row[1]!).toUInt16, liquid } : Tile)
  { width := 4200, height := 1200, rules := OriginalTileRules.collision
    tileAt := fun x y =>
      if x < box[0]! || y < box[1]! || x - box[0]! ≥ width || y - box[1]! ≥ height then {}
      else native[(x - box[0]!) * height + (y - box[1]!)]! }

private def readAction (row : Json) : Action :=
  let row := arr row
  match str row[0]! with
  | "draw" => .draw (int row[1]!) (int row[2]!) (int row[3]!)
  | "space" => .space (int row[1]!) (int row[2]!)
  | "screen" => .screen (int row[1]!) (int row[2]!)
  | _ => .spawn (int row[1]!) (int row[2]!) (nat row[3]!).toUInt16 (nat row[4]!)

private def replay (path : String) : IO Nat := do
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let c {α : Type} [BEq α] [Repr α] := @check α _ _ path
  let p := field data "player"
  let body : Body := {
    position := vec (field p "position")
    velocity := vec (field p "velocity")
    width := nat (field p "width")
    height := nat (field p "height") }
  let player : Player := { slot := 1, body, scope := flag (field data "scope"), heldItem := 3509 }
  let slots := arr (field data "before")
  let walls := (arr (field data "houseWall")).map nat
  let world : World := {
    grid := readGrid data
    houseWall := fun wall => walls.contains wall.toNat
    players := #[player]
    npcSlot := fun i =>
      if let some s := slots[i]? then { active := flag (field s "active"), protection := nat (field s "protection") }
      else {} }
  let random := UnifiedRandom.seed (int (field data "seed"))
  c "initial 55 samples" (samples random) (nativeSamples ((arr (field data "originalRng")).map int) 0)
  let startSkip := nat (field data "startSkip")
  let random := (List.range startSkip).foldl (fun rng _ => rng.nextInt.2) random
  let result := spawnOnPlayer world player random
  let nativeActions := (arr (field data "actions")).map readAction
  c "action count" result.actions.size nativeActions.size
  for ((our, native), index) in (result.actions.zip nativeActions).zipIdx do
    c s!"action {index + 1}" our native
  let draws := result.actions.countP fun a => match a with | .draw .. => true | _ => false
  c "sample count" (draws + startSkip) (nat (field data "draws"))
  c "final 55 samples" (samples result.random)
    (nativeSamples ((arr (field data "finalRng")).map int) (nat (field data "cursor")))
  let some ghost := result.ghost | throw (IO.userError s!"{path}: expected a ghost")
  let native := field data "npc"
  c "spawned slot" ghost.slot (nat (field native "whoAmI"))
  c "type and net ID" (ghost.npcType.toNat, ghost.npcType.toNat) (nat (field native "type"), nat (field native "netID"))
  c "target" ghost.target (nat (field native "target"))
  c "position" (vecBits ghost.position) (vecBits (vec (field native "position")))
  c "velocity" (vecBits ghost.velocity) (vecBits (vec (field native "velocity")))
  c "dimensions" (ghost.width, ghost.height) (nat (field native "width"), nat (field native "height"))
  c "health" (ghost.life, ghost.lifeMax) (nat (field native "life"), nat (field native "lifeMax"))
  c "combat" (ghost.damage, ghost.defense, ghost.knockbackResist.toBits)
    (nat (field native "damage"), nat (field native "defense"), bits (field native "knockBackResist"))
  c "lifetime and protection" (ghost.timeLeft, ghost.slotProtection)
    (nat (field native "timeLeft"), nat (field native "protection"))
  c "draw fields" (ghost.direction, ghost.directionY, ghost.spriteDirection, ghost.alpha, ghost.scale.toBits,
      ghost.rotation.toBits, ghost.gfxOffY.toBits)
    (int (field native "direction"), int (field native "directionY"),
      int (field native "spriteDirection"), nat (field native "alpha"),
      bits (field native "scale"), bits (field native "rotation"), bits (field native "gfxOffY"))
  c "update flags" (ghost.active, ghost.noGravity, ghost.noTileCollide, ghost.wet)
    (flag (field native "active"), flag (field native "noGravity"), flag (field native "noTileCollide"), flag (field native "wet"))
  c "AI style" ghost.aiStyle (nat (field native "aiStyle"))
  c "AI state" (ghost.ai.map Float32.toBits) ((arr (field native "ai")).map bits)
  c "localAI state" (ghost.localAI.map Float32.toBits) ((arr (field native "localAI")).map bits)
  let frames := arr (field data "frames")
  if !frames.isEmpty then
    c "sprite rows" (nat (field data "frameCount")) 4
    let aiRandom := field data "aiRandom"
    c "NPC-stage draws in this pursuit" ((field aiRandom "draws").getInt?.toOption) (some 0)
    c "NPC-stage random stream" ((arr (field aiRandom "final")).map int)
      ((arr (field aiRandom "initial")).map int)
    let mut advancing := ghost
    for (frame, index) in frames.zipIdx do
      let tag := s!"NPC update {index+1}"
      advancing := advancing.advancePursuit world.grid body
      c (tag ++ " position") (vecBits advancing.position) (vecBits (vec (field frame "position")))
      c (tag ++ " velocity") (vecBits advancing.velocity) (vecBits (vec (field frame "velocity")))
      c (tag ++ " direction") (advancing.direction, advancing.directionY)
        (int (field frame "direction"), int (field frame "directionY"))
      c (tag ++ " AI") (advancing.ai.map Float32.toBits) ((arr (field frame "ai")).map bits)
      c (tag ++ " sprite facing") advancing.spriteDirection (int (field frame "spriteDirection"))
      c (tag ++ " rotation") advancing.rotation.toBits (bits (field frame "rotation"))
      let frameIndex := nat (arr (field frame "frame"))[1]!
      c (tag ++ " frame index and XNB rectangle") (advancing.frameIndex, advancing.textureFrame)
        (frameIndex, (0, 56 * frameIndex, 40, 56))
    IO.println s!"{frames.size} native NPC pursuit updates and XNB source rows matched"
  IO.println s!"{str (field data "case")}: {draws} draws, native slot {ghost.slot}, type {ghost.npcType}"
  return draws

def main (args : List String) : IO Unit := do
  let mut draws := 0
  for path in args do
    draws := draws + (← replay path)
  IO.println s!"{args.length} ghost spawn traces, {draws} native range draws matched"
