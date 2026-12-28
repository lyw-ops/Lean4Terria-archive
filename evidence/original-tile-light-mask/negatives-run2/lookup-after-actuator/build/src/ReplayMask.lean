import Lean
import Lean4Terria.OriginalTileLightMask

open Lean
open Lean4Terria.OriginalTileLightMask

private def field (j : Json) (k : String) : Except String Json := j.getObjVal? k
private def parseBool (j : Json) : Except String Bool := j.getBool?
private def integer (j : Json) : Except String Int := j.getInt?
private def text (j : Json) : Except String String := j.getStr?
private def array (j : Json) : Except String (Array Json) := j.getArr?

private def nat8 (j : Json) : Except String UInt8 := do
  let n ← integer j
  if 0 ≤ n ∧ n ≤ 255 then
    return UInt8.ofNat n.toNat
  throw "integer outside UInt8 range"

private def nat16 (j : Json) : Except String UInt16 := do
  let n ← integer j
  if 0 ≤ n ∧ n ≤ 65535 then
    return UInt16.ofNat n.toNat
  throw "integer outside UInt16 range"

private def parseBools (a : Array Json) : Except String (Array Bool) :=
  a.foldl (fun r j => do
    let xs ← r
    let b ← parseBool j
    return xs.push b) (.ok #[])

private def parseFault (j : Json) : Except String Fault := do
  let s ← text j
  match s with
  | "NullReferenceException" => return .nullReference
  | "IndexOutOfRangeException" => return .indexOutOfRange
  | _ => throw s!"unknown native exception {s}"

private def parseOutcome {α : Type} (p : Json → Except String α)
    (j : Json) : Except String (Except Fault α) := do
  let v ← field j "value"
  let e ← field j "error"
  match v, e with
  | .null, .null => throw "result has neither value nor error"
  | .null, err => return .error (← parseFault err)
  | value, .null => return .ok (← p value)
  | _, _ => throw "result has both value and error"

private def parseTile (j : Json) : Except String (Option Tile) :=
  match j with
  | .null => .ok none
  | _ => do
    let active ← field j "active" >>= parseBool
    let typeId ← field j "typeId" >>= nat16
    let invisibleBlock ← field j "invisibleBlock" >>= parseBool
    let inActive ← field j "inActive" >>= parseBool
    let slope ← field j "slope" >>= nat8
    let liquid ← field j "liquid" >>= nat8
    let lava ← field j "lava" >>= parseBool
    let honey ← field j "honey" >>= parseBool
    let _liquidType ← field j "liquidType" >>= nat8
    return some { active, typeId, invisibleBlock, inActive, slope, liquid, lava, honey }

structure Row where
  id : Int
  name : String
  draw : Bool
  tile : Option Tile
  blocked : Except Fault Bool
  mask : Except Fault UInt8

private def parseRow (j : Json) : Except String Row := do
  let id ← field j "id" >>= integer
  let name ← field j "case" >>= text
  let draw ← field j "drawInvisibleWalls" >>= parseBool
  let tile ← field j "tile" >>= parseTile
  let blocked ← field j "blocked" >>= parseOutcome parseBool
  let mask ← field j "mask" >>= parseOutcome nat8
  return { id, name, draw, tile, blocked, mask }

private def parseInt32 (j : Json) : Except String Int32 := do
  let n ← integer j
  if n < -2147483648 || n > 2147483647 then throw "coordinate outside Int32"
  return Int32.ofInt n

structure GridRow where
  name : String
  x : Int32
  y : Int32
  draw : Bool
  source : Except Fault (Option Tile)
  mask : Except Fault UInt8

private def parseGridRow (j : Json) : Except String GridRow := do
  let name ← field j "label" >>= text
  let x ← field j "x" >>= parseInt32
  let y ← field j "y" >>= parseInt32
  let draw ← field j "drawInvisibleWalls" >>= parseBool
  let tile ← field j "tile" >>= parseTile
  let err ← field j "providerError"
  let source ← match err with
    | .null => pure (Except.ok tile)
    | error => do pure (Except.error (← parseFault error))
  let mask ← field j "mask" >>= parseOutcome nat8
  return { name, x, y, draw, source, mask }

initialize failures : IO.Ref Nat ← IO.mkRef 0
initialize checks : IO.Ref Nat ← IO.mkRef 0

private def check [BEq α] [Repr α] (tag : String) (actual expected : Except Fault α) : IO Unit := do
  checks.modify (· + 1)
  let same := match actual, expected with
    | .ok a, .ok b => a == b
    | .error a, .error b => a == b
    | _, _ => false
  unless same do
    failures.modify (· + 1)
    IO.println s!"MISMATCH {tag}: actual {reprStr actual}, expected {reprStr expected}"
    throw (IO.userError "replay mismatch")

private def run (root : Json) : IO Unit := do
  let schema ← IO.ofExcept ((field root "schema" >>= text).mapError IO.userError)
  unless schema == "tile-light-mask-probe-v2" do
    throw (IO.userError "wrong schema")
  let tables ← match field root "tables" with
    | .ok j => pure j
    | .error e => throw (IO.userError e)
  let tb ← match field tables "tileBlockLight" >>= array >>= parseBools with
    | .ok x => pure x
    | .error e => throw (IO.userError e)
  let cb ← match field tables "crackedBricks" >>= array >>= parseBools with
    | .ok x => pure x
    | .error e => throw (IO.userError e)
  let rowsJson ← match field root "rows" >>= array with
    | .ok x => pure x
    | .error e => throw (IO.userError e)
  let rows ← match rowsJson.mapM parseRow with
    | .ok x => pure x
    | .error e => throw (IO.userError e)
  if rows.isEmpty then throw (IO.userError "empty native corpus")
  for r in rows do
    let ctx : Context := { tileBlockLight := tb, crackedBricks := cb, drawInvisibleWalls := r.draw }
    let actualBlocked := lightIsBlocked ctx r.tile
    let actualMask := getTileMask ctx r.tile
    check s!"row {r.id} {r.name} LightIsBlocked" actualBlocked r.blocked
    check s!"row {r.id} {r.name} GetTileMask" actualMask r.mask
    let x : Int32 := -17
    let y : Int32 := 23
    let provider : Int32 → Int32 → Except Fault (Option Tile) := fun px py =>
      if px == x && py == y then .ok r.tile else .error .indexOutOfRange
    let wrapped := getMaskMode ctx provider x y
    check s!"row {r.id} {r.name} provider API contract" wrapped r.mask
    let nullProvider : Int32 → Int32 → Except Fault (Option Tile) := fun _ _ => .error .nullReference
    let boundsProvider : Int32 → Int32 → Except Fault (Option Tile) := fun _ _ => .error .indexOutOfRange
    check s!"row {r.id} {r.name} provider null fault"
      (getMaskMode ctx nullProvider x y) (.error .nullReference)
    check s!"row {r.id} {r.name} provider bounds fault"
      (getMaskMode ctx boundsProvider x y) (.error .indexOutOfRange)
  let gridRows ← IO.ofExcept ((do
    let values ← field root "gridRows" >>= array
    values.mapM parseGridRow).mapError IO.userError)
  if gridRows.isEmpty then throw (IO.userError "empty native grid corpus")
  for r in gridRows do
    let ctx : Context := { tileBlockLight := tb, crackedBricks := cb, drawInvisibleWalls := r.draw }
    let provider : Int32 → Int32 → Except Fault (Option Tile) := fun x y =>
      if x == r.x && y == r.y then r.source else .error .indexOutOfRange
    check s!"native GetMaskMode grid {r.name}" (getMaskMode ctx provider r.x r.y) r.mask
  let n ← checks.get
  IO.println s!"native tile rows {rows.size}, native grid rows {gridRows.size}, native comparisons {rows.size * 2 + gridRows.size}, provider contract checks {rows.size * 3}, all checks {n}"

def main (args : List String) : IO Unit := do
  let path ← match args with
    | [p] => pure p
    | _ => throw (IO.userError "usage: ReplayMask <corpus.json>")
  let source ← IO.FS.readFile path
  let root ← match Json.parse source with
    | .ok j => pure j
    | .error e => throw (IO.userError s!"JSON parse failure: {e}")
  run root
