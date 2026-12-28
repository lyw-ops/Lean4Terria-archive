import Lean
import Lean4Terria.OriginalTileLightMask

open Lean
open Lean4Terria.OriginalTileLightMask

private def field? (j : Json) (k : String) : Option Json := do
  let o ← j.getObj?
  for p in o do
    if p.1 == k then
      return p.2
  none

private def field (j : Json) (k : String) : Except String Json :=
  match field? j k with
  | some v => .ok v
  | none => .error s!"missing field {k}"

private def bool (j : Json) : Except String Bool :=
  match j.getBool? with
  | some v => .ok v
  | none => .error "expected boolean"

private def integer (j : Json) : Except String Int :=
  match j.getInt? with
  | some v => .ok v
  | none => .error "expected integer"

private def text (j : Json) : Except String String :=
  match j.getStr? with
  | some v => .ok v
  | none => .error "expected string"

private def array (j : Json) : Except String (Array Json) :=
  match j.getArr? with
  | some v => .ok v
  | none => .error "expected array"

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
    let b ← bool j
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
  let value := match v with
    | .null => none
    | _ => some (← p v)
  let error := match e with
    | .null => none
    | _ => some (← parseFault e)
  match value, error with
  | some x, none => return .ok x
  | none, some x => return .error x
  | _, _ => throw "result must contain exactly one of value or error"

private def parseTile (j : Json) : Except String (Option Tile) :=
  match j with
  | .null => return none
  | _ => do
    let active ← field j "active" >>= bool
    let typeId ← field j "typeId" >>= nat16
    let invisibleBlock ← field j "invisibleBlock" >>= bool
    let inActive ← field j "inActive" >>= bool
    let slope ← field j "slope" >>= nat8
    let liquid ← field j "liquid" >>= nat8
    let lava ← field j "lava" >>= bool
    let honey ← field j "honey" >>= bool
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
  let draw ← field j "drawInvisibleWalls" >>= bool
  let tile ← field j "tile" >>= parseTile
  let blocked ← field j "blocked" >>= parseOutcome bool
  let mask ← field j "mask" >>= parseOutcome nat8
  return { id, name, draw, tile, blocked, mask }

initialize failures : IO.Ref Nat ← IO.mkRef 0
initialize checks : IO.Ref Nat ← IO.mkRef 0

private def check [BEq α] [Repr α] (tag : String) (actual expected : α) : IO Unit := do
  checks.modify (· + 1)
  unless actual == expected do
    failures.modify (· + 1)
    IO.println s!"MISMATCH {tag}: actual {reprStr actual}, expected {reprStr expected}"
    throw (IO.userError "replay mismatch")

private def run (root : Json) : IO Unit := do
  let schema ← match field root "schema" with
    | .ok j => match j.getStr? with
      | some s => pure s
      | none => throw (IO.userError "schema is not a string")
    | .error e => throw (IO.userError e)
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
  let n ← checks.get
  IO.println s!"rows {rows.size}, checks {n}"

 def main : IO Unit := do
  let args ← IO.getArgs
  let path ← match args.toList with
    | [p] => pure p
    | _ => throw (IO.userError "usage: ReplayMask <corpus.json>")
  let source ← IO.FS.readFile path
  let root ← match Json.parse source with
    | .ok j => pure j
    | .error e => throw (IO.userError s!"JSON parse failure: {e}")
  run root
