import Lean.Data.Json
import Lean4Terria.OriginalSession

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

private def run (saved : OriginalWorld.Archive) (file : String) : IO Bool := do
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile file))
  let path := str (field data "label")
  let c {α : Type} [BEq α] [Repr α] := @check α _ _ path
  let origin := cell (field data "origin")
  let target := cell (field data "target")
  let before := (arr (field data "snapshots"))[0]!
  let rows := (arr (field data "snapshots")).extract 1 (arr (field data "snapshots")).size
  if rows.any (fun frame => nat (field frame "ghosts") > 0) then return false
  let useSave := (field data "sourceSHA256").getStr?.isOk
  let inscription := str (field data "inscription")
  let signs : Array Sign ← if useSave then IO.ofExcept saved.readSigns
    else pure #[⟨inscription, origin.x, origin.y⟩]
  let terrain := if useSave then saved.terrain else fixtureTerrain (arr (field before "tiles"))
  let single := OriginalCollision.single
  let body : OriginalPlayerCollision.Body := {
    position := ⟨single (target.x * 16 : Nat), single (target.y * 16 - 32 : Nat)⟩, velocity := ⟨0, 0⟩ }
  let mut state : OriginalSession.State := {
    terrain, signs, player := { body }, itemRandom := UnifiedRandom.seed (int (field data "seed")) }
  for (row, index) in rows.zipIdx do
    let (next, drop) := ({ state with itemUse := {} } : OriginalSession.State).useCopperPick true (some target)
    state := next
    let final := index + 1 == rows.size
    c "regular ItemCheck tool delay" state.itemUse.itemTime 15
    c "sign table change" state.signsChanged final
    c "a break happened" drop.isSome final
    let slot := if final then field data "signAfter" else (arr (field data "signDuring"))[index]!
    let snapshot : GravestoneMiningWorld := {
      terrain := state.terrain, items := state.worldItems, signs := state.signs, random := state.itemRandom }
    checkSnapshot s!"{path} hit {index + 1}" snapshot state.miningHits row (int slot)
  IO.println s!"{path}: production Copper Pickaxe, {rows.size} hits"
  return true

def main (args : List String) : IO Unit := do
  let savedPath :: cases := args | throw (IO.userError "Expected the saved world and native traces")
  let saved ← IO.ofExcept (OriginalWorld.decodeArchive (← IO.FS.readBinFile savedPath))
  let mut count := 0
  for file in cases do
    if ← run saved file then count := count + 1
  IO.println s!"{count} ordinary and saved gravestone / support cases through production Copper Pickaxe."
