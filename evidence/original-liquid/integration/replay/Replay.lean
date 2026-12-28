import Lean4Terria.OriginalLiquid

/-!
`liquid-int WORLD.wld LOADER_SEED OUT.liq TIMING.json TICKS [d:x:y,p:x:y:kind,...]`

Full-size replay of the probe fixtures with the tracked `Lean4Terria.OriginalLiquid`:
decode the `.wld`, run the `LoadWorld` liquid pass stage by stage (QuickWater, WaterCheck, settle,
WaterCheck), kill the fixture tiles, then run `UpdateLiquid` once per tick. Every stage writes the
cells it changed (taken back into the run-length map with `takeChanges`), the queue, buffer, statics
and random draws in the probe's record format (`probe/rec.py`).
-/

open Lean4Terria Lean4Terria.OriginalLiquid

def pushI32 (b : ByteArray) (v : Int) : ByteArray :=
  let u := (Int32.ofInt v).toUInt32
  ((b.push u.toUInt8).push (u >>> 8).toUInt8 |>.push (u >>> 16).toUInt8).push (u >>> 24).toUInt8

def packCell (c : Cell) : Int :=
  c.liquid + c.kind * 256 + (if c.skip then 1024 else 0) + (if c.checking then 2048 else 0) +
    (if c.active then 4096 else 0) + (if c.halfBrick then 8192 else 0) + (if c.actuated then 16384 else 0) +
    c.slope * 32768 + c.type * 262144

structure Out where
  bytes : ByteArray := "LIQ1".toUTF8

def Out.record (o : Out) (tag : String) (cells : Array (Nat × Nat × Int)) (s : Option State)
    (draws : Int := -1) (extra : Int := -1) : Out := Id.run do
  let t := tag.toUTF8
  let mut b := (o.bytes.push t.size.toUInt8).push (t.size >>> 8).toUInt8 ++ t
  b := pushI32 b cells.size
  for (x, y, v) in cells do
    b := pushI32 (pushI32 (pushI32 b x) y) v
  match s with
  | none => b := pushI32 (pushI32 b (-1)) 0
  | some s =>
    b := pushI32 b s.numLiquid
    for i in [:s.numLiquid] do
      let e := s.liquid[i]!
      b := pushI32 (pushI32 (pushI32 (pushI32 b e.x) e.y) e.kill) e.delay
    b := pushI32 b s.numBuffer
    for i in [:s.numBuffer] do
      let (x, y) := s.buffer[i]!
      b := pushI32 (pushI32 b x) y
    let st : List Int := [s.numLiquid, s.wetCounter, s.stuckCount, s.stuckAmount, s.panicCounter, s.numBuffer,
      if s.quickFall then 1 else 0]
    b := pushI32 b st.length
    for v in st do b := pushI32 b v
  b := pushI32 (pushI32 b draws) extra
  return { bytes := b }

def changesOf (cs : Array Change) : Array (Nat × Nat × Int) :=
  cs.filterMap fun c =>
    let a := packCell c.after
    if a != packCell c.before then some (c.x, c.y, a) else none

def stage {α : Type} (r : Runtime) (o : Out) (tag : String) (m : M α) (queue := true) (extra : Int := -1)
    (draws : Int := -1) : α × Runtime × Out :=
  let (a, r) := r.run m
  let (cs, r) := r.takeChanges
  (a, r, o.record tag (changesOf cs) (if queue then some r.liquid else none) draws extra)

/-- `d:x:y` = KillTile, `p:x:y:k` = bucket of liquid kind `k` -/
def parseEdits (s : String) : List (Bool × Int × Int × Nat) :=
  (s.splitOn ",").filterMap fun p => match p.splitOn ":" with
    | ["d", a, b] => do return (true, ← a.toInt?, ← b.toInt?, 0)
    | ["p", a, b, k] => do return (false, ← a.toInt?, ← b.toInt?, ← k.toNat?)
    | ["f", a, b] => do return (true, ← a.toInt?, ← b.toInt?, 1)
    | _ => none

