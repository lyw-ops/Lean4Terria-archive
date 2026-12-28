import Lean.Data.Json
import Lean4Terria.OriginalWorldGenTerrain
/-!
Replay of the shipped-Mono `TerrainProbe.cs` corpus through the compiled
`Lean4Terria.OriginalWorldGenTerrain`:
* `F` — `GenerateWorldSurfaceOffset` results and the `genRand` state after each call;
* `R`/`I`/`C` — TileRunner sessions: the initial world is regenerated from
  `UnifiedRandom(seed * 31 + 5)` (digest checked), then every call's outcome, whole-world digest and
  `genRand` state are compared;
* `T`/`W`/`O`/`G`/`Q` — Terrain pass runs: the whole tile array (per-column RLE of all nine `Tile`
  fields), every `GenVars` / `Main` output, the progress value and the final `genRand` state.
Usage: replay CORPUS
-/
open Lean4Terria.OriginalWorldGenPlan (UnifiedRandom GenerationProgress)
open Lean4Terria.OriginalWorldGenTerrain

abbrev TF := Lean4Terria.OriginalWorldGenTerrain.Fault

def toks (s : String) : Array String := ((s.splitOn " ").filter (· ≠ "")).toArray
def pN (s : String) : Nat := s.toNat?.getD 0
def pI (s : String) : Int := s.toInt?.getD 0
def i32 (s : String) : Int32 := Int32.ofInt (pI s)
def dbl (s : String) : Float := Float.ofBits (UInt64.ofNat (pN s))
def fb (f : Float) : String := toString f.toBits.toNat

def fnvP : UInt64 := 1099511628211
def fnv0 : UInt64 := 14695981039346656037
def tileFields (t : Tile) : Array UInt64 :=
  #[t.type.toUInt64, t.wall.toUInt64, t.liquid.toUInt64, t.sTileHeader.toUInt64, t.bTileHeader.toUInt64,
    t.bTileHeader2.toUInt64, t.bTileHeader3.toUInt64, t.frameX.toInt64.toUInt64, t.frameY.toInt64.toUInt64]
def tileText (t : Tile) : String :=
  s!"{t.type},{t.wall},{t.liquid},{t.sTileHeader},{t.bTileHeader},{t.bTileHeader2},{t.bTileHeader3},{t.frameX},{t.frameY}"
@[inline] def mix (h v : UInt64) : UInt64 := (h ^^^ v) * fnvP
def digest (w : World) : UInt64 :=
  w.tiles.foldl (init := fnv0) fun h t =>
    let h := mix h t.type.toUInt64
    let h := mix h t.wall.toUInt64
    let h := mix h t.liquid.toUInt64
    let h := mix h t.sTileHeader.toUInt64
    let h := mix h t.bTileHeader.toUInt64
    let h := mix h t.bTileHeader2.toUInt64
    let h := mix h t.bTileHeader3.toUInt64
    let h := mix h t.frameX.toInt64.toUInt64
    mix h t.frameY.toInt64.toUInt64
def randState (r : UnifiedRandom) : String := Id.run do
  let mut h := fnv0
  for v in r.seedArray do h := (h ^^^ v.toUInt32.toUInt64) * fnvP
  return s!"{r.inext} {h}"
def columnRle (w : World) (x : Nat) : String := Id.run do
  let hgt := w.height.toInt.toNat
  let mut s := ""
  let mut runs := 0
  let mut prev : Option Tile := none
  let mut n := 0
  for y in [0:hgt] do
    let t := w.tiles[x * hgt + y]!
    match prev with
    | some p => if p == t then n := n + 1 else
        s := s ++ s!"{n},{tileText p};"
        runs := runs + 1
        prev := some t
        n := 1
    | none =>
      prev := some t
      n := 1
  if let some p := prev then
    s := s ++ s!"{n},{tileText p};"
    runs := runs + 1
  return s!"W {x} {runs} {s}"

def envOf (f : Array String) (beach : Int32) (gen : Bool) : GenEnv :=
  let b (i : Nat) := f[i]! == "1"
  { drunkWorldGen := b 0, remixWorldGen := b 1, getGoodWorldGen := b 2, notTheBees := b 3, dontStarveWorldGen := b 4,
    tenthAnniversaryWorldGen := b 5, noSurface := b 6, surfaceIsInSpace := b 7, isGeneratingOrLoadingWorld := gen,
    dualDungeons := false, beachDistance := beach }

def jag (s : String) : Array (Array Int32) :=
  ((s.splitOn "/").map fun row => ((row.splitOn ",").map fun c => i32 c).toArray).toArray
def jagP (s : String) : Array (Array (Int32 × Int32)) :=
  ((s.splitOn "/").map fun row => ((row.splitOn ",").map fun c =>
    match c.splitOn ":" with | [a, b] => (i32 a, i32 b) | _ => (0, 0)).toArray).toArray

