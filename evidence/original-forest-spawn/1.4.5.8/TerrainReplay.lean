import Lean.Data.Json
import Lean4Terria.OriginalSession

open Lean Lean4Terria OriginalWorld

private def field (json : Json) (key : String) : Json := json.getObjValD key
private def arr (json : Json) : Array Json := json.getArr?.toOption.getD #[]
private def nat (json : Json) : Nat := json.getNat?.toOption.getD 0

private def tileFields (tile : Tile) : Array Nat :=
  let liquid := tile.liquid.filter (·.amount != 0)
  let liquidKind := match liquid.map (·.kind) with
    | some .lava => 1
    | some .honey => 2
    | some .shimmer => 3
    | _ => 0
  let half := match tile.shape with | .halfBlock => 1 | _ => 0
  let slope := match tile.shape with | .slope id => id.toNat | _ => 0
  #[tile.id.map UInt16.toNat |>.getD 0, tile.id.isSome.toNat, half, tile.actuated.toNat,
    slope, liquid.map (·.amount.toNat) |>.getD 0, liquidKind, tile.wall.toNat]

private def compareTerrain (label : String) (terrain : Terrain) (capture : Json) : IO Nat := do
  let box := (arr (field capture "box")).map nat
  let tiles := field capture "tiles"
  let mut checked := 0
  let mut mismatches := 0
  let mut spawnTileMismatches := 0
  let mut mismatchedFields := Array.replicate 8 (0 : Nat)
  let mut minY := box[3]!
  let mut maxY := box[1]!
  for x in [box[0]!:box[2]! + 1] do
    for y in [box[1]!:box[3]! + 1] do
      let actual := tileFields ((terrain.tile? x y).getD {})
      let expected := (arr (field tiles s!"{x},{y}")).map nat
      let expected := if expected.isEmpty then Array.replicate 8 0 else expected
      let expected := if expected[1]! == 0 then expected.set! 0 0 else expected
      let expected := if expected[5]! == 0 then expected.set! 6 0 else expected
      if expected.set! 5 (decide (expected[5]! > 0)).toNat !=
          actual.set! 5 (decide (actual[5]! > 0)).toNat then
        spawnTileMismatches := spawnTileMismatches + 1
      if expected != actual then
        if mismatches < 4 then IO.println s!"{label} ({x},{y}): Lean {actual}, original {expected}"
        mismatches := mismatches + 1
        minY := min minY y
        maxY := max maxY y
        mismatchedFields := mismatchedFields.mapIdx fun i count =>
          count + (expected[i]! != actual[i]!).toNat
      checked := checked + 1
  IO.println s!"{label}: {checked - mismatches}/{checked} tiles agree."
  IO.println s!"{label}: {spawnTileMismatches} differing tiles with liquid amounts reduced to wet or dry."
  if mismatches > 0 then
    IO.println s!"{label}: rows {minY}–{maxY}. Differences in type, active, half, actuated, slope, liquid amount, liquid kind, wall: {mismatchedFields}."
  return mismatches

def main (args : List String) : IO Unit := do
  let [world, capture] := args | throw (IO.userError "Expected a .wld and the spawn capture JSON.")
  let terrain ← IO.ofExcept (decode (← IO.FS.readBinFile world))
  let capture ← IO.ofExcept (Json.parse (← IO.FS.readFile capture))
  discard <| compareTerrain "Saved terrain" terrain capture
  let seed := numericSeed terrain.header.seed
  let session ← IO.ofExcept (OriginalSession.startWithLiquids terrain (UnifiedRandom.seed seed))
  let mismatches ← compareTerrain "Terrain after session load" session.terrain capture
  let hostPosition := (arr (field (field capture "player") "position")).map (·.getNat?.toOption.getD 0)
  let player := session.player.body
  let position := #[player.position.x.toBits.toNat, player.position.y.toBits.toNat]
  unless position == hostPosition do
    throw (IO.userError s!"Player position bits: Lean {position}, original {hostPosition}")
  IO.println s!"Spawned player position agrees at ({player.position.x},{player.position.y})."
  unless mismatches == 0 do throw (IO.userError "Loaded terrain differs from the capture.")
