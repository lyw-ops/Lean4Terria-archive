import Lean.Data.Json
import Lean4Terria.OriginalPlayerDeath

open Lean Lean4Terria OriginalPlayerDeath
open OriginalMining (Cell Hit HitCache)
open OriginalWorld (Terrain Header Tile TileRun Sign)

private def field (j : Json) (key : String) := j.getObjValD key
private def int (j : Json) := j.getInt?.toOption.getD 0
private def nat (j : Json) := (int j).toNat
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def str (j : Json) := j.getStr?.toOption.getD ""
private def flag (j : Json) := j.getBool?.toOption.getD false
private def bits (j : Json) : UInt32 :=
  (str j).toList.drop 2 |>.foldl
    (fun n c => n * 16 + (if c.isDigit then c.toNat - 48 else c.toNat - 87).toUInt32) 0
private def cell (j : Json) : Cell := ⟨nat (arr j)[0]!, nat (arr j)[1]!⟩
private def coords (j : Json) : Cell := ⟨nat (field j "x"), nat (field j "y")⟩

private def check [BEq α] [Repr α] (path field : String) (actual expected : α) : IO Unit :=
  unless actual == expected do
    throw (IO.userError s!"{path}: {field}: Lean {repr actual}, original {repr expected}")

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

private def readTile (j : Json) : Tile :=
  let id := if flag (field j "active") then some (nat (field j "type")).toUInt16 else none
  let frame := if id == some 85 then some (int (field j "frameX"), int (field j "frameY")) else none
  let shape := if flag (field j "half") then OriginalWorld.TileShape.halfBlock
    else if nat (field j "slope") > 0 then .slope (nat (field j "slope")).toUInt8
    else .full
  { id, frame, shape, actuated := flag (field j "inActive"), wall := (nat (field j "wall")).toUInt16 }

