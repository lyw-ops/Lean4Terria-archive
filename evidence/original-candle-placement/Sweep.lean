import Lean.Data.Json
import Lean4Terria.OriginalCandlePlacement

/-! Replays the declared cases of `sweep.py` and the tables of `facts.py` with `OriginalCandlePlacement`.

The terrain is decoded from the private world copy the original loaded; the arena and each case's
cells are the declared fixture (never an original output). Each case then only compares:
* preview: `cellAccepts` and `tableAnchor` against `TileObject.objectPreview[0, 0]` and `[0, 1]`;
* place: `advance` against the `PlaceThing_Tiles_PlaceIt` / `KillTile` / sound counters, the item
  time, `Main.blockMouse`, the random cursor and the six cells around the target. -/

open Lean Lean4Terria
open OriginalCollision (Vector)
open OriginalWorld (Terrain Tile)

private def arr (j : Json) : Array Json := j.getArr?.toOption.getD #[]
private def int (j : Json) : Int := j.getInt?.toOption.getD 0
private def nat (j : Json) : Nat := (int j).toNat
private def flag (j : Json) : Bool := j.getBool?.toOption.getD (int j != 0)
private def field (j : Json) (name : String) : Json := j.getObjValD name
private def str (j : Json) : String := j.getStr?.toOption.getD ""
private def has (j : Json) (name : String) : Bool := field j name != Json.null

private def check [BEq α] [Repr α] (label : String) (actual expected : α) : IO Unit := do
  unless actual == expected do
    throw (IO.userError s!"MISMATCH {label}: Lean {repr actual}, original {repr expected}")

/-- The declared fixture cell. A typed cell is a fresh tile (SETTILE); `type: null` only clears
`active` on the tile the world holds there. -/
private def tileOf (base : Tile) (j : Json) : Tile := Id.run do
  let mut tile := base
  if (j.getObjVal? "type").isOk then
    let cleared := OriginalMining.clearGround base
    -- SETTILE replaces the cell by a fresh Tile (no wall, liquid, wire or paint) before writing these fields.
    tile := if field j "type" == Json.null then cleared else
      { (default : OriginalWorld.Tile) with
        id := some (nat (field j "type")).toUInt16
        frame := some (int (field j "frameX"), int (field j "frameY"))
        shape := if flag (field j "half") then .halfBlock
          else if nat (field j "slope") != 0 then .slope (nat (field j "slope")).toUInt8 else .full
        actuated := flag (field j "inActive") }
  if has j "wall" then tile := { tile with wall := (nat (field j "wall")).toUInt16 }
  if has j "liquid" then
    let amount := (nat (field j "liquid")).toUInt8
    let kind : OriginalWorld.LiquidKind := match nat (field j "liquidType") with
      | 1 => .lava | 2 => .honey | 3 => .shimmer | _ => .water
    tile := { tile with liquid := if amount == 0 && nat (field j "liquidType") == 0 then none else some { kind, amount } }
  return tile

private def apply (terrain : Terrain) (edits : Array Json) : Terrain :=
  edits.foldl (init := terrain) fun terrain j =>
    let x := nat (field j "x")
    let y := nat (field j "y")
    match terrain.tile? x y with
    | some base => (terrain.replaceTile x y (tileOf base j)).getD terrain
    | none => terrain

private def shapeCode (tile : Tile) : Nat × Nat :=
  match tile.shape with
  | .full => (0, 0)
  | .halfBlock => (1, 0)
  | .slope id => (0, id.toNat)

private def trueSet (facts : Json) (name : String) : Array Nat := (arr (field (field facts name) "true")).map nat

