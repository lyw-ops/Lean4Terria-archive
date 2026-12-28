import Lean.Data.Json
import Lean4Terria.OriginalWorldGenDunesOceanSand

/-!
Replay driver for `Lean4Terria.OriginalWorldGenDunesOceanSand`. Each corpus record is one native world:
`in.w0` (after the real Terrain pass) → Dunes → `out.w1` → Ocean Sand → `out.w2`. Pass 001 runs on `in.w0`; pass 002 runs on the
NATIVE `out.w1` with the native `out.after1` generator-visible state. Both results are compared over the whole map
(per-column RLE of all nine tile fields), `GenVars` Pyr arrays, the structure list and two draws after the pass.
-/
open Lean Lean4Terria.OriginalWorldGenDunesOceanSand
open Lean4Terria.OriginalWorldGenTerrain (Fault Tile World)
open Lean4Terria.OriginalWorldGenPlan (UnifiedRandom)

def jInt (j : Json) (k : String) : Int := ((j.getObjValD k).getInt?.toOption).getD 0
def jI32 (j : Json) (k : String) : Int32 := Int32.ofInt (jInt j k)
def jBool (j : Json) (k : String) : Bool := ((j.getObjValD k).getBool?.toOption).getD false
def jF (j : Json) (k : String) : Float := Float.ofBits (UInt64.ofNat (jInt j k).toNat)
def jStr (j : Json) (k : String) : String := ((j.getObjValD k).getStr?.toOption).getD ""
def jArr (j : Json) (k : String) : Array Json := ((j.getObjValD k).getArr?.toOption).getD #[]

def parseRange (j : Json) : GenRange := ⟨jI32 j "min", jI32 j "max", jI32 j "scaleWith"⟩

def parseEnv (j : Json) : Env :=
  { maxTilesX := jI32 j "maxTilesX", maxTilesY := jI32 j "maxTilesY", worldSurface := jF j "worldSurface", rockLayer := jF j "rockLayer",
    jungleOriginX := jI32 j "jungleOriginX", snowOriginLeft := jI32 j "snowOriginLeft", snowOriginRight := jI32 j "snowOriginRight",
    leftBeachEnd := jI32 j "leftBeachEnd", rightBeachStart := jI32 j "rightBeachStart",
    denyAll := jBool j "denyAll", noSurface := jBool j "noSurface", dualDungeons := jBool j "dualDungeons",
    surfaceIsDesert := jBool j "surfaceIsDesert", drunk := jBool j "drunk", nanToInt := jI32 j "nanToInt" }

def parseConfig (j : Json) : Config :=
  { count := parseRange (j.getObjValD "count"), chanceOfPyramid := jF j "chanceOfPyramid",
    singleDunesWidth := parseRange (j.getObjValD "singleDunesWidth"), heightScale := jF j "heightScale" }

