import Lean4Terria.OriginalTileLightSources
import Std.Data.HashMap

/-! Replay of a native SourcesProbe corpus against the Lean transcription (bit comparison).
Usage: `replay CORPUS [MAX_FAILURE_LINES]`.  Prints per-method/family counts and failures. -/

open Lean4Terria.OriginalTileLightSources
open Lean4Terria.OriginalLightMap (Vector3 FastRandom)

/-! ## `Terraria.Utilities.UnifiedRandom` (driver-only observer of `Main.rand`; CIL tokens
100669663 `.ctor(int)`, 100669664 `SetSeed`, 100669666 `InternalSample`, 100669665 `Sample`). -/
structure URand where
  seeds : Array Int32
  inext : UInt32

def URand.ofSeed (seed : Int32) : URand := Id.run do
  let mut a : Array Int32 := Array.replicate 56 0
  let maxv : Int32 := 2147483647
  let num3 : Int32 := if seed == -2147483648 then maxv else (if seed < 0 then -seed else seed)
  let mut num2 : Int32 := 161803398 - num3
  a := a.set! 55 num2
  let mut num : Int32 := 1
  for i in [1:55] do
    let idx := (21 * i) % 55
    a := a.set! idx num
    num := num2 - num
    if num < 0 then num := num + maxv
    num2 := a[idx]!
  for _ in [1:5] do
    for j in [1:56] do
      a := a.set! j (a[j]! - a[1 + (j + 30) % 55]!)
      if a[j]! < 0 then a := a.set! j (a[j]! + maxv)
  return ⟨a, 0⟩

def URand.nextDouble (r : URand) : Float × URand :=
  let n : UInt32 := if r.inext + 1 > 55 then 1 else r.inext + 1
  let m : UInt32 := if n + 21 > 55 then n + 21 - 55 else n + 21
  let v : Int32 := r.seeds[n.toNat]! - r.seeds[m.toNat]!
  let v := if v == 2147483647 then v - 1 else v
  let v := v + ((v >>> 31) &&& 2147483647)
  (v.toFloat * 4.656612875245797E-10, ⟨r.seeds.set! n.toNat v, n⟩)

/-! ## Parsing -/

def hexNat (s : String) : Nat :=
  s.foldl (fun acc c =>
    let d := if c.isDigit then c.toNat - '0'.toNat
      else if 'A' ≤ c ∧ c ≤ 'F' then c.toNat - 'A'.toNat + 10
      else c.toNat - 'a'.toNat + 10
    acc * 16 + d) 0

def f32h (s : String) : Float32 := Float32.ofBits (hexNat s).toUInt32
def f64h (s : String) : Float := Float.ofBits (hexNat s).toUInt64
def int (s : String) : Int32 := (s.toInt?.getD 0).toInt32
def bool01 (s : String) : Bool := s == "1"

structure Header where
  tables : List (String × Array Bool) := []
  liquidAlpha : Array Float32 := #[]
  cageRows : Nat := 0
  cageCols : Nat := 0
  cage : Array UInt8 := #[]

def Header.table (h : Header) (n : String) : Array Bool := (h.tables.lookup n).getD #[]

def parseHeader (h : Header) (line : String) : Header :=
  match line.splitOn " " with
  | ["H", "liquidAlpha", _, data] => { h with liquidAlpha := (data.splitOn ",").toArray.map f32h }
  | ["H", "jellyfishCageMode", dims, data] =>
    match dims.splitOn "x" with
    | [r, c] => { h with cageRows := r.toNat!, cageCols := c.toNat!,
                         cage := (data.splitOn ",").toArray.map (fun s => s.toNat!.toUInt8) }
    | _ => h
  | ["H", name, _, bits] => { h with tables := (name, bits.toList.toArray.map (· == '1')) :: h.tables }
  | _ => h

def parseTile (ws : List String) : Tile :=
  match ws with
  | [ty, wa, li, s, b, b2, b3, fx, fy] =>
    { type := ty.toNat!.toUInt16, wall := wa.toNat!.toUInt16, liquid := li.toNat!.toUInt8,
      sTileHeader := s.toNat!.toUInt16, bTileHeader := b.toNat!.toUInt8, bTileHeader2 := b2.toNat!.toUInt8,
      bTileHeader3 := b3.toNat!.toUInt8, frameX := (int fx).toInt16, frameY := (int fy).toInt16 }
  | _ => default