/-- The hand-written tables against the runtime's arrays, all 754 ids. -/
private def checkFacts (facts : Json) : IO Nat := do
  let ids := Array.range 754
  let table (name : String) (predicate : UInt16 → Bool) : IO Unit :=
    check s!"table {name}" (ids.filter fun id => predicate id.toUInt16) (trueSet facts name)
  table "Main.tileTable" OriginalTileRules.isTable
  table "Main.tileSolid" fun id => (OriginalTileRules.collision id).solid
  table "Main.tileSolidTop" fun id => (OriginalTileRules.collision id).solidTop
  table "Sets.Platforms" fun id => (OriginalTileRules.collision id).platform
  table "Main.tileCut" OriginalTileRules.isCuttable
  let cut := trueSet facts "Main.tileCut"
  let breakable := trueSet facts "Sets.BreakableWhenPlacing"
  check "TileObject.CanPlace occupant rule from tileCut and BreakableWhenPlacing"
    (ids.filter fun id => OriginalTileRules.breakableInObjectPlacement id.toUInt16)
    (ids.filter fun id => (cut.contains id && id != 484 && id != 654) || breakable.contains id)
  check "Player.PlaceThing_IsReplaceableBlock from tileCut and BreakableWhenPlacing"
    (ids.filter fun id => OriginalCandlePlacement.replaceableTarget id.toUInt16)
    (ids.filter fun id => (cut.contains id && id != 484 && id != 711) || (373 ≤ id && id ≤ 375) || id == 461 ||
      id == 709 || breakable.contains id)
  for (item, tile) in [(148, 49), (3117, 372), (5322, 646)] do
    let get (name : String) : Json := field facts s!"item{item}.{name}"
    check s!"item {item} createTile" (OriginalCandlePlacement.tileForItem (UInt16.ofNat item)) (some (UInt16.ofNat (nat (get "createTile"))))
    check s!"item {item} createTile value" (nat (get "createTile")) tile
    check s!"item {item} useAnimation/useTime" (OriginalCandlePlacement.useAnimation, OriginalCandlePlacement.useTime)
      (nat (get "useAnimation"), nat (get "useTime"))
    check s!"item {item} useStyle/autoReuse/consumable/placeStyle/tileBoost"
      (1, true, true, 0, 0) (nat (get "useStyle"), flag (get "autoReuse"), flag (get "consumable"), nat (get "placeStyle"), nat (get "tileBoost"))
    check s!"tileFrameImportant[{tile}]" true ((trueSet facts "Main.tileFrameImportant").contains tile)
  check "Player.tileRangeX/Y, blockRange" (5, 3, 0)
    (nat (field facts "Player.tileRangeX"), nat (field facts "Player.tileRangeY"), nat (field facts "player.blockRange"))
  check "tileSpeed bits" (1 : Float32).toBits (nat (field facts "player.tileSpeed")).toUInt32
  return 7 * 754 + 3 * 5 + 2

