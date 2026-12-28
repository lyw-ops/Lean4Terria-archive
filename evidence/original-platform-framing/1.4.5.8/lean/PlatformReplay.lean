import Lean.Data.Json
import Lean4Terria.OriginalPlatformFraming

/-! Differential check of `Lean4Terria.OriginalPlatformFraming` against vanilla 1.4.5.8.

1. `tables`: the tables in the module against `../native/work/pf_tables.json` (read from the runtime).
2. `flat`, `s1`, `s2` (`pf_<group>.json`): every configuration's centre `frameX` / `frameY` after
   vanilla `WorldGen.TileFrame(centre)` against `frameX` of the same 3 × 3 (and the frame row kept).
3. `square` (`pf_square.json`): random 5 × 5 configurations with echo coatings and styles, vanilla
   `SquareTileFrame(centre, true)`; every cell is compared after `squarePlatformFrame`: platform
   `frameX` / `frameY` (cells outside the 3 × 3 must keep the 1998 sentinel), and type / half / slope of
   every cell (nothing is destroyed by the refresh).
4. traces (`from-hammer/fg_*.json`, copies of the foreground-hammer captures, and `hammer/pf_*.json`,
   platform rows hammered by the native `Player.Update`): every platform cell of every frame against
   `platformFrame`; and on every frame where a cell's type / half / slope changed, the previous frame's
   frames + this frame's shapes, refreshed with `squarePlatformFrame` around each changed cell, against
   this frame's frames of every platform in the box.

usage: lean --run PlatformReplay.lean <native/work dir> -/

open Lean Lean4Terria
open OriginalWorld (Terrain Tile TileRun Header)
open OriginalPlatformFraming

def num (j : Json) : Int := (j.getInt?).toOption.getD 0
def arr (j : Json) : Array Json := (j.getArr?).toOption.getD #[]
def field (j : Json) (k : String) : Json := j.getObjValD k

def readJson (path : System.FilePath) : IO Json := do IO.ofExcept (Json.parse (← IO.FS.readFile path))

/-- grid cell row: [dx, dy, type (−1 air), half, slope, style, invisible] -/
def gridCell (c : Array Json) : Cell :=
  let t := num c[2]!
  { active := t ≥ 0, type := if t < 0 then 0 else t.toNat, half := num c[3]! == 1, slope := (num c[4]!).toNat,
    invisible := c.size > 6 && num c[6]! == 1 }

def tileOfCell (c : Cell) (style : Int) : Tile :=
  if !c.active then default
  else { id := some c.type.toUInt16, shape := if c.half then .halfBlock else if c.slope == 0 then .full else .slope c.slope.toUInt8,
         frame := if isPlatform c.type then some (1998, style * 18) else none, invisibleBlock := c.invisible }

