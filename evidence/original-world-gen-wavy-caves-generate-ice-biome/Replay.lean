import Lean.Data.Json
import Lean4Terria.OriginalWorldGenWavyCavesGenerateIceBiome

/-!
Replay driver for `Lean4Terria.OriginalWorldGenWavyCavesGenerateIceBiome`. Each corpus record is one native world:
`in.w0` (after the real passes 000..013) → Wavy Caves → `out.w1` → Generate Ice Biome → `out.w2`.

* Pass 015 runs on the NATIVE `out.w1` and is compared over the whole map (per-column RLE of all nine tile fields), the
  `GenVars` snow arrays / `snowTop` / `snowBottom` and two draws after the pass.
* Pass 014 runs on `in.w0` with the callee `killTile` replaced by an ORACLE: it checks that the pass issues exactly the recorded
  `WorldGen.KillTile` calls in the recorded order (`out.kills`: x, first y, run length of consecutive-y calls; `out.killCount`),
  returns the genRand samples each call consumed (`out.killDraws`), and then the generator is compared by two draws
  (`out.rand14`). When the pass is a no-op (not dontStarve / skyblock) the world must equal `out.w1` exactly. When it is live the
  world effect of KillTile (+ TileFrame) is not ported (declared hole): the replay only checks that every cell that changed lies
  within `frameRadius` of a killed cell and that every killed cell that was active is inactive afterwards.
-/
open Lean Lean4Terria.OriginalWorldGenWavyCavesGenerateIceBiome
open Lean4Terria.OriginalWorldGenTerrain (Fault Tile World)
open Lean4Terria.OriginalWorldGenPlan (UnifiedRandom)

def jInt (j : Json) (k : String) : Int := ((j.getObjValD k).getInt?.toOption).getD 0
def jI32 (j : Json) (k : String) : Int32 := Int32.ofInt (jInt j k)
def jBool (j : Json) (k : String) : Bool := ((j.getObjValD k).getBool?.toOption).getD false
def jF (j : Json) (k : String) : Float := Float.ofBits (UInt64.ofNat (jInt j k).toNat)
def jStr (j : Json) (k : String) : String := ((j.getObjValD k).getStr?.toOption).getD ""
def jArr (j : Json) (k : String) : Array Json := ((j.getObjValD k).getArr?.toOption).getD #[]
def jI32s (j : Json) (k : String) : Array Int32 := (jArr j k).map fun v => Int32.ofInt ((v.getInt?.toOption).getD 0)
def jInts (j : Json) (k : String) : Array Int := (jArr j k).map fun v => (v.getInt?.toOption).getD 0

/-- Chebyshev distance within which a changed cell must lie of a killed cell (KillTile clears the cell and `SquareTileFrame`s
its 3×3 neighbourhood; cascades are not expected in pre-structure terrain). -/
def frameRadius : Nat := 3

def parseWavyEnv (j : Json) : WavyEnv :=
  { maxTilesX := jI32 j "maxTilesX", maxTilesY := jI32 j "maxTilesY", worldSurface := jF j "worldSurface",
    denyAll := jBool j "denyAll", dontStarve := jBool j "dontStarve", remixWorld := jBool j "remixWorld", nanToInt := jI32 j "nanToInt" }

def parseIceEnv (j : Json) : IceEnv :=
  { maxTilesY := jI32 j "maxTilesY", worldSurface := jF j "worldSurface", lavaLine := jI32 j "lavaLine",
    snowOriginLeft := jI32 j "snowOriginLeft", snowOriginRight := jI32 j "snowOriginRight",
    dungeonSide := jI32 j "dungeonSide", dungeonSideRight := jI32 j "dungeonSideRight",
    denyAll := jBool j "denyAll", remixWorldGen := jBool j "remixWorldGen", nanToInt := jI32 j "nanToInt" }

/-- One run `n,type,wall,liquid,sTH,bTH,bTH2,bTH3,fx,fy`. -/
def parseRun (s : String) : Option (Nat × Tile) :=
  match s.splitOn "," |>.map String.toInt? with
  | [some n, some ty, some wl, some lq, some sth, some b1, some b2, some b3, some fx, some fy] =>
    some (n.toNat, { type := UInt16.ofNat ty.toNat, wall := UInt16.ofNat wl.toNat, liquid := UInt8.ofNat lq.toNat,
                     sTileHeader := UInt16.ofNat sth.toNat, bTileHeader := UInt8.ofNat b1.toNat, bTileHeader2 := UInt8.ofNat b2.toNat,
                     bTileHeader3 := UInt8.ofNat b3.toNat, frameX := Int16.ofInt fx, frameY := Int16.ofInt fy })
  | _ => none

