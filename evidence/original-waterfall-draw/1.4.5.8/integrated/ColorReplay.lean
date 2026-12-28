import Std.Data.HashMap
import Lean4Terria.OriginalDesktopWaterfall

/-! Differential replay of `Lean4Terria.OriginalWaterfallDraw` against vanilla 1.4.5.8 `WaterfallManager` captures.
usage: lean --run Replay.lean OUTDIR IN.txt...   (writes OUTDIR/<name>.txt with the canonical lines of gen_inputs.py)
Environment variable WF_BREAK selects a deliberately broken variant (negative control, see Broken.lean). -/

open Lean4Terria Lean4Terria.OriginalWaterfallDraw

def hex8 (u : UInt32) : String :=
  let s := String.ofList (Nat.toDigits 16 u.toNat)
  "".pushn '0' (8 - s.length) ++ s
def fb (f : Float32) : String := hex8 f.toBits
def parseHex (s : String) : UInt32 :=
  s.foldl (fun acc c => acc * 16 + (if c.isDigit then c.toNat - '0'.toNat else c.toNat - 'a'.toNat + 10).toUInt32) 0
def fh (s : String) : Float32 := Float32.ofBits (parseHex s)
def toI (s : String) : Int := s.toInt!
def toN (s : String) : Nat := s.toNat!

structure Input where
  maxX : Int := 4200
  maxY : Int := 1200
  cam : Camera := { screenX := 0, screenY := 0, width := 800, height := 600 }
  quality : Float32 := 1
  worldSurface : Float := 0
  disco : Int × Int × Int := (255, 0, 0)
  mtc : Int := 0
  maxCount : Nat := 1000
  findCount : Int := 0
  unforced : Nat := 0
  forced : Bool := true
  frames : Frames := {}
  alpha : Array Float32 := #[]
  draws : Nat := 1
  rules : Std.HashMap String (Array Nat) := {}
  cells : Std.HashMap (Int × Int) Cell := {}
  light : Std.HashMap (Int × Int) UInt32 := {}
  clock : Option (Nat × Frames) := none

def framesOf (v : Array Int) : Frames :=
  { wFallFrCounter := v[0]!, regularFrame := v[1]!, wFallFrCounter2 := v[2]!, slowFrame := v[3]!, rainFrameCounter := v[4]!,
    rainFrameForeground := v[5]!, rainFrameBackground := v[6]!, lavaRainFrameCounter := v[7]!, lavaRainFrameForeground := v[8]!,
    lavaRainFrameBackground := v[9]!, snowFrameCounter := v[10]!, snowFrameForeground := v[11]! }
def framesList (f : Frames) : List Int :=
  [f.wFallFrCounter, f.regularFrame, f.wFallFrCounter2, f.slowFrame, f.rainFrameCounter, f.rainFrameForeground,
   f.rainFrameBackground, f.lavaRainFrameCounter, f.lavaRainFrameForeground, f.lavaRainFrameBackground, f.snowFrameCounter,
   f.snowFrameForeground]

def parse (text : String) : Input := Id.run do
  let mut inp : Input := {}
  for line in text.splitOn "\n" do
    let w := (line.splitOn " ").toArray
    match w[0]! with
    | "world" => inp := { inp with maxX := toI w[1]!, maxY := toI w[2]! }
    | "camera" => inp := { inp with cam := { screenX := fh w[1]!, screenY := fh w[2]!, width := toI w[3]!, height := toI w[4]! } }
    | "env" =>
      let ws : Float := Float.ofInt (toI ((w[2]!.splitOn ".").head!))
      let disco : Int × Int × Int := (toI w[3]!, toI w[4]!, toI w[5]!)
      inp := { inp with quality := fh w[1]!, worldSurface := ws, disco := disco, mtc := toI w[6]! }
    | "manager" => inp := { inp with maxCount := toN w[1]!, findCount := toI w[2]!, unforced := toN w[3]!, forced := w[4]! == "1" }
    | "frames" => inp := { inp with frames := framesOf ((w.extract 1 13).map toI) }
    | "alpha" => inp := { inp with alpha := (w.extract 1 w.size).map fh }
    | "draws" => inp := { inp with draws := toN w[1]! }
    | "rule" => inp := { inp with rules := inp.rules.insert w[1]! ((w.extract 2 w.size).filter (· ≠ "") |>.map toN) }
    | "cell" =>
      let fl := toN w[4]!
      let c : Cell := Cell.mk (fl % 2 == 1) (toN w[3]!).toUInt16 ((fl / 2) % 2 == 1) (toN w[5]!).toUInt8 ((fl / 4) % 2 == 1) (toN w[6]!).toUInt8 (toN w[7]!).toUInt8 (toN w[8]!).toUInt16 false
      inp := { inp with cells := inp.cells.insert (toI w[1]!, toI w[2]!) c }
    | "light" => inp := { inp with light := inp.light.insert (toI w[1]!, toI w[2]!) (toN w[3]!).toUInt32 }
    | "clock" => inp := { inp with clock := some (toN w[1]!, framesOf ((w.extract 2 14).map toI)) }
    | _ => pure ()
  return inp