def mkContext (h : Header) (ws : Array String) : Context :=
  let mask : Lean4Terria.OriginalTileLightMask.Context :=
    { tileBlockLight := h.table "tileBlockLight", crackedBricks := h.table "crackedBricks",
      drawInvisibleWalls := bool01 ws[21]! }
  { tileLighted := h.table "tileLighted", tileNoSunLight := h.table "tileNoSunLight",
    wallLight := h.table "wallLight", allowLightInWater := h.table "allowLightInWater",
    tileSolid := h.table "tileSolid", tileSolidTop := h.table "tileSolidTop", mask,
    liquidAlpha := h.liquidAlpha.set! 13 (f32h ws[23]!),
    jellyfishCageRows := h.cageRows, jellyfishCageCols := h.cageCols, jellyfishCageMode := h.cage,
    cageFrames := int ws[22]!, worldSurface := f64h ws[15]!, maxTilesX := int ws[16]!, maxTilesY := int ws[17]!,
    tileColor := ⟨ws[18]!.toNat!.toUInt8, ws[19]!.toNat!.toUInt8, ws[20]!.toNat!.toUInt8, 255⟩,
    mouseTextColor := ws[0]!.toNat!.toUInt8, discoR := int ws[1]!, discoG := int ws[2]!, discoB := int ws[3]!,
    demonTorch := f32h ws[4]!, globalTimeWrappedHourly := f32h ws[5]!, timeForVisualEffects := f64h ws[6]!,
    dayTime := bool01 ws[7]!, time := f64h ws[8]!, raining := bool01 ws[9]!,
    sundialCooldown := int ws[10]!, moondialCooldown := int ws[11]!, shimmerDarken := f32h ws[12]!,
    netMode := int ws[13]!, myPlayer := int ws[14]! }

def mkGrid (ws : List String) : Grid :=
  match ws with
  | w :: h :: _n :: rest =>
    let width := int w
    let height := int h
    let rec cells : List String → List ((Int32 × Int32) × Tile)
      | x :: y :: a :: b :: c :: d :: e :: f :: g :: i :: j :: more =>
        ((int x, int y), parseTile [a, b, c, d, e, f, g, i, j]) :: cells more
      | _ => []
    let cs := cells rest
    fun x y =>
      if x < 0 || y < 0 || x >= width || y >= height then .error .indexOutOfRange
      else .ok ((cs.find? (fun p => p.1 == (x, y))).map (·.2))
  | _ => fun _ _ => .error .indexOutOfRange

def bitsHex32 (f : Float32) : String :=
  let s := String.ofList (Nat.toDigits 16 f.toBits.toNat) |>.toUpper
  String.ofList (List.replicate (8 - s.length) '0') ++ s
def bitsHex64 (n : UInt64) : String :=
  let s := String.ofList (Nat.toDigits 16 n.toNat) |>.toUpper
  String.ofList (List.replicate (16 - s.length) '0') ++ s

def faultName : Fault → String
  | .nullReference => "System.NullReferenceException"
  | .indexOutOfRange => "System.IndexOutOfRangeException"
  | .divideByZero => "System.DivideByZeroException"
  | .arithmeticOverflow => "System.OverflowException"
  | .runtimeDependentConversion => "RUNTIME-DEPENDENT-CONVERSION"
  | .mainRandNullTimeSeeded => "MAIN-RAND-NULL-TIME-SEEDED"

def randNext (r : MainRand URand) : String :=
  match r.state with
  | none => "N"
  | some s => bitsHex64 (r.nextDouble s).1.toBits