def decodeWorld (cols : Array Json) (w h : Nat) : Except String World := do
  let mut tiles : Array Tile := Array.mkEmpty (w * h)
  if cols.size != w then throw s!"world has {cols.size} columns, expected {w}"
  for c in cols do
    let s := (c.getStr?.toOption).getD ""
    let mut n := 0
    for r in s.splitOn ";" do
      if r.isEmpty then continue
      match parseRun r with
      | none => throw s!"bad run {r}"
      | some (k, t) =>
        for _ in [0:k] do tiles := tiles.push t
        n := n + k
    if n != h then throw s!"column has {n} tiles, expected {h}"
  return { width := Int32.ofNat w, height := Int32.ofNat h, tiles, maxTilesX := Int32.ofNat w, maxTilesY := Int32.ofNat h }

def encodeColumn (w : World) (x : Nat) : String := Id.run do
  let h := w.height.toInt.toNat
  let mut out := ""
  let mut n := 0
  let mut prev : Tile := default
  for y in [0:h] do
    let t := w.tiles[x * h + y]!
    if n > 0 && t != prev then
      out := out ++ runStr n prev
      n := 0
    prev := t
    n := n + 1
  if n > 0 then out := out ++ runStr n prev
  return out
where
  runStr (n : Nat) (t : Tile) : String :=
    s!"{n},{t.type},{t.wall},{t.liquid},{t.sTileHeader},{t.bTileHeader},{t.bTileHeader2},{t.bTileHeader3},{t.frameX},{t.frameY};"

def compareWorld (label : String) (w : World) (cols : Array Json) : Except String Unit := do
  let mut bad : Array Nat := #[]
  let mut first := ""
  for x in [0:w.width.toInt.toNat] do
    let want := ((cols[x]!).getStr?.toOption).getD ""
    let got := encodeColumn w x
    if got != want then
      if bad.isEmpty then first := s!"Lean {got.take 400} native {want.take 400}"
      bad := bad.push x
  unless bad.isEmpty do
    throw s!"{label}: {bad.size} columns differ, first {bad[0]!} (also {bad.toList.take 12}): {first}"

def fault (label : String) : Except Fault α → Except String α
  | .ok v => .ok v
  | .error f => .error s!"{label}: Lean faulted {repr f}"

/-- Two draws `Next(2^30)` after the pass, as the probe's `RandAfter` does. -/
def twoDraws (label : String) (r : UnifiedRandom) (want : Array Int) : Except String Unit := do
  let (a, r1) ← fault label (Lean4Terria.OriginalWorldGenTerrain.nextMax r (1073741824 : Int32))
  let (b, _) ← fault label (Lean4Terria.OriginalWorldGenTerrain.nextMax r1 (1073741824 : Int32))
  unless want.size == 2 && a.toInt == want[0]! && b.toInt == want[1]! do
    throw s!"{label}: RNG after Lean {a} {b} native {want}"

/-- The KillTile oracle: the recorded call sequence. -/
structure Oracle where
  kills : Array Int          -- flat x, y0, len
  draws : Array Int          -- flat callIndex, samples
  trip : Nat := 0            -- current triple
  off : Nat := 0             -- calls already consumed in that triple
  idx : Nat := 0             -- global call index
  dpos : Nat := 0            -- cursor in draws
  seen : Array (Int32 × Int32) := #[]

abbrev R := StateT Oracle (Except Fault)