def main (args : List String) : IO Unit := do
  let (worldPath, sweepPath, factsPath) ← match args with
    | [w, s, f] => pure (w, s, f)
    | _ => throw (IO.userError "expected: world file, sweep.json, facts.json")
  let facts ← IO.ofExcept (Json.parse (← IO.FS.readFile factsPath))
  let factChecks ← checkFacts facts
  let archive ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile worldPath)).mapError IO.userError)
  let sweep ← IO.ofExcept (Json.parse (← IO.FS.readFile sweepPath))
  -- Declared arena: every cell cleared to air.
  let arena := (arr (field sweep "arena")).map nat
  let mut terrain := archive.terrain
  for x in [arena[0]!:arena[2]! + 1] do
    for y in [arena[1]!:arena[3]! + 1] do
      if let some tile := terrain.tile? x y then
        terrain := (terrain.replaceTile x y (OriginalMining.clearGround tile)).getD terrain
  -- The arena as the original held it after the same clearing (walls and liquids as loaded).
  for cell in arr (field sweep "arenaCells") do
    let c := (arr cell).map int
    let tile := (terrain.tile? c[0]!.toNat c[1]!.toNat).getD default
    check s!"arena ({c[0]!}, {c[1]!}) active/wall/liquid" (tile.id.isSome, tile.wall.toNat, (tile.liquid.map (·.amount.toNat)).getD 0)
      (c[3]! != 0, c[9]!.toNat, c[10]!.toNat)
  let mut previews := 0
  let mut places := 0
  let mut placed := 0
  let mut cut := 0
  let mut removed := 0
  let mut rejected := 0
  let mut index := 0
  for row in arr (field sweep "rows") do
    let tag := s!"case {index} [{str (field row "note")}]"
    index := index + 1
    let cellJ := arr (field row "cell")
    let cell : OriginalMining.Cell := ⟨nat cellJ[0]!, nat cellJ[1]!⟩
    let fixture := apply terrain (arr (field row "edits"))
    let grid := OriginalCollision.Grid.ofTerrain fixture OriginalTileRules.collision
    let native := field row "native"
    let item := (nat (field row "item")).toUInt16
    if str (field row "kind") == "preview" then
      check (tag ++ " preview active") true (flag (field native "active"))
      check (tag ++ " object cell valid") (OriginalCandlePlacement.cellAccepts (grid.tileAt cell.x cell.y)) (int (field native "cell") == 1)
      check (tag ++ " bottom anchor valid") (OriginalCandlePlacement.tableAnchor (grid.tileAt cell.x (cell.y + 1))) (int (field native "anchor") == 1)
      check (tag ++ " CanPlace") (OriginalCandlePlacement.canPlace grid cell)
        (int (field native "cell") == 1 && int (field native "anchor") == 1)
      previews := previews + 1
    else
      let bodyJ := arr (field row "body")
      let body : OriginalPlayerCollision.Body :=
        { position := ⟨Float32.ofBits (nat bodyJ[0]!).toUInt32, Float32.ofBits (nat bodyJ[1]!).toUInt32⟩, velocity := ⟨0, 0⟩ }
      let stack := OriginalItems.Stack.ofItem item (nat (field row "stack"))
      -- The slice enters PlaceThing_Tiles with itemAnimation 14/15 and itemTime 0: one decrement after 15.
      let result := OriginalCandlePlacement.advance fixture body { itemAnimation := 15, itemAnimationMax := 15 } stack true (some cell)
      let placeIt := nat (field native "PlaceIt")
      let kills := nat (field native "KillTile")
      let drew := int (field native "cursorBefore") != int (field native "cursorAfter")
      check (tag ++ " Main.blockMouse") result.blockMouse (flag (field native "blockMouse"))
      match result.boundary, result.placed with
      | some why, _ =>
        -- Not reproduced: the original placed and also killed a tile.
        check (tag ++ s!" boundary ({why}): PlaceIt ran and KillTile ran") (placeIt, decide (kills ≥ 1)) (1, true)
        let occupied := (grid.tileAt cell.x cell.y).id.isSome
        check (tag ++ " boundary kind") (why.startsWith "candle placement over") occupied
        if occupied then cut := cut + 1 else removed := removed + 1
      | none, none =>
        check (tag ++ " no placement") 0 placeIt
        check (tag ++ " no placement: item time") (result.timing.itemTime, result.timing.itemTimeMax)
          (nat (field native "itemTime"), nat (field native "itemTimeMax"))
        check (tag ++ " no placement: no random draw") false drew
        rejected := rejected + 1
      | none, some spot =>
        check (tag ++ " placement") (1, 0) (placeIt, kills)
        check (tag ++ " placed cell") (spot.x, spot.y) (cell.x, cell.y)
        check (tag ++ " sound request") (result.sound.map fun s => (s.type, s.x, s.y, s.style))
          (if nat (field native "PlaceItSound") == 1 then some (0, (cell.x : Int) * 16, (cell.y : Int) * 16, 1) else none)
        check (tag ++ " itemTimeMax") result.timing.itemTimeMax (nat (field native "itemTimeMax"))
        if stack.count > 1 then
          check (tag ++ " itemTime") result.timing.itemTime (nat (field native "itemTime"))
        check (tag ++ " stack") (result.stack.map (·.count)) (some (stack.count - 1))
        check (tag ++ " placement draws no random number") false drew
        placed := placed + 1
      -- The six cells around the target, when nothing was killed.
      if result.boundary.isNone then
        for c in arr (field native "cells") do
          let c := (arr c).map int
          let tile := (result.terrain.tile? c[0]!.toNat c[1]!.toNat).getD default
          let label := tag ++ s!" cell ({c[0]!}, {c[1]!})"
          check (label ++ " active") tile.id.isSome (c[3]! != 0)
          if let some id := tile.id then
            check (label ++ " type") id.toNat c[2]!.toNat
            check (label ++ " half/slope/actuated") ((shapeCode tile).1, (shapeCode tile).2, tile.actuated) (c[4]!.toNat, c[5]!.toNat, c[6]! != 0)
            -- Frames are compared for the candle and for platforms (the tiles whose frame this module writes or reframes).
            if OriginalCandlePlacement.isCandleTile id || (OriginalTileRules.collision id).platform || id == 18 || id == 14 then
              check (label ++ " frame") tile.frame (some (c[7]!, c[8]!))
      places := places + 1
  IO.println s!"PASS sweep: {factChecks} table/default checks, {previews} CanPlace previews, {places} PlaceThing_Tiles calls \
    ({placed} placed, {rejected} rejected, {cut} cut-tile boundary, {removed} removed-at-once boundary)"
