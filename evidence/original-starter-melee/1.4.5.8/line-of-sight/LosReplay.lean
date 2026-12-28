import Lean.Data.Json
import Lean4Terria.OriginalStarterMelee.LineOfSight

/-! Replays results/<batch>.json (vanilla 1.4.5.8 answers recorded by native/los_capture.py) through
`Lean4Terria.OriginalStarterMelee.LineOfSight` and compares every case.
usage (from inside the repo tree): LEAN_PATH=<build> lean --run LosReplay.lean results/*.json -/

open Lean (Json)
open Lean4Terria
open Lean4Terria.OriginalStarterMelee.LineOfSight
open OriginalCollision (Grid Vector TileRules)
open OriginalWorld (Tile TileShape)

def getE (j : Json) (k : String) : Except String Json := j.getObjVal? k
def int (j : Json) (k : String) : Except String Int := do (← getE j k).getInt?
def nat (j : Json) (k : String) : Except String Nat := do (← getE j k).getNat?
def arr (j : Json) (k : String) : Except String (Array Json) := do (← getE j k).getArr?
def f32 (j : Json) : Except String Float32 := do return Float32.ofBits (UInt32.ofNat (← j.getNat?))
def vec (j : Json) (k : String) : Except String Vector := do
  let a ← arr j k
  return ⟨← f32 a[0]!, ← f32 a[1]!⟩
def box (j : Json) : Except String Box := do
  return { position := ← vec j "pos", width := ← int j "w", height := ← int j "h" }

def mkGrid (width height : Nat) (solid solidTop : Array Bool) (cells : Array Json) : Except String Grid := do
  let mut m : Std.HashMap (Nat × Nat) Tile := {}
  for c in cells do
    let a ← c.getArr?
    let g := fun (i : Nat) => (a[i]!).getNat?
    let x ← g 0; let y ← g 1; let ty ← g 2; let active ← g 3; let half ← g 4; let inA ← g 5; let sl ← g 6
    let shape : TileShape := if sl != 0 then .slope sl.toUInt8 else if half != 0 then .halfBlock else .full
    if sl != 0 && half != 0 then throw s!"cell {x},{y}: half brick and slope together"
    let t : Tile := { id := if active != 0 then some ty.toUInt16 else none, shape, actuated := inA != 0 }
    m := m.insert (x, y) t
  let rules := fun (id : UInt16) => ({ solid := solid[id.toNat]?.getD false, solidTop := solidTop[id.toNat]?.getD false } : TileRules)
  return { width, height, tileAt := fun x y => m.getD (x, y) {}, rules }

def evalCase (grids : Array Grid) (c : Json) : Except String (String × Bool × Bool) := do
  let kind ← (← getE c "kind").getStr?
  let a ← getE c "args"
  let expect ← (← getE c "vanilla").getBool?
  let some g := grids[← nat c "layout"]? | throw "bad layout"
  let got ← match kind with
    | "canHit" => do
      pure (canHit g ⟨← vec a "p1", ← int a "w1", ← int a "h1"⟩ ⟨← vec a "p2", ← int a "w2", ← int a "h2"⟩)
    | "canHitPoints" => do
      pure (canHitPoints g (← int a "x1") (← int a "y1") (← int a "w1") (← int a "h1") (← int a "x2") (← int a "y2") (← int a "w2") (← int a "h2"))
    | "canHitLine" => do
      pure (canHitLine g (← vec a "p1") (← int a "w1") (← int a "h1") (← vec a "p2") (← int a "w2") (← int a "h2"))
    | "playerCanHit" => do
      pure (playerCanHit g (← box (← getE a "player")) (← int a "direction") (← f32 (← getE a "gravDir")) (← box (← getE a "target")))
    | "projectileMelee" => do
      pure (projectileCanHitWithMeleeWeapon g (← box (← getE a "projectile")) (← f32 (← getE a "ownerHitCheckDistance"))
        (← box (← getE a "player")) (← int a "direction") (← f32 (← getE a "gravDir")) (← box (← getE a "target")))
    | k => throw s!"unknown kind {k}"
  return (kind, expect, got)

def runFile (path : String) : IO (Nat × Nat) := do
  let j ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let r : Except String (Nat × Nat × Array String × List (String × Nat × Nat)) := do
    let width ← nat j "maxTilesX"; let height ← nat j "maxTilesY"
    let solid ← (← arr j "tileSolid").mapM (·.getBool?)
    let solidTop ← (← arr j "tileSolidTop").mapM (·.getBool?)
    let mut grids := #[]
    for L in ← arr j "layouts" do
      for n in ← arr L "null" do
        let a ← n.getArr?
        let x ← a[0]!.getNat?; let y ← a[1]!.getNat?
        if x < width && y < height then throw s!"null cell inside the world at {x},{y}"
      grids := grids.push (← mkGrid width height solid solidTop (← arr L "cells"))
    let mut pass := 0; let mut total := 0; let mut bad := #[]
    let mut perKind : List (String × Nat × Nat) := []
    for c in ← arr j "cases" do
      let (kind, expect, got) ← evalCase grids c
      total := total + 1
      let ok := expect == got
      if ok then pass := pass + 1
      else if bad.size < 20 then bad := bad.push s!"  MISMATCH case {c.compress} lean={got}"
      let (p, t) := (perKind.lookup kind).getD (0, 0)
      perKind := (kind, (p + (if ok then 1 else 0), t + 1)) :: perKind.filter (·.1 != kind)
    return (pass, total, bad, perKind)
  match r with
  | .error e => throw (IO.userError s!"{path}: {e}")
  | .ok (pass, total, bad, perKind) =>
    IO.println s!"{path}: {pass}/{total} match"
    for (k, p, t) in perKind.reverse do IO.println s!"  {k}: {p}/{t}"
    for b in bad do IO.println b
    return (pass, total)

def main (args : List String) : IO UInt32 := do
  let mut pass := 0; let mut total := 0
  for p in args do
    let (a, b) ← runFile p
    pass := pass + a; total := total + b
  IO.println s!"TOTAL {pass}/{total}"
  return if pass == total && total > 0 then 0 else 1