/-- Branch-family coverage keys of one call (computed with the module's own public pieces). -/
def coverage (ctx : Context) (grid : Grid) (method : String) (tile? : Option Tile) (x y : Int32) (light : Vector3) : List String :=
  match method, tile? with
  | "T", some t =>
    let fx := t.frameX.toInt32
    let fy := t.frameY.toInt32
    let lit := (ctx.tileLighted[t.type.toNat]?).getD false
    let idx (n : String) (size : Nat) (i : Int32) : String :=
      if i < 0 || i.toNatClampNeg ≥ size then s!"{n}[default]" else s!"{n}[{i}]"
    let sw := if !lit then [] else match t.type.toNat with
      | 93 => if fx == 0 then [idx "lamp" 64 (fy / 54 - 1)] else []
      | 33 => if fx == 0 then [idx "candle" 64 (fy / 22)] else []
      | 100 | 173 => if fx < 36 then [idx "candelabra" 64 (fy / 36 - 1)] else []
      | 34 => if fx % 108 < 54 then [idx "chandelier" 64 (fy / 54 + 37 * (fx / 108) - 7)] else []
      | 42 => if fx == 0 then [idx "lantern" 71 (fy / 36)] else []
      | 4 => if fx < 66 then [s!"torch[{fy / 22}]"] else []
      | _ => []
    let paint := match tileSwitch ctx grid t x y ⟨0⟩ light with
      | .ok (L, _, _) => if L.paint then [if t.color != 0 then "paint-override" else "paint-flag-unpainted"] else []
      | .error _ => []
    (if lit then [s!"type{t.type}"] else ["unlit"]) ++ sw ++ paint
  | "W", some t => [s!"wall{t.wall}"] ++ (if t.wallColor != 0 then ["wallColor"] else [])
  | "S", some t =>
    let inWater := t.active && (ctx.allowLightInWater[t.type.toNat]?).getD false
    let open_ := match skyOpen ctx grid t x y (t.invisibleBlock && !ctx.mask.drawInvisibleWalls) with
      | .ok b => s!"open={b}" | .error _ => "open=fault"
    let liq := if t.liquid >= 200 then "liquid>=200" else "liquid<200"
    let tint := if (t.wall >= 88 && t.wall <= 93) || t.wall == 241 then [s!"tint{t.wall}"] else []
    [if inWater then "allowLightInWater" else open_, liq] ++ tint
  | "H", some t =>
    let open_ := match skyOpen ctx grid t x y false with | .ok b => s!"open={b}" | .error _ => "open=fault"
    let tint := if (t.wall >= 88 && t.wall <= 93) || t.wall == 241 then [s!"tint{t.wall}"] else []
    [open_] ++ tint
  | "L", some t => [if t.liquid == 0 then "dry" else if t.lava then "lava" else if t.shimmer then "shimmer" else if t.honey then "honey" else "water"]
  | "G", _ =>
    let surface := match convI4F64 ctx.worldSurface with | .ok s => s | .error _ => 0
    [if y <= surface then "surface" else if y > ctx.underworldLayer then "hell" else "middle"]
  | _, _ => []

/-- Lean outcome rendered in the corpus' output syntax. -/
def leanOutcome (h : Header) (line : String) : Except String (String × String × String × List String) := do
  let parts := (line.splitOn " | ").toArray
  if parts.size != 5 then throw "bad line"
  let head := (parts[0]!.splitOn " ").toArray
  let method := head[2]!
  let family := head[3]!
  let ctx := mkContext h (parts[1]!.splitOn " ").toArray
  let grid := mkGrid (parts[2]!.splitOn " ")
  let inp := (parts[3]!.splitOn " ").toArray
  let x := int inp[0]!
  let y := int inp[1]!
  let (tile?, k) := if inp[2]! == "-" then ((none : Option Tile), 3)
    else (some (parseTile (inp.extract 2 11).toList), 11)
  let light : Vector3 := ⟨f32h inp[k]!, f32h inp[k+1]!, f32h inp[k+2]!⟩
  let rseed : FastRandom := ⟨(hexNat inp[k+3]!).toUInt64⟩
  let rand : MainRand URand :=
    { state := if inp[k+4]! == "N" then none else some (URand.ofSeed (int inp[k+4]!)),
      nextDouble := URand.nextDouble }
  let scanner : Scanner := ⟨⟨(hexNat inp[k+5]!).toUInt64⟩⟩
  let tile := tile?.getD default
  let okStr (v : Vector3) (r : FastRandom) (rand : MainRand URand) (sc : Scanner) :=
    s!"ok {bitsHex32 v.x} {bitsHex32 v.y} {bitsHex32 v.z} {bitsHex64 r.seed} {randNext rand} {bitsHex64 sc.random.seed}"
  let errStr (f : Fault) := s!"err {faultName f} {randNext rand} {bitsHex64 scanner.random.seed}"
  let out := match method with
    | "T" => match applyTileLight ctx grid tile x y rseed light with
      | .ok (r, v) => okStr v r rand scanner | .error f => errStr f
    | "W" => match applyWallLight ctx tile rseed light with
      | .ok (r, v) => okStr v r rand scanner | .error f => errStr f
    | "S" => match applySurfaceLight ctx grid rand tile x y light with
      | .ok (v, rand') => okStr v rseed rand' scanner
      | .error .mainRandNullTimeSeeded => errStr .mainRandNullTimeSeeded
      | .error f =>
        -- natively the draw happens last in the method; a fault means no draw was consumed
        errStr f
    | "H" => match applyHellLight ctx grid tile x y light with
      | .ok v => okStr v rseed rand scanner | .error f => errStr f
    | "L" => okStr (applyLiquidLight ctx tile light) rseed rand scanner
    | "G" =>
      let cl := getTileLight ctx grid scanner rand x y
      match cl.result with
      | .ok (v, _) => okStr v rseed cl.rand scanner
      | .error f => s!"err {faultName f} {randNext cl.rand} {bitsHex64 scanner.random.seed}"
    | _ => okStr light rseed rand scanner.update
  return (method, family, out, coverage ctx grid method tile? x y light)

/-- Lean's `Float32.ofBits`/`toBits` canonicalize NaN payloads, so a native NaN channel can only be
compared as "is NaN" (counted separately as a NaN-payload boundary; every other token is exact). -/
def isNaNHex32 (s : String) : Bool :=
  s.length == 8 && ((hexNat s) &&& 0x7F800000 == 0x7F800000) && ((hexNat s) &&& 0x007FFFFF != 0)

/-- `some true` = exact, `some false` = equal up to NaN payloads only, `none` = mismatch. -/
def compareOut (lean native : String) : Option Bool :=
  if lean == native then some true else
  let a := lean.splitOn " "
  let b := native.splitOn " "
  if a.length != b.length || a.head? != some "ok" then none else
  let pairs := a.zip b
  let ok := (List.range pairs.length).zip pairs |>.all fun (i, (x, y)) =>
    x == y || ((i == 1 || i == 2 || i == 3) && isNaNHex32 x && isNaNHex32 y)
  if ok then some false else none

def main (args : List String) : IO UInt32 := do
  let path := args.head!
  let maxShow := (args.getD 1 "40").toNat!
  let lines := (← IO.FS.lines path)
  let mut h : Header := {}
  let mut counts : Std.HashMap String (Nat × Nat × Nat) := {}
  let mut nanPayload : Nat := 0
  let mut cover : Std.HashMap String Nat := {}
  let mut shown := 0
  let mut total := 0
  for line in lines do
    if line.startsWith "H " then h := parseHeader h line
    else if line.startsWith "C " then
      total := total + 1
      let native := (line.splitOn " | ").getLast!
      match leanOutcome h line with
      | .error e => IO.println s!"PARSE {e}: {line.take 80}"
      | .ok (method, family, out, cov) =>
        for c in cov do cover := cover.insert s!"{method} {c}" (cover.getD s!"{method} {c}" 0 + 1)
        let key := s!"{method} {family}"
        let (p, f, b) := counts.getD key (0, 0, 0)
        let boundary := (out.startsWith "err RUNTIME-DEPENDENT" || out.startsWith "err MAIN-RAND-NULL")
        if boundary then counts := counts.insert key (p, f, b + 1)
        else if let some exact := compareOut out native then
          counts := counts.insert key (p + 1, f, b)
          if !exact then nanPayload := nanPayload + 1
        else
          counts := counts.insert key (p, f + 1, b)
          if shown < maxShow then
            shown := shown + 1
            IO.println s!"FAIL {line.take 600}\n  lean   {out}"
  let covList := cover.toList.mergeSort (fun a b => a.1 ≤ b.1)
  IO.println s!"COVERAGE {covList.length} keys"
  for (k, n) in covList do IO.println s!"  cov {k} {n}"
  let mut fails := 0
  for (k, (p, f, b)) in counts.toList.mergeSort (fun a b => a.1 ≤ b.1) do
    IO.println s!"{k}: pass {p} fail {f} boundary {b}"
    fails := fails + f
  IO.println s!"TOTAL {total} calls, {fails} failures; {nanPayload} passes equal only up to NaN payload (Lean Float32 bit API canonicalizes NaN)"
  return if fails == 0 then 0 else 1