def main (args : List String) : IO UInt32 := do
  match args with
  | wld :: seedS :: outP :: timingP :: ticksS :: rest =>
    let some loaderSeed := seedS.toInt? | IO.eprintln "bad seed"; return 2
    let some ticks := ticksS.toNat? | IO.eprintln "bad ticks"; return 2
    let edits := parseEdits (rest.headD "")
    let bytes ← IO.FS.readBinFile wld
    let t0 ← IO.monoNanosNow
    let terrain ← match OriginalWorld.decode bytes with
      | .ok t => pure t
      | .error e => IO.eprintln e; return 1
    let t1 ← IO.monoNanosNow
    let worldSeed := OriginalWorld.numericSeed terrain.header.seed
    -- raw liquid cells of the file
    let mut raw : Array (Nat × Nat × Int) := #[]
    for x in [:terrain.header.width] do
      let mut start := 0
      for run in terrain.columns[x]! do
        if run.tile.liquid.isSome then
          let v := packCell (Cell.ofTile run.tile)
          for y in [start:run.endY] do raw := raw.push (x, y, v)
        start := run.endY
    let mut o : Out := {}
    o := o.record "raw" raw none
    let hk : Hooks := objectHooks
    let s0 : State := { terrain, rng := UnifiedRandom.seed loaderSeed, cycles := 7, curMaxLiquid := 25000, loading := true }
    let mut r : Runtime := { liquid := s0, hooks := hk }
    let tl0 ← IO.monoNanosNow
    let ((), r1, o1) := stage r o "quickwater" (quickWater hk) (queue := false)
    let tq ← IO.monoNanosNow
    let ((), r2, o2) := stage r1 o1 "watercheck1" (waterCheck hk)
    let tw ← IO.monoNanosNow
    let settle : M Nat := do
      modify fun s => { s with quickSettle := true }
      let mut calls := 0
      while (← get).numLiquid > 0 && calls < 100000 do
        calls := calls + 1
        updateLiquid hk
      return calls
    let (calls, r3a) := r2.run settle
    let (cs3, r3) := r3a.takeChanges
    let o3 := o2.record "settle" (changesOf cs3) (some r3.liquid) (extra := calls)
    let r3 := { r3 with liquid := { r3.liquid with quickSettle := false } }
    let ((), r4a) := r3.run (do waterCheck hk; modify fun s => { s with loading := false })
    let (cs4, r4) := r4a.takeChanges
    let o4 := o3.record "watercheck2" (changesOf cs4) (some r4.liquid) (draws := r4.liquid.draws)
    let tl1 ← IO.monoNanosNow
    -- the one-call API used by the game must leave the same map, queue and buffer as the staged run
    let (rl, _) := Runtime.load terrain 0 (UnifiedRandom.seed loaderSeed) (hooks := hk)
    let (_, rl) := rl.takeChanges
    let sameLoad := rl.liquid.terrain.header == r4.liquid.terrain.header &&
      rl.liquid.terrain.columns == r4.liquid.terrain.columns &&
      rl.liquid.liquid.extract 0 rl.liquid.numLiquid == r4.liquid.liquid.extract 0 r4.liquid.numLiquid &&
      rl.liquid.buffer.extract 0 rl.liquid.numBuffer == r4.liquid.buffer.extract 0 r4.liquid.numBuffer &&
      rl.liquid.overlay.toList.length == r4.liquid.overlay.toList.length
    let loadNotes := r4.liquid.unsupported
    let r4 := { r4 with liquid := { r4.liquid with unsupported := #[] } }
    r := { r4 with liquid := { r4.liquid with rng := UnifiedRandom.seed worldSeed, draws := 0 } }
    o := o4
    let external := (← IO.getEnv "LIQUID_EXTERNAL_EDITS").isSome
    let digCells := edits.filterMap fun (dig, x, y, _) => if dig then some (x.toNat, y.toNat) else none
    let frameEdits := edits.filter fun (dig, _, _, k) => dig && k == 1
    if !frameEdits.isEmpty then
      -- removed outside the liquid step, framed with `adoptEditWithRandom` on a fresh "player" stream
      let cells := frameEdits.map fun (_, x, y, _) => (x.toNat, y.toNat)
      let before := cells.map fun (x, y) => packCell (r.liquid.cell x y)
      let clear (t : OriginalWorld.Terrain) : OriginalWorld.Terrain := cells.foldl (fun t (x, y) =>
        match t.tile? x y with
        | some tile => (t.replaceTile x y { tile with id := none, frame := none, shape := .full, actuated := false }).getD t
        | none => t) t
      let player := UnifiedRandom.seed 777
      let r0 := { r with liquid := { r.liquid with rng := player, draws := 0 } }
      let (_, r1) := r0.adoptEdit clear cells
      let playerDraws := r1.liquid.draws
      let r1 := { r1 with liquid := { r1.liquid with rng := r.liquid.rng, draws := 0 } }
      let (cs, r2) := r1.takeChanges
      r := r2
      let mut cellsOut := changesOf cs
      for ((x, y), b) in cells.zip before do
        let v := packCell (r.liquid.cell x y)
        if v != b && !(cellsOut.any fun (cx, cy, _) => cx == x && cy == y) then cellsOut := cellsOut.push (x, y, v)
      cellsOut := cellsOut.qsort fun (ax, ay, _) (bx, by_, _) => ax < bx || (ax == bx && ay < by_)
      o := o.record "edits" cellsOut (some r.liquid) (draws := playerDraws)
    else if external && edits.all (·.1) then
      -- the digs applied to the run-length map by the caller, then handed over with `adoptEdit`
      let clear (t : OriginalWorld.Terrain) : OriginalWorld.Terrain := digCells.foldl (fun t (x, y) =>
        match t.tile? x y with
        | some tile => (t.replaceTile x y { tile with id := none, frame := none, shape := .full, actuated := false }).getD t
        | none => t) t
      let before := digCells.map fun (x, y) => packCell (r.liquid.cell x y)
      let (_, r') := r.adoptEdit clear digCells
      let (cs, r'') := r'.takeChanges
      r := r''
      -- the caller's own writes are not liquid changes; add them so the record matches the world diff
      let mut cells := changesOf cs
      for ((x, y), b) in digCells.zip before do
        let v := packCell (r.liquid.cell x y)
        if v != b && !(cells.any fun (cx, cy, _) => cx == x && cy == y) then cells := cells.push (x, y, v)
      cells := cells.qsort fun (ax, ay, _) (bx, by_, _) => ax < bx || (ax == bx && ay < by_)
      o := o.record "edits" cells (some r.liquid)
    else
      let ((), r5, o5) := stage r o "edits" (do
        for (dig, x, y, k) in edits do
          if dig then
            modCell x y fun c => { c with id := none, actuated := false, shape := .full, frame := none }
            squareTileFrame hk x y
          else
            modCell x y fun c => { c with liquid := 255, kind := k }
            squareTileFrame hk x y
            addWater hk x y)
      r := r5
      o := o5
    let mut times : Array Nat := #[]
    let mut unsupported : Array String := loadNotes.map ("load " ++ ·)
    for t in [1:ticks + 1] do
      let a ← IO.monoNanosNow
      let r' := { r with liquid := { r.liquid with draws := 0 } }.tick
      let (cs, r'') := r'.takeChanges
      let b ← IO.monoNanosNow
      times := times.push (b - a)
      unsupported := unsupported ++ r''.liquid.unsupported.map (s!"t{t} " ++ ·)
      o := o.record s!"t{t}" (changesOf cs) (some r''.liquid) r''.liquid.draws
      r := { r'' with liquid := { r''.liquid with unsupported := #[] } }
    IO.FS.writeBinFile outP o.bytes
    let sorted := times.qsort (· < ·)
    let pct (p : Nat) : Nat := if sorted.isEmpty then 0 else sorted[min (sorted.size - 1) (sorted.size * p / 100)]!
    let total := times.foldl (· + ·) 0
    let json := s!"\{\"decode_ms\": {(t1 - t0) / 1000000}, \"load_liquids_ms\": {(tl1 - tl0) / 1000000}, " ++
      s!"\"runtime_load_equals_staged\": {sameLoad}, \"quickwater_ms\": {(tq - tl0) / 1000000}, \"watercheck1_ms\": {(tw - tq) / 1000000}, \"settle_and_watercheck2_ms\": {(tl1 - tw) / 1000000}, " ++
      s!"\"settle_calls\": {calls}, \"loader_draws\": {r4.liquid.draws}, \"ticks\": {times.size}, " ++
      s!"\"tick_us_median\": {pct 50 / 1000}, \"tick_us_p95\": {pct 95 / 1000}, \"tick_us_max\": {pct 100 / 1000}, " ++
      s!"\"tick_us_mean\": {if times.isEmpty then 0 else total / times.size / 1000}, " ++
      s!"\"overlay_cells_end\": {r.liquid.overlay.size}, \"unsupported\": {(unsupported.toList.take 20).map (fun s => s.quote)}}"
    IO.FS.writeFile timingP json
    return 0
  | _ => IO.eprintln "usage: liquid-int WORLD.wld LOADER_SEED OUT.liq TIMING.json TICKS [d:x:y,p:x:y:kind,...]"; return 2