def parsePyr (num : Json) (xs ys : Json) : Pyr :=
  let arr (j : Json) : Array Int32 := ((j.getArr?.toOption).getD #[]).map fun v => Int32.ofInt ((v.getInt?.toOption).getD 0)
  ⟨Int32.ofInt ((num.getInt?.toOption).getD 0), arr xs, arr ys⟩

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

def advance (r : UnifiedRandom) : Nat → UnifiedRandom
  | 0 => r
  | k + 1 => advance (r.next).2 k

def callees (ticks : Array Json) : Callees where
  setupDungeonGenVarVariables cur r :=
    match ticks[cur.toInt.toNat]? with
    | some t => pure (advance r (((t.getInt?.toOption).getD 0).toNat))
    | none => .error (.callee "SetupDungeonGenVarVariables" s!"no measured draw count for dungeon {cur}")

def checkAfter (label : String) (st : State) (a : Json) : Except String Unit := do
  let wantPyr := parsePyr (a.getObjValD "numPyr") (a.getObjValD "pyrX") (a.getObjValD "pyrY")
  let wantRects := (jArr a "structures").map fun j => (j.getStr?.toOption).getD ""
  let gotRects := st.structures.map fun r => s!"{r.x},{r.y},{r.w},{r.h}"
  let ex (r : UnifiedRandom) : Except Fault (Int32 × UnifiedRandom) := Lean4Terria.OriginalWorldGenTerrain.nextMax r (1073741824 : Int32)
  let (r1, r2) ← match ex st.rng with
    | .error f => throw s!"{label}: {repr f}"
    | .ok (r1, r') =>
      match ex r' with
      | .error f => throw s!"{label}: {repr f}"
      | .ok (r2, _) => pure (r1, r2)
  let mut bad : List String := []
  unless st.pyr.num == wantPyr.num && st.pyr.x == wantPyr.x && st.pyr.y == wantPyr.y do
    bad := bad ++ [s!"Pyr Lean {repr st.pyr} native {repr wantPyr}"]
  unless gotRects == wantRects do bad := bad ++ [s!"structures Lean {gotRects} native {wantRects}"]
  unless r1.toInt == jInt a "rand1" && r2.toInt == jInt a "rand2" do
    bad := bad ++ [s!"RNG after Lean {r1} {r2} native {jInt a "rand1"} {jInt a "rand2"}"]
  unless bad.isEmpty do throw s!"{label}: {bad}"

def fault (label : String) : Except Fault α → Except String α
  | .ok v => .ok v
  | .error f => .error s!"{label}: Lean faulted {repr f}"

def checkOne (rec : Json) : Except String Unit := do
  let i := rec.getObjValD "in"
  let out := rec.getObjValD "out"
  if out.isNull then throw s!"native threw {jStr rec "throws"} {jStr rec "throwsAt"}"
  let e := parseEnv (i.getObjValD "env")
  let cfg := parseConfig (i.getObjValD "config")
  let clouds : Array Bool := ((jStr i "clouds").toList.map (· == '1')).toArray
  let seed := Int32.ofInt (jInt i "seed")
  let w := (jInt i "w").toNat
  let h := (jInt i "h").toNat
  let c := callees (jArr i "setupTicks")
  -- pass 001 on the native Terrain snapshot
  let w0 ← decodeWorld (jArr i "w0") w h
  let st0 : State := { world := w0, rng := UnifiedRandom.create seed, structures := #[],
                       pyr := parsePyr (i.getObjValD "env" |>.getObjValD "numPyr") (i.getObjValD "env" |>.getObjValD "pyrX") (i.getObjValD "env" |>.getObjValD "pyrY") }
  let st1 ← fault "Dunes" (dunes c e cfg clouds st0)
  checkAfter "Dunes" st1 (out.getObjValD "after1")
  compareWorld "Dunes world" st1.world (jArr out "w1")
  -- pass 002 on the native Dunes snapshot
  let a1 := out.getObjValD "after1"
  let w1 ← decodeWorld (jArr out "w1") w h
  let st2 : State := { world := w1, rng := UnifiedRandom.create seed, structures := ((jArr a1 "structures").map fun j =>
                         match ((j.getStr?.toOption).getD "").splitOn "," |>.map String.toInt? with
                         | [some a, some b, some c, some d] => ⟨Int32.ofInt a, Int32.ofInt b, Int32.ofInt c, Int32.ofInt d⟩
                         | _ => default),
                       pyr := parsePyr (a1.getObjValD "numPyr") (a1.getObjValD "pyrX") (a1.getObjValD "pyrY") }
  let st3 ← fault "Ocean Sand" (oceanSand e st2)
  checkAfter "Ocean Sand" st3 (out.getObjValD "after2")
  compareWorld "Ocean Sand world" st3.world (jArr out "w2")

def checkLerp (rec : Json) : Except String Nat := do
  let mut n := 0
  for s in jArr (rec.getObjValD "out") "lerp" do
    match (s.getArr?.toOption).getD #[] |>.map (fun v => UInt64.ofNat ((v.getInt?.toOption).getD 0).toNat) with
    | #[a, b, t, r] =>
      let got := (lerpD (Float.ofBits a) (Float.ofBits b) (Float.ofBits t)).toBits
      unless got == r do throw s!"Vector2D.Lerp sample {n}: Lean {got} native {r}"
      n := n + 1
    | _ => throw "bad lerp sample"
  return n

def main (args : List String) : IO UInt32 := do
  for path in args do
    let lines := (← IO.Process.output { cmd := "/usr/bin/gzip", args := #["-dcf", "--", path] }).stdout.splitOn "\n"
    let mut n := 0
    let mut lerps := 0
    for line in lines do
      if line.all Char.isWhitespace then continue
      let rec ← IO.ofExcept (Json.parse line)
      match (do let k ← checkLerp rec; checkOne rec; pure k : Except String Nat) with
      | .ok k => n := n + 1; lerps := lerps + k
      | .error e =>
        let ri := jInt rec "i"
        IO.eprintln s!"FIRST MISMATCH record {ri}: {e}; input seed {jInt (rec.getObjValD "in") "seed"}"
        return 1
    IO.println s!"PASS cases {n} lerp {lerps}"
  return 0