def run (inp : Input) : Array String × Array Nat := Id.run do
  let mut out : Array String := #[]
  if let some (n, f0) := inp.clock then
    let mut f := f0
    for k in [0:n] do
      f := f.update
      out := out.push s!"clock {k} {" ".intercalate ((framesList f).map toString)}"
    return (out, #[])
  let set (k : String) : Std.HashSet Nat := Std.HashSet.ofArray ((inp.rules.get? k).getD #[])
  let solid := set "tileSolid"; let solidTop := set "tileSolidTop"; let plat := set "Platforms"; let bw := set "BWDBS"
  let cellF : Int → Int → Cell := fun x y => (inp.cells.get? (x, y)).getD default
  let rulesF : UInt16 → OriginalCollision.TileRules := fun t =>
    { solid := solid.contains t.toNat, solidTop := solidTop.contains t.toNat, platform := plat.contains t.toNat }
  let bwF : UInt16 → Bool := fun t => bw.contains t.toNat
  let world : World := World.mk inp.maxX inp.maxY cellF rulesF bwF
  let mut m : Manager := { maxWaterfallCount := inp.maxCount, findWaterfallCount := inp.findCount }
  for i in [0:inp.unforced] do
    m := findWaterfalls m world inp.cam inp.quality false
    out := out.push s!"pre {i} {m.findWaterfallCount} {m.sources.size}"
  m := findWaterfalls m world inp.cam inp.quality inp.forced
  for h : i in [0:m.sources.size] do
    let s := m.sources[i]
    out := out.push s!"src {i} {s.x} {s.y} {s.type}"
  out := out.push s!"dist {m.waterfallDist} {m.qualityMax}"
  m := { m with frames := inp.frames }
  let lightF : Int → Int → UInt32 := fun x y => (inp.light.get? (x, y)).getD 0xFF000000
  let env0 : DrawEnv := { world := world, camera := inp.cam, gfxQuality := inp.quality, worldSurface := inp.worldSurface, light := lightF, discoR := inp.disco.1, discoG := inp.disco.2.1, discoB := inp.disco.2.2, mouseTextColor := inp.mtc }
  let env := env0
  let mut cmds : Array Cmd := #[]
  let mut lights : Array Light := #[]
  let mut amb : Ambient := {}
  for _ in [0:inp.draws] do
    let (m2, o) := draw m env inp.alpha
    m := m2; cmds := cmds ++ o.cmds; lights := lights ++ o.lights
    if let some a := o.ambient then amb := a
  for h : i in [0:m.stopAtStep.size] do out := out.push s!"stop {i} {m.stopAtStep[i]}"
  let bs := batches cmds
  for h : b in [0:bs.size] do
    let bb := bs[b]
    out := out.push s!"batch {b} {bb.layerStack} {bb.textureId} {bb.texture} {bb.sprites.size}"
    for h2 : j in [0:bb.sprites.size] do
      let s := bb.sprites[j]
      let c := OriginalDesktopWaterfall.spriteColors 0 s
      let cols := " ".intercalate ([c.topLeft, c.topRight, c.bottomLeft, c.bottomRight].map hex8)
      out := out.push s!"spr {b} {j} {fb (i2f s.srcX)} {fb (i2f s.srcY)} {fb (i2f s.srcW)} {fb (i2f s.srcH)} {fb s.x} {fb s.y} {fb (1 * i2f s.srcW)} {fb (1 * i2f s.srcH)} {fb s.originX} {fb s.originY} {fb 0} {s.effects} {cols}"
  for h : i in [0:lights.size] do
    let l := lights[i]
    out := out.push s!"light {i} {l.x} {l.y} {fb l.r} {fb l.g} {fb l.b}"
  out := out.push s!"amb {fb amb.waterfallX} {fb amb.waterfallY} {fb amb.waterfallStrength} {fb amb.lavafallX} {fb amb.lavafallY} {fb amb.lavafallStrength}"
  let sites := cmds.filterMap fun c => match c with | .draw sp => some sp.site | _ => none
  return (out, sites)

def main (args : List String) : IO Unit := do
  let outDir := args.head!
  let mut cov : Std.HashMap Nat Nat := {}
  for p in args.tail! do
    let inp := parse (← IO.FS.readFile p)
    let base := (p.splitOn "/").getLast!
    let name := String.ofList (base.toList.take (base.length - 4))
    let (lines, sites) := run inp
    for st in sites do cov := cov.insert st ((cov.getD st 0) + 1)
    IO.FS.writeFile s!"{outDir}/{name}.txt" ("\n".intercalate lines.toList ++ "\n")
  let rows := (cov.toArray.qsort (fun a b => a.1 < b.1)).map fun (k, v) => s!"site IL_{hex8 k.toUInt32} draws {v}"
  IO.FS.writeFile s!"{outDir}/coverage.log" ("\n".intercalate rows.toList ++ "\n")