private def fixtureTerrain (tiles : Array Json) : Terrain :=
  let header : Header := {
    name := "Gravestone mining probe", seed := "42", generatorVersion := 0, id := 0
    width := 4200, height := 1200, gameMode := 0, spawnX := 2057, spawnY := 296
    surface := 310, rockLayer := 400, sectionOffsets := #[] }
  let base : Terrain := {
    header, columns := Array.replicate header.width (#[⟨header.height, {}⟩] : Array TileRun) }
  tiles.foldl (fun terrain tile =>
    let p := coords tile
    (terrain.replaceTile p.x p.y (readTile tile)).getD terrain) base

private def checkSnapshot (path : String) (world : GravestoneMiningWorld)
    (hits : HitCache) (row : Json) (signSlot : Int) : IO Unit := do
  let c {α : Type} [BEq α] [Repr α] := @check α _ _ path
  c "cached hit records" hits.entries ((arr (field row "hit")).map fun hit =>
    (⟨⟨nat (field hit "X"), nat (field hit "Y")⟩, nat (field hit "damage"),
      nat (field hit "timeToLive")⟩ : Hit))
  c "next 55 RNG samples" (samples world.random)
    (nativeSamples ((arr (field row "rng")).map int) (nat (field row "cursor")))
  c "remaining sign" world.signs.size (if signSlot < 0 then 0 else 1)
  c "NPC 316 count" world.activeGhosts (nat (field row "ghosts"))
  let expectedItems := arr (field row "items")
  let items := world.items.filterMap id
  c "drop count" items.size expectedItems.size
  for (drop, expected) in items.zip expectedItems do
    c "drop id, stack" (drop.stack.item.toNat, drop.stack.count)
      (nat (field expected "type"), nat (field expected "stack"))
    let position := arr (field expected "position")
    let velocity := arr (field expected "velocity")
    c "drop position" (drop.position.x.toBits, drop.position.y.toBits) (bits position[0]!, bits position[1]!)
    c "drop velocity" (drop.velocity.x.toBits, drop.velocity.y.toBits) (bits velocity[0]!, bits velocity[1]!)
    c "drop hitbox" (nat (field expected "width"), nat (field expected "height")) (16, 16)
    c "drop age, grab delay" (drop.age, drop.delays.grabDelay)
      (nat (field expected "timeSinceItemSpawned"), nat (field expected "grabDelayTime"))
  for expected in (arr (field row "tiles")) do
    let p := coords expected
    let tile := (world.terrain.tile? p.x p.y).getD default
    let expectedId := (readTile expected).id
    c s!"tile id at {p.x}, {p.y}" tile.id expectedId
    if tile.id == some 85 then
      c s!"tile frames at {p.x}, {p.y}" tile.frame (readTile expected).frame

private def eventCell (event : Array Json) : Cell := ⟨nat event[1]!, nat event[2]!⟩

private def run (saved : OriginalWorld.Archive) (file : String) : IO Unit := do
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile file))
  let path := str (field data "label")
  let c {α : Type} [BEq α] [Repr α] := @check α _ _ path
  let origin := cell (field data "origin")
  let target := cell (field data "target")
  let before := (arr (field data "snapshots"))[0]!
  let rows := (arr (field data "snapshots")).extract 1 (arr (field data "snapshots")).size
  let useSave := (field data "sourceSHA256").getStr?.isOk
  let inscription := str (field data "inscription")
  let initialSigns : Array Sign ← if useSave then IO.ofExcept saved.readSigns
    else pure #[⟨inscription, origin.x, origin.y⟩]
  c "sign loads before mining" (initialSigns.map (·.text)) #[inscription]
  let terrain := if useSave then saved.terrain else fixtureTerrain (arr (field before "tiles"))
  let mut world : GravestoneMiningWorld := {
    terrain := terrain.trackEdits, signs := initialSigns, items := #[]
    random := UnifiedRandom.seed (int (field data "seed")), activeGhosts := nat (field data "ghostCap") }
  let mut hits : HitCache := {}
  let rules : OriginalMining.WorldRules := { surface := terrain.header.surface }
  let calls := (arr (field data "calls")).map fun stack => (arr stack).map str
  let npcDraws := (calls.filter (·.contains "NPC.SpawnOnPlayer")).size
  let ghostSpawn : SpawnGravestoneGhost := fun world _ =>
    { world with
      activeGhosts := world.activeGhosts + 1
      random := (List.range npcDraws).foldl (fun stream _ => stream.nextInt.2) world.random }
  let order := (arr (field data "order")).map arr
  let successful := (order.filter fun event => str event[0]! == "KillTile" && int event[3]! == 0)
  let expectedClears := successful.map eventCell
  let graveFrames := order.extract ((order.findIdx? (fun event => event == successful[0]!)).getD 0 + 1) order.size
  let trigger := (graveFrames.find? (fun event => str event[0]! == "CheckSign")).map eventCell
  c "original exactly one KillSign" (order.filter (fun event => str event[0]! == "KillSign") |>.map eventCell) #[origin]
  checkSnapshot (path ++ " initial") world hits before (int (field data "signBefore"))
  for (row, index) in rows.zipIdx do
    let outcome := if target.y == origin.y + 2
      then hitGravestoneSupport rules world hits target 35 ghostSpawn
      else hitGravestone rules world hits target 35 ghostSpawn
    world := outcome.world
    hits := outcome.hits
    let slot := if index + 1 == rows.size then field data "signAfter" else (arr (field data "signDuring"))[index]!
    checkSnapshot s!"{path} hit {index+1}" world hits row (int slot)
  let cleared := world.terrain.finishEdits.2.map fun (x, y) => (⟨x, y⟩ : Cell)
  c "tile clear order and coordinates" cleared expectedClears
  for expected in (arr (field rows.back! "tiles")) do
    if cleared.contains (coords expected) then
      c "native cleared frame" (int (field expected "frameX"), int (field expected "frameY")) (-1, -1)
  c "single grave removal" world.removals.size 1
  let some removal := world.removals[0]? | throw (IO.userError "Expected a gravestone removal")
  c "sign origin" removal.origin origin
  c "32x32 drop rectangle starts at the framing trigger" (some removal.trigger) trigger
  c "ghost request" world.ghostRequests (if npcDraws == 0 then #[] else #[removal.trigger])
  IO.println s!"{path}: {rows.size} hits, sign cleared, item {removal.item}, {world.ghostRequests.size} ghost requests"

def main (args : List String) : IO Unit := do
  let savedPath :: cases := args | throw (IO.userError "Expected the saved world and native traces")
  let saved ← IO.ofExcept (OriginalWorld.decodeArchive (← IO.FS.readBinFile savedPath))
  for file in cases do run saved file
  IO.println s!"{cases.length} Classic gravestone mining cases matched"