/-- A small world (`size` × `size`) holding the given cells; everything else is air. -/
def smallTerrain (size : Nat) (cells : List ((Nat × Nat) × Tile)) : Terrain := Id.run do
  let header : Header :=
    { name := "fixture", seed := "42", generatorVersion := 0, id := 0, width := size, height := size,
      gameMode := 0, spawnX := 0, spawnY := 0, surface := 0, rockLayer := 0, sectionOffsets := #[] }
  let m : Std.HashMap (Nat × Nat) Tile := cells.foldl (fun m (k, t) => m.insert k t) {}
  let columns := (Array.range size).map fun x =>
    (Array.range size).map fun y => ({ endY := y + 1, tile := (m.get? (x, y)).getD default } : TileRun)
  return { header, columns }

def checkTables (dir : String) : IO Bool := do
  let t ← readJson s!"{dir}/pf_tables.json"
  let ids (k : String) : Array Nat := (arr (field t k)).map fun j => (num j).toNat
  let solid := (Array.range 754).filter isSolid
  let ok := ids "Platforms" == platformTypes && ids "tileStone" == stoneTypes && ids "BlocksStairs" == blocksStairsTypes &&
    ids "FrameImportantEchoCulling" == echoCullingTypes && ids "tileSolid" == solid
  IO.println s!"{if ok then "ok  " else "FAIL"} tables: Platforms, tileStone, BlocksStairs, FrameImportantEchoCulling, tileSolid"
  return ok

def checkGrid (dir group : String) : IO (Nat × Nat) := do
  let g ← readJson s!"{dir}/pf_{group}.json"
  let mut ok := 0
  let mut bad := 0
  for row in arr (field g "rows") do
    let cells := (arr (field row "cells")).map arr
    let get (dx dy : Int) : Cell := match cells.find? (fun c => num c[0]! == dx && num c[1]! == dy) with
      | some c => gridCell c
      | none => { active := false, type := 0, half := false, slope := 0, invisible := false }
    let c := get 0 0
    let n : Around := { up := get 0 (-1), down := get 0 1, left := get (-1) 0, right := get 1 0, downLeft := get (-1) 1,
                        downRight := get 1 1, upLeft := get (-1) (-1), upRight := get 1 (-1) }
    let lean := frameX c n
    let native := num (field row "frameX")
    if (lean : Int) == native && num (field row "frameY") == 0 then ok := ok + 1
    else
      if bad < 5 then IO.println s!"MISMATCH {group} {(cells.map fun c => (num c[0]!, num c[1]!, num c[2]!, num c[3]!, num c[4]!)).toList}: lean {lean} native {native}"
      bad := bad + 1
  IO.println s!"{if bad == 0 then "ok  " else "FAIL"} {group}: {ok}/{ok + bad} configurations"
  return (ok, bad)

def checkSquare (dir : String) : IO (Nat × Nat × Nat) := do
  let g ← readJson s!"{dir}/pf_square.json"
  let mut ok := 0
  let mut bad := 0
  let mut cellsChecked := 0
  for row in arr (field g "rows") do
    let cells := (arr (field row "cells")).map arr
    let posOf (c : Array Json) : Nat × Nat := ((8 + num c[0]!).toNat, (8 + num c[1]!).toNat)
    let terrain := smallTerrain 20 (cells.toList.map fun c => (posOf c, tileOfCell (gridCell c) (num c[5]!)))
    let after := squarePlatformFrame terrain 8 8
    let mut issues : Array String := #[]
    for a in (arr (field row "after")).map arr do
      let (x, y) := posOf a
      let t := (after.tile? x y).getD default
      let c := cellOf t
      let lt : Int := if c.active then c.type else -1
      if lt != num a[2]! || (if c.half then 1 else 0) != num a[3]! || (c.slope : Int) != num a[4]! then
        issues := issues.push s!"cell {num a[0]!},{num a[1]!} shape"
      else if c.active && isPlatform c.type then
        cellsChecked := cellsChecked + 1
        let (fx, fy) := t.frame.getD (-1, -1)
        if fx != num a[5]! || fy != num a[6]! then
          issues := issues.push s!"({num a[0]!},{num a[1]!}) lean {fx},{fy} native {num a[5]!},{num a[6]!}"
    if issues.isEmpty then ok := ok + 1
    else
      if bad < 5 then IO.println s!"MISMATCH square: {issues.toList.take 4}"
      bad := bad + 1
  IO.println s!"{if bad == 0 then "ok  " else "FAIL"} square: {ok}/{ok + bad} configurations ({cellsChecked} platform cells)"
  return (ok, bad, cellsChecked)

def checkTraces (dir sub : String) : IO (Nat × Nat × Nat × Nat × Nat) := do
  let files := ((← System.FilePath.readDir s!"{dir}/{sub}").map (·.path)).qsort (·.toString < ·.toString)
  let mut frames := 0
  let mut bad := 0
  let mut platformCells := 0
  let mut transitions := 0
  let mut transitionBad := 0
  for f in files do
    let fx ← readJson f
    let box := arr (field fx "box")
    let (x0, y0) := (num box[0]!, num box[1]!)
    let mut fileBad := 0
    let mut fileCells := 0
    let mut prevCells : Array (Array Json) := (arr (field fx "box_start")).map arr
    for t in arr (field fx "ticks") do
      let cells := (arr (field t "cells")).map arr
      -- [x, y, type, half, slope, frameX, frameY, frameNumber, wall, wfx, wfy, wfn, inActive]
      let cellTile (c : Array Json) : Tile :=
        let ty := num c[2]!
        if ty < 0 then default
        else { id := some ty.toNat.toUInt16, shape := if num c[3]! == 1 then .halfBlock else if num c[4]! == 0 then .full else .slope (num c[4]!).toNat.toUInt8,
               frame := some (num c[5]!, num c[6]!) }
      let posOf (c : Array Json) : Nat × Nat := ((num c[0]! - x0 + 2).toNat, (num c[1]! - y0 + 2).toNat)
      let terrain := smallTerrain 24 (cells.toList.map fun c => (posOf c, cellTile c))
      let mut issues : Array String := #[]
      for c in cells do
        let ty := num c[2]!
        if ty < 0 || !isPlatform ty.toNat then continue
        fileCells := fileCells + 1
        let (x, y) := posOf c
        match platformFrame terrain x y with
        | some (lx, ly) => if (lx : Int) != num c[5]! || ly != num c[6]! then issues := issues.push s!"({num c[0]!},{num c[1]!}) lean {lx} native {num c[5]!}"
        | none => issues := issues.push s!"({num c[0]!},{num c[1]!}) no frame"
      -- transition: this frame's shapes with the previous frame's frames, then squarePlatformFrame on every
      -- cell whose type / half / slope changed, must give this frame's frames everywhere in the box
      let changed := (cells.zip prevCells).filterMap fun (c, p) =>
        if num c[2]! != num p[2]! || num c[3]! != num p[3]! || num c[4]! != num p[4]! then some (posOf c) else none
      if !changed.isEmpty then
        transitions := transitions + 1
        let mixed := (cells.zip prevCells).toList.map fun (c, p) =>
          (posOf c, cellTile (c.set! 5 p[5]! |>.set! 6 p[6]!))
        let mut tr := smallTerrain 24 mixed
        for (x, y) in changed do tr := squarePlatformFrame tr x y
        let mut tbad : Array String := #[]
        for c in cells do
          let ty := num c[2]!
          if ty < 0 || !isPlatform ty.toNat then continue
          let (x, y) := posOf c
          let (lx, ly) := ((tr.tile? x y).bind (·.frame)).getD (-1, -1)
          if lx != num c[5]! || ly != num c[6]! then tbad := tbad.push s!"({num c[0]!},{num c[1]!}) lean {lx} native {num c[5]!}"
        if !tbad.isEmpty then
          transitionBad := transitionBad + 1
          IO.println s!"MISMATCH transition {f.fileName.getD ""} t{num (field t "t")}: {tbad.toList.take 3}"
      prevCells := cells
      frames := frames + 1
      if !issues.isEmpty then
        if fileBad < 3 then IO.println s!"MISMATCH {f.fileName.getD ""} t{num (field t "t")}: {issues.toList.take 3}"
        fileBad := fileBad + 1
    if fileCells > 0 then
      IO.println s!"{if fileBad == 0 then "ok  " else "FAIL"} trace {f.fileName.getD ""}: {(arr (field fx "ticks")).size - fileBad}/{(arr (field fx "ticks")).size} frames, {fileCells} platform cells"
    bad := bad + fileBad
    platformCells := platformCells + fileCells
  IO.println s!"{if bad == 0 && transitionBad == 0 then "ok  " else "FAIL"} {sub}: {frames - bad}/{frames} frames, {platformCells} platform cells; refresh after edits {transitions - transitionBad}/{transitions}"
  return (frames, bad, platformCells, transitions, transitionBad)

def main (args : List String) : IO UInt32 := do
  let dir := args.headD "../native/work"
  let t ← checkTables dir
  let mut ok := 0
  let mut bad := 0
  for g in ["flat", "s1", "s2"] do
    let (o, b) ← checkGrid dir g
    ok := ok + o; bad := bad + b
  let (o, b, cells) ← checkSquare dir
  ok := ok + o; bad := bad + b
  let mut frames := 0
  let mut fb := 0
  let mut pcells := 0
  let mut trans := 0
  let mut tb := 0
  for sub in ["from-hammer", "hammer"] do
    let (f, b, p, tr, trb) ← checkTraces dir sub
    frames := frames + f; fb := fb + b; pcells := pcells + p; trans := trans + tr; tb := tb + trb
  IO.println s!"total {ok}/{ok + bad} vanilla configurations ({cells} refreshed platform cells); trace frames {frames - fb}/{frames} ({pcells} platform cells); refresh after edits {trans - tb}/{trans}; tables {if t then "ok" else "FAIL"}"
  return if bad == 0 && fb == 0 && tb == 0 && t then 0 else 1