def callees (tb : WallFrameTables) : Callees where
  wallFrame := wallFrame tb
  inAnyPotentialDungeonBounds := fun _ _ => .error (.callee "DungeonUtils" "not provided")
  isConsideredDungeonTile := fun _ => .error (.callee "DungeonUtils" "not provided")

def runnerTypes : Array Int32 := #[0,1,2,53,59,147,45,189,190,196,460,717,367,368,396,397,40,57,5,4,12,6,7,9,25,23,60,151,191,3,24,61,73,63,130,566]

/-- The probe's initial runner world: x-major, `UnifiedRandom(seed * 31 + 5)`. -/
def initialWorld (seed mx my : Int32) (walls : Array UInt16 := #[0, 0, 0, 2, 15, 64, 1]) : Except TF World := do
  let mut w := World.create mx my mx my
  let mut g := UnifiedRandom.create (seed * 31 + 5)
  for x in [0:mx.toInt.toNat] do
    for y in [0:my.toInt.toNat] do
      let (a, g1) ← nextMax g 5
      g := g1
      if a == 0 then continue
      let (ti, g2) ← nextMax g (Int32.ofNat runnerTypes.size)
      let (wi, g3) ← nextMax g2 7  -- the probe draws walls[Next(7)] even with a longer override list
      let (lq0, g4) ← nextMax g3 3
      let (lq, g5) ← if lq0 == 0 then nextMax g4 256 else pure (0, g4)
      let (sth, g6) ← nextMax g5 65536
      let (bth, g7) ← nextMax g6 256
      let (bth3, g8) ← nextMax g7 256
      let (fx0, g9) ← nextMax g8 4
      let (fx, g10) ← if fx0 == 0 then nextRange g9 (-2) 400 else pure (0, g9)
      let (fy0, g11) ← nextMax g10 4
      let (fy, g12) ← if fy0 == 0 then nextRange g11 (-2) 400 else pure (0, g11)
      g := g12
      let t : Tile := Tile.mk (runnerTypes[ti.toInt.toNat]!).toUInt32.toUInt16 walls[wi.toInt.toNat]! lq.toUInt32.toUInt8
        sth.toUInt32.toUInt16 bth.toUInt32.toUInt8 0 bth3.toUInt32.toUInt8 fx.toInt16 fy.toInt16
      w ← w.set (Int32.ofNat x) (Int32.ofNat y) t
  return w

/-- Replay one session (the corpus lines of one probe `part`); returns (checks, mismatching checks). -/
def replayLines (lines : Array String) : IO (Nat × Nat) := do
  let mut wf : WallFrameTables := default
  let mut sets : TileSets := { tileStone := #[], tileFrameImportant := #[], tileCut := #[], saveSlopes := #[], ore := #[], canBeClearedDuringGeneration := #[] }
  let mut fails := 0
  let mut checks := 0
  let report (msg : String) (fails : Nat) : IO Unit := do if fails ≤ 12 then IO.eprintln msg
  let mut fKey := ""
  let mut wallsOv : Option (Array UInt16) := none
  let mut fRand := UnifiedRandom.create 0
  let mut i := 0
  while i < lines.size do
    let l := lines[i]!
    let t := toks l
    i := i + 1
    if t.size == 0 then continue
    let k := t[0]!
    if k == "SET" then
      let bits := (t[3]!.toList.map (· == '1')).toArray
      match t[1]! with
      | "tileStone" => sets := { sets with tileStone := bits }
      | "tileFrameImportant" => sets := { sets with tileFrameImportant := bits }
      | "tileCut" => sets := { sets with tileCut := bits }
      | "saveSlopes" => sets := { sets with saveSlopes := bits }
      | "ore" => sets := { sets with ore := bits }
      | _ => sets := { sets with canBeClearedDuringGeneration := bits }
    else if k == "WF" then
      match t[1]! with
      | "count" => wf := { wf with wallCount := UInt16.ofNat (pN t[2]!) }
      | "truncates" => wf := { wf with truncatesWalls := (t[2]!.toList.map (· == '1')).toArray }
      | "large" => wf := { wf with wallLargeFrames := ((t[2]!.splitOn ",").map fun c => UInt8.ofNat (pN c)).toArray }
      | "phlebasTileFrameNumberLookup" => wf := { wf with phlebas := jag t[2]! }
      | "lazureTileFrameNumberLookup" => wf := { wf with lazure := jag t[2]! }
      | "centerWallFrameLookup" => wf := { wf with center := jag t[2]! }
      | "wallFrameLookup" => wf := { wf with wallFrameLookup := jagP t[2]! }
      | _ => wf := { wf with showInvisibleBlocksAndWalls := t[2]! == "1" }
    else if k == "F" then
      let key := " ".intercalate (t.extract 1 2 ++ t.extract 3 11).toList
      if key != fKey then
        fKey := key
        fRand := UnifiedRandom.create (i32 t[1]!)
      let env := envOf (t.extract 3 11) 0 false
      checks := checks + 1
      match generateWorldSurfaceOffset env fRand (i32 t[2]!) with
      | .ok (d, r) =>
        fRand := r
        let got := s!"{fb d} {randState r}"
        let want := " ".intercalate (t.extract 11 t.size).toList
        if got != want then
          fails := fails + 1
          report s!"MISMATCH offset {l}: lean {got}" fails
      | .error e => do
        fails := fails + 1
        report s!"FAULT offset {l}: {reprStr e}" fails
    else if k == "WV" then
      wallsOv := some (((t[1]!).splitOn ",").map fun c => UInt16.ofNat (pN c)).toArray
    else if k == "R" then
      let name := t[1]!
      let seed := i32 t[2]!
      let mx := i32 t[3]!
      let my := i32 t[4]!
      let f := t.extract 5 13
      let g := t.extract 14 t.size
      let env := envOf f (i32 g[9]!) true
      let gv : GenVars := GenVars.mk (g[0]! == "1") (i32 g[1]!) (i32 g[2]!) (i32 g[3]!, i32 g[4]!, i32 g[5]!, i32 g[6]!)
        (dbl g[7]!) (dbl g[8]!)
      let wallsNow := wallsOv
      wallsOv := none
      let mut w ← match (match wallsNow with | some ws => initialWorld seed mx my ws | none => initialWorld seed mx my) with
        | .ok w => pure w
        | .error e => throw (IO.userError s!"initial world fault {reprStr e}")
      checks := checks + 1
      let want := (toks lines[i]!)[1]!
      i := i + 1
      if toString (digest w) != want then
        fails := fails + 1
        report s!"MISMATCH [{name}] initial world digest" fails
      let mut r := UnifiedRandom.create seed
      let mut calls := 0
      let mut sessFails := 0
      -- direct Framing.WallFrame session
      while i < lines.size && lines[i]!.startsWith "V " do
        let c := lines[i]!
        i := i + 1
        calls := calls + 1
        let parts := (c.splitOn " | ").toArray
        let a := toks parts[0]!
        let (outcome, w2, r2) := match wallFrame wf w (i32 a[1]!) (i32 a[2]!) (a[3]! == "1") r with
          | .ok (w2, r2) => ("ok", w2, r2)
          | .error e => ("ex " ++ reprStr e, w, r)
        w := w2
        r := r2
        checks := checks + 1
        let got := s!"{outcome} | {digest w} {randState r}"
        let want := parts[1]! ++ " | " ++ parts[2]!
        if got != want then
          fails := fails + 1
          sessFails := sessFails + 1
          report s!"MISMATCH [{name}] wallframe call {calls}: {parts[0]!}\n  native {want}\n  lean   {got}" fails
          while i < lines.size && lines[i]!.startsWith "V " do i := i + 1
      while i < lines.size && (lines[i]!.startsWith "C " || lines[i]!.startsWith "DBG " || (lines[i]!.startsWith "W " && i + 1 < lines.size && !lines[i]!.startsWith "W 0 " && false)) do
        let c := lines[i]!
        i := i + 1
        if c.startsWith "DBG " then
          -- native debug dump (probe dumpAt): skip its W lines
          while i < lines.size && lines[i]!.startsWith "W " do i := i + 1
          continue
        calls := calls + 1
        let parts := (c.splitOn " | ").toArray
        let a := toks parts[0]!
        let args : RunnerArgs := RunnerArgs.mk (i32 a[1]!) (i32 a[2]!) (dbl a[3]!) (i32 a[4]!) (i32 a[5]!) (a[6]! == "1")
          (dbl a[7]!) (dbl a[8]!) (a[9]! == "1") (a[10]! == "1") (i32 a[11]!)
        let (outcome, w2, r2) := match tileRunner (callees wf) env gv sets args w r with
          | .ok (w2, r2) => ("ok", w2, r2)
          | .error e => ("ex " ++ reprStr e, w, r)
        w := w2
        r := r2
        checks := checks + 1
        let got := s!"{outcome} | {digest w} {randState r}"
        let want := parts[1]! ++ " | " ++ parts[2]!
        if got != want then
          fails := fails + 1
          sessFails := sessFails + 1
          report s!"MISMATCH [{name}] call {calls}: {parts[0]!}\n  native {want}\n  lean   {got}" fails
          if sessFails ≥ 1 then
            -- resynchronise is impossible (state diverged): skip the rest of this session
            while i < lines.size && lines[i]!.startsWith "C " do i := i + 1
      IO.eprintln s!"runner {name}: calls={calls} sessionMismatches={sessFails}"
    else if k == "T" then
      let name := t[1]!
      let seed := i32 t[2]!
      let mx := i32 t[3]!
      let my := i32 t[4]!
      let f := t.extract 5 13
      let inpT := t.extract 14 t.size
      let env := envOf f (i32 inpT[3]!) false
      let inp : TerrainIn := TerrainIn.mk (i32 inpT[0]!) (i32 inpT[1]!) (i32 inpT[2]!)
      let res := terrainApplyPass env inp (World.create mx my mx my) (UnifiedRandom.create seed) GenerationProgress.create
      let mut colBad := 0
      let mut j := i
      match res with
      | .error e => do
        fails := fails + 1
        report s!"FAULT terrain {name}: {reprStr e}" fails
        while j < lines.size && (lines[j]!.startsWith "W " || lines[j]!.startsWith "O " || lines[j]!.startsWith "G " || lines[j]!.startsWith "Q ") do j := j + 1
      | .ok (w, r, prog, o) => do
        let mut x := 0
        while j < lines.size && lines[j]!.startsWith "W " do
          checks := checks + 1
          let got := columnRle w x
          if got != lines[j]! then
            colBad := colBad + 1
            if colBad ≤ 2 then
              fails := fails + 1
              report s!"MISMATCH terrain {name} column {x}:\n  native {(lines[j]!).take 300}\n  lean   {got.take 300}" fails
          x := x + 1
          j := j + 1
        if colBad > 2 then fails := fails + 1
        let gotO := s!"O {fb o.mainWorldSurface} {fb o.mainRockLayer} {fb o.rockLayer} {fb o.rockLayerHigh} {fb o.rockLayerLow} {fb o.worldSurface} {fb o.worldSurfaceHigh} {fb o.worldSurfaceLow} {o.waterLine} {o.lavaLine} {o.remixMushroomLayerLow} {o.remixMushroomLayerHigh} {o.remixSurfaceLayerLow} {o.remixSurfaceLayerHigh}"
        let (n1, r1) := r.next
        let (n2, _) := r1.next
        let tail := #[gotO, s!"G {fb prog.value}", s!"Q {randState r} {n1} {n2}"]
        for want in tail do
          checks := checks + 1
          if j < lines.size && lines[j]! != want then
            fails := fails + 1
            report s!"MISMATCH terrain {name}:\n  native {lines[j]!}\n  lean   {want}" fails
          j := j + 1
        IO.eprintln s!"terrain {name}: columns={x} badColumns={colBad}"
      i := j
  return (checks, fails)

open Lean in
/-- Lines of a corpus file; a `.gz` corpus is streamed through `/usr/bin/gzip -dc` (a failed decompression is an error). -/
def corpusLines (path : String) : IO (Array String) := do
  unless path.endsWith ".gz" do return (← IO.FS.lines path)
  let child ← IO.Process.spawn { cmd := "/usr/bin/gzip", args := #["-dc", "--", path], stdin := .null, stdout := .piped }
  let mut out : Array String := #[]
  repeat
    let l ← child.stdout.getLine
    if l.isEmpty then break
    out := out.push ((l.replace "\n" "").replace "\r" "")
  let rc ← child.wait
  unless rc == 0 do throw (IO.userError s!"gzip -dc {path} exited {rc}")
  return out

open Lean in
/-- leafkit protocol: per corpus one `PASS …` line on stdout; mismatches go to stderr, the first as `FIRST MISMATCH`. -/
def main (args : List String) : IO UInt32 := do
  for path in args do
    let mut checks := 0
    let mut recs := 0
    for line in (← corpusLines path) do
      if line.all Char.isWhitespace then continue
      let rec_ ← IO.ofExcept (Json.parse line)
      let idx := (rec_.getObjValD "i").getNat?.toOption.getD 0
      let out := rec_.getObjValD "out"
      let some ls := (out.getObjValD "lines").getArr?.toOption | do
        IO.eprintln s!"FIRST MISMATCH record {idx}: native threw or no lines ({(rec_.getObjValD "throws").compress}); input {(rec_.getObjValD "in").compress}"
        return 1
      let lines := ls.map fun j => j.getStr?.toOption.getD ""
      let (c, f) ← replayLines lines
      checks := checks + c
      recs := recs + 1
      if f != 0 then
        IO.eprintln s!"FIRST MISMATCH record {idx}: {f} mismatching checks of {c}; input {(rec_.getObjValD "in").compress}"
        return 1
    IO.println s!"PASS records {recs}, checks {checks}"
  return 0
