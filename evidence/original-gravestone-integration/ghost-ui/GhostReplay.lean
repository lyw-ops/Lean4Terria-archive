import Lean.Data.Json
import Lean4Terria.OriginalSession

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

private def makeTerrain (data : Json) : OriginalWorld.Terrain := Id.run do
  let grid := readGrid data
  let box := (arr (field data "box")).map nat
  let header : OriginalWorld.Header := {
    name := "Terraria measured ghost arena", seed := "4", generatorVersion := 0, id := 0
    width := grid.width, height := grid.height, gameMode := 0, spawnX := 2057, spawnY := 296
    surface := 310, rockLayer := 400, sectionOffsets := #[] }
  let mut terrain : OriginalWorld.Terrain := {
    header, columns := Array.replicate header.width #[⟨header.height, {}⟩] }
  for x in [box[0]!:box[2]! + 1] do
    for y in [box[1]!:box[3]! + 1] do
      let tile := grid.tileAt x y
      if tile != ({} : Tile) then
        terrain := (terrain.replaceTile x y tile).getD terrain
  for dx in [:2] do
    for dy in [:2] do
      let x := 2057 + dx
      let y := 294 + dy
      let tile := (terrain.tile? x y).getD default
      terrain := (terrain.replaceTile x y { tile with id := some 85, frame := some (18 * dx, 18 * dy) }).getD terrain
  return terrain

private def run (path : String) : IO Unit := do
  let data ← IO.ofExcept <| Json.parse (← IO.FS.readFile path)
  let p := field data "player"
  let body : Body := {
    position := vec (field p "position"), velocity := vec (field p "velocity")
    width := nat (field p "width"), height := nat (field p "height") }
  let terrain := makeTerrain data
  let trackedNpcRandom := OriginalGreenSlime.Rng.seed 81
  let mut state : OriginalSession.State := {
    terrain, player := { body }, itemRandom := UnifiedRandom.seed 4
    combat := { npcRandom := trackedNpcRandom }
    signs := #[⟨"Native Classic Ghost spawn", 2057, 294⟩] }
  for i in [:3] do
    let (updated, drop) := ({ state with itemUse := {} } : OriginalSession.State).useCopperPick true (some ⟨2057, 294⟩)
    check path s!"pick {i+1} drop" drop (if i == 2 then some 321 else none)
    state := updated
  check path "sign removed" state.signs.size 0
  check path "ghost count" state.combat.ghosts.size 1
  let some ghost := state.combat.ghosts[0]? | throw (IO.userError "No spawned Ghost")
  let npc := field data "npc"
  check path "spawn position" (vecBits ghost.position) (vecBits (vec (field npc "position")))
  check path "spawn slot" (state.combat.actors[ghost.slot]?.bind OriginalCombat.Actor.ghost?).isSome true
  check path "slot number and local player" (ghost.slot, ghost.target) (nat (field npc "whoAmI"), 0)
  check path "slot protection" state.combat.protectedSlots[ghost.slot]! (nat (field npc "protection"))
  check path "spawn timeLeft" ghost.timeLeft (nat (field npc "timeLeft"))
  check path "player RNG after ghost spawn" (samples state.itemRandom)
    (nativeSamples ((arr (field data "finalRng")).map int) (nat (field data "cursor")))
  let grid := Grid.ofTerrain state.terrain OriginalTileRules.collision
  let world : OriginalGreenSlime.World := {
    grid, dayTime := true, worldSurface := terrain.header.surface,
    rockLayer := terrain.header.rockLayer, frameHeight := 26 }
  let mut combat := state.combat
  let frames := arr (field data "frames")
  let deadAt := nat (field data "deadAt")
  for (frame, index) in frames.zipIdx do
    let c {α : Type} [BEq α] [Repr α] := @check α _ _ s!"native NPC update {index+1}"
    let dead := deadAt != 0 && index + 1 ≥ deadAt
    combat := (combat.advance world body dead 0 {}).1
    let some ghost := combat.ghosts[0]? | throw (IO.userError "Missing Ghost slot")
    c "position" (vecBits ghost.position) (vecBits (vec (field frame "position")))
    c "velocity" (vecBits ghost.velocity) (vecBits (vec (field frame "velocity")))
    c "direction" (ghost.direction, ghost.directionY) (int (field frame "direction"), int (field frame "directionY"))
    c "AI state" (ghost.ai.map Float32.toBits) ((arr (field frame "ai")).map bits)
    c "fade alpha" ghost.alpha (nat (field frame "alpha"))
    c "fade AI" (ghost.localAI.map Float32.toBits) ((arr (field frame "localAI")).map bits)
    c "life and active flag" (ghost.life, ghost.active) (nat (field frame "life"), flag (field frame "active"))
    c "lifetime" ghost.timeLeft (nat (field frame "timeLeft"))
    c "slot protection" combat.protectedSlots[ghost.slot]! (nat (field frame "protection"))
    c "facing and rotation" (ghost.spriteDirection, ghost.rotation.toBits)
      (int (field frame "spriteDirection"), bits (field frame "rotation"))
    let row := nat (arr (field frame "frame"))[1]!
    c "source rectangle" ghost.textureFrame (0, 56 * row, 40, 56)
  let aiRandom := field data "aiRandom"
  check path "NPC phase RNG" (nativeSamples (combat.npcRandom.table.map Int32.toInt) combat.npcRandom.inext)
    (nativeSamples ((arr (field aiRandom "final")).map int) (nat (field aiRandom "draws")))
  IO.println s!"Production Copper Pickaxe removed tile 85/its sign and dropped item 321, spawned Ghost in slot 1, next 55 player RNG samples and {frames.size} NPC updates match native."

private def replayCap (fixture : String) (path : String) : IO Unit := do
  let data ← IO.ofExcept <| Json.parse (← IO.FS.readFile fixture)
  let target := field data "player"
  let body : Body := { position := vec (field target "position"), velocity := vec (field target "velocity") }
  let trace ← IO.ofExcept <| Json.parse (← IO.FS.readFile path)
  let cap := nat (field trace "ghostCap")
  let mut combat : OriginalCombat.State := {}
  for index in [:cap] do
    let ghost : Ghost := { slot := index, target := 0, position := ⟨0, 0⟩ }
    combat := combat.setActor index (.tombstoneGhost ghost)
  let mut state : OriginalSession.State := {
    terrain := makeTerrain data, player := { body }, combat,
    itemRandom := UnifiedRandom.seed (int (field trace "seed")),
    signs := #[⟨"Native Classic Ghost cap", 2057, 294⟩] }
  let rows := (arr (field trace "snapshots")).extract 1 4
  for (row, i) in rows.zipIdx do
    state := (({ state with itemUse := {} } : OriginalSession.State).useCopperPick true (some ⟨2057, 294⟩)).1
    check path s!"pick {i+1} ghost count" state.combat.ghosts.size (nat (field row "ghosts"))
    check path s!"pick {i+1} player RNG" (samples state.itemRandom)
      (nativeSamples ((arr (field row "rng")).map int) (nat (field row "cursor")))
  unless cap == 2 || state.combat.actors[max cap 1]?.any (fun a => a.ghost?.any (·.active)) do
    throw (IO.userError s!"Expected spawn in slot {max cap 1}")
  let extra : OriginalGreenSlime.World := { grid := readGrid data, worldSurface := 310, rockLayer := 400 }
  let withSlime := state.combat.addSlime extra 10000 4000
  let addedSlot := if cap == 0 then 0 else max cap 2
  check path "green slime reuses the first vacant shared slot"
    (withSlime.actors[addedSlot]?.bind OriginalCombat.Actor.slime?).isSome true
  IO.println s!"Production Ghost cap {cap} matches native count and next 55 player RNG samples on each pick."

def main (args : List String) : IO Unit := do
  let some baseline := args.head? | throw (IO.userError "Expected the living baseline")
  for path in args do
    if path.contains "cap" then replayCap baseline path else run path