def killOracle (x y : Int32) : R Nat := do
  let o ← get
  let t := o.trip * 3
  if t + 2 ≥ o.kills.size then
    throw (.callee "KillTile" s!"call #{o.idx} ({x},{y}) is beyond the {o.idx} recorded calls")
  let ex := o.kills[t]!
  let y0 := o.kills[t + 1]!
  let len := o.kills[t + 2]!.toNat
  let ey := y0 + (o.off : Int)
  unless x.toInt == ex && y.toInt == ey do
    throw (.callee "KillTile" s!"call #{o.idx}: Lean ({x},{y}) native ({ex},{ey})")
  let (trip', off') := if o.off + 1 == len then (o.trip + 1, 0) else (o.trip, o.off + 1)
  let d : Nat :=
    if o.dpos + 1 < o.draws.size && o.draws[o.dpos]! == (o.idx : Int) then (o.draws[o.dpos + 1]!).toNat else 0
  let dpos' := if d > 0 then o.dpos + 2 else o.dpos
  set { o with trip := trip', off := off', idx := o.idx + 1, dpos := dpos', seen := o.seen.push (x, y) }
  pure d

def active (t : Tile) : Bool := (t.sTileHeader &&& 32) != 0

/-- World-effect plausibility of a live Wavy Caves pass: changed cells near killed cells; killed active cells became inactive. -/
def checkKillEffect (w0 w1 : World) (seen : Array (Int32 × Int32)) : Except String Unit := do
  let w := w0.width.toInt.toNat
  let h := w0.height.toInt.toNat
  let mut near : Array Bool := Array.replicate (w * h) false
  let r : Int := frameRadius
  for (x, y) in seen do
    for dx in [0:2 * frameRadius + 1] do
      for dy in [0:2 * frameRadius + 1] do
        let cx := x.toInt + (dx : Int) - r
        let cy := y.toInt + (dy : Int) - r
        if cx ≥ 0 && cy ≥ 0 && cx < w && cy < h then near := near.set! (cx.toNat * h + cy.toNat) true
  let mut bad := 0
  let mut first := ""
  for i in [0:w * h] do
    if w0.tiles[i]! != w1.tiles[i]! && !near[i]! then
      if bad == 0 then first := s!"cell ({i / h},{i % h})"
      bad := bad + 1
  unless bad == 0 do throw s!"Wavy Caves: {bad} changed cells lie farther than {frameRadius} from every KillTile call, first {first}"
  let mut stuck := 0
  let mut firstStuck := ""
  for (x, y) in seen do
    let i := x.toInt.toNat * h + y.toInt.toNat
    if active w0.tiles[i]! && active w1.tiles[i]! then
      if stuck == 0 then firstStuck := s!"({x},{y})"
      stuck := stuck + 1
  unless stuck == 0 do throw s!"Wavy Caves: {stuck} killed cells are still active, first {firstStuck}"

def checkOne (rec : Json) : Except String Unit := do
  let i := rec.getObjValD "in"
  let out := rec.getObjValD "out"
  if out.isNull then throw s!"native threw {jStr rec "throws"} {jStr rec "throwsAt"}"
  let env := i.getObjValD "env"
  let wavyEnv := parseWavyEnv env
  let iceEnv := parseIceEnv env
  let seed := Int32.ofInt (jInt i "seed")
  let w := (jInt i "w").toNat
  let h := (jInt i "h").toNat
  let w0 ← decodeWorld (jArr i "w0") w h
  -- pass 014 Wavy Caves with the recorded KillTile oracle
  let orc : Oracle := { kills := jInts out "kills", draws := jInts out "killDraws" }
  let callees : Callees R := { killTile := killOracle }
  let (rng14, orc') ← fault "Wavy Caves" ((wavyCaves callees wavyEnv (UnifiedRandom.create seed)).run orc)
  unless orc'.idx == (jInt out "killCount").toNat do
    throw s!"Wavy Caves: Lean issued {orc'.idx} KillTile calls, native {jInt out "killCount"}"
  unless orc'.trip * 3 == orc'.kills.size && orc'.off == 0 do throw s!"Wavy Caves: recorded call sequence not fully consumed"
  unless orc'.dpos == orc'.draws.size do throw s!"Wavy Caves: recorded draw list not fully consumed"
  twoDraws "Wavy Caves" rng14 (jInts out "rand14")
  let w1same := jBool out "w1Same"
  let w1 ← if w1same then pure w0 else decodeWorld (jArr out "w1") w h
  if orc'.idx == 0 then
    unless w1same do throw "Wavy Caves: no KillTile call but the native world changed"
  else checkKillEffect w0 w1 orc'.seen
  -- pass 015 Generate Ice Biome on the native Wavy Caves snapshot
  let gv : IceVars := { snowTop := 0, snowBottom := jI32 env "snowBottom", snowMinX := jI32s env "snowMinX", snowMaxX := jI32s env "snowMaxX" }
  let (w2, rng15, gv2) ← fault "Generate Ice Biome" (generateIceBiome iceEnv w1 (UnifiedRandom.create seed) gv)
  compareWorld "Generate Ice Biome world" w2 (jArr out "w2")
  let a := out.getObjValD "after15"
  let mut bad : List String := []
  if iceEnv.denyAll then
    pure ()
  else
    unless gv2.snowTop == jI32 a "snowTop" do bad := bad ++ [s!"snowTop Lean {gv2.snowTop} native {jI32 a "snowTop"}"]
  unless gv2.snowBottom == jI32 a "snowBottom" do bad := bad ++ [s!"snowBottom Lean {gv2.snowBottom} native {jI32 a "snowBottom"}"]
  unless gv2.snowMinX == jI32s a "snowMinX" do bad := bad ++ ["snowMinX arrays differ"]
  unless gv2.snowMaxX == jI32s a "snowMaxX" do bad := bad ++ ["snowMaxX arrays differ"]
  unless bad.isEmpty do throw s!"Generate Ice Biome: {bad}"
  twoDraws "Generate Ice Biome" rng15 (jInts out "rand15")

/-- One corpus line at a time (the records are tens of MB each). -/
def main (args : List String) : IO UInt32 := do
  for path in args do
    let child ← IO.Process.spawn { cmd := "/usr/bin/gzip", args := #["-dcf", "--", path], stdout := .piped }
    let mut n := 0
    repeat
      let line ← child.stdout.getLine
      if line.isEmpty then break
      if line.all Char.isWhitespace then continue
      let rec ← IO.ofExcept (Json.parse line)
      match checkOne rec with
      | .ok _ => n := n + 1
      | .error e =>
        let ri := jInt rec "i"
        IO.eprintln s!"FIRST MISMATCH record {ri}: {e}; input seed {jInt (rec.getObjValD "in") "seed"}"
        return 1
    let rc ← child.wait
    if rc != 0 then
      IO.eprintln s!"gzip failed with {rc} on {path}"
      return 1
    IO.println s!"PASS cases {n}"
  return 0
