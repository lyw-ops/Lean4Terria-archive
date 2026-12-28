import Lean4Terria.OriginalLightingEngine
import Std.Data.HashMap
/-!
Replay of the shipped-Mono `LightingEngine` corpus (`EngineProbe.cs`) through the compiled
`Lean4Terria.OriginalLightingEngine` (+ pinned `OriginalLightMap`). Every op of the corpus is
executed by the module with the native inputs recorded right before the op; the module's
resulting engine / scanner / `Main` statics / map digests / minimap writes / GetColor are rendered
in the corpus format and compared as strings. Native `GetTileLight` / `GetTileMask` samples
(`C` lines) are the scanner providers, keyed by the scanner seed and `_drawInvisibleWalls` the
module passes, so a wrong scanner state is a missing key (a failure), not a silent value.

Usage: replay CORPUS
-/
open Lean4Terria.OriginalLightMap (Vector3 Rectangle LightMap PerFrameLight DecayInputs Engine)
open Lean4Terria.OriginalLightingEngine
abbrev EFault := Lean4Terria.OriginalLightingEngine.Fault

def toks (s : String) : List String := (s.splitOn " ").filter (· ≠ "")
def pInt (s : String) : Int32 := Int32.ofInt (s.toInt?.getD 0)
def pNat (s : String) : Nat := s.toNat?.getD 0
def pF (s : String) : Float32 := Float32.ofBits (UInt32.ofNat (pNat s))
def pB (s : String) : Bool := s == "1"
def b01 (b : Bool) : String := if b then "1" else "0"
def fb (f : Float32) : String := toString f.toBits.toNat
def vS (v : Vector3) : String := s!"{fb v.x} {fb v.y} {fb v.z}"
def rS (r : Rectangle) : String := s!"{r.x} {r.y} {r.width} {r.height}"
def lightsS (l : Array PerFrameLight) : String :=
  l.foldl (fun acc p => acc ++ s!" {p.x} {p.y} {vS p.color}") (toString l.size)

def fnvP : UInt64 := 1099511628211
def digest (m : LightMap) : UInt64 := Id.run do
  let mut h : UInt64 := 14695981039346656037
  for v in m.colors do
    h := (h ^^^ v.x.toBits.toUInt64) * fnvP
    h := (h ^^^ v.y.toBits.toUInt64) * fnvP
    h := (h ^^^ v.z.toBits.toUInt64) * fnvP
  for b in m.mask do
    h := (h ^^^ b.toUInt64) * fnvP
  return h

def mapS (m : LightMap) : String :=
  s!"M {m.nonVisiblePadding} {m.width} {m.height} {fb m.lightDecayThroughAir} {fb m.lightDecayThroughSolid} {fb m.lightDecayThroughCrackedBrick} {vS m.lightDecayThroughWater} {vS m.lightDecayThroughHoney} {m.random.seed} {m.colors.size} {m.mask.size} {digest m}"

def stateS (s : State) (main : MainStatics) (marker : Bool) : String :=
  let e := s.engine
  let upd := match main.updateMap with | none => "0 0 0 0 0" | some r => "1 " ++ rS r
  s!"E {e.state} {e.perFrameLightSwapUpdateCount} {rS e.activeProcessedArea} {rS e.workingProcessedArea} | {lightsS e.perFrameLights} | {lightsS e.oldPerFrameLights} | {s.scanner.random.seed} {b01 s.scanner.drawInvisibleWalls} | {main.mapDelay} {main.renderCount} {upd} {b01 marker}"

structure Inputs where
  mapEnabled : Bool
  sceneArea : Rectangle
  decay : DecayInputs
  count : UInt32
  capturing : Bool
  echo : Bool
  canSee : Option Bool
  punched : List (Int32 × Int32)

def parseInputs (inp punch : String) : Inputs :=
  let t := (toks inp).toArray
  let g (i : Nat) := t[i]!
  let p := (toks punch).toArray
  let n := pNat p[0]!
  let punched := (List.range n).map fun k => (pInt p[1 + 2*k]!, pInt p[2 + 2*k]!)
  { mapEnabled := pB (g 0), sceneArea := ⟨pInt (g 1), pInt (g 2), pInt (g 3), pInt (g 4)⟩,
    decay := { waterStyle := pInt (g 5), nightVision := pB (g 6), blind := pB (g 7), blackout := pB (g 8),
               headcovered := pB (g 9), airLightDecay := pF (g 10), solidLightDecay := pF (g 11) },
    count := UInt32.ofNat (pNat (g 12)), capturing := pB (g 13), echo := pB (g 14),
    canSee := if g 15 == "null" then none else some (pB (g 15)), punched }

structure Log where
  mini : Array String := #[]
  sceneCalls : Nat := 0
  lightLookups : Nat := 0

abbrev M := StateT Log (Except EFault)

structure Tables where
  maxX : Int32
  maxY : Int32
  light : Std.HashMap String Vector3
  mask : Std.HashMap String UInt8

def callees (tb : Tables) (inp : Inputs) : Callees M where
  mapEnabled := pure inp.mapEnabled
  maxTiles := pure (tb.maxX, tb.maxY)
  sceneArea := pure inp.sceneArea
  mapUpdateLighting x y l := do
    -- Observation model of the real WorldMap.UpdateLighting on a fresh map (all Light 0): a zero
    -- byte returns at IL_0019; a null Main.tile makes MapHelper.CreateMapTile return
    -- default(MapTile) (IL_000d..001a), equal to the old tile, so nothing is stored; otherwise
    -- (rows below Main.worldSurface, as captured) the stored MapTile.Light is the byte passed.
    if l != 0 && !inp.punched.contains (x, y) then
      modify fun g => { g with mini := g.mini.push s!" {x} {y} {l}" }
    pure true
  updateSceneMetrics := modify fun g => { g with sceneCalls := g.sceneCalls + 1 }
  echoMonolith := pure inp.echo
  perspectiveCanSeeInvisibleBlocks := match inp.canSee with
    | some b => pure b
    | none => throw (Lean4Terria.OriginalLightingEngine.Fault.callee "PerspectivePlayer" "NullReferenceException")
  tileIsNull x y := do
    if inp.punched.contains (x, y) then return true
    if x < 0 || x ≥ tb.maxX || y < 0 || y ≥ tb.maxY then
      throw (Lean4Terria.OriginalLightingEngine.Fault.callee "Main.tile" s!"IndexOutOfRange {x} {y}")
    return false
  tileMask x y := match tb.mask[s!"{x} {y}"]? with
    | some b => pure b
    | none => throw (Lean4Terria.OriginalLightingEngine.Fault.callee "GetTileMask" s!"no native sample {x} {y}")
  tileLight sc x y := do
    match tb.light[s!"{sc.random.seed} {b01 sc.drawInvisibleWalls} {x} {y}"]? with
    | some v => modify (fun g => { g with lightLookups := g.lightLookups + 1 }); pure v
    | none => throw (Lean4Terria.OriginalLightingEngine.Fault.callee "GetTileLight" s!"no native sample seed={sc.random.seed} draw={sc.drawInvisibleWalls} {x} {y}")
  decayInputs := pure inp.decay
  gameUpdateCount := pure inp.count
  isCapturing := pure inp.capturing

def nativeName : EFault → String
  | .lightingPassIndex _ => "System.IndexOutOfRangeException"
  | .map (.indexOutOfRange ..) => "System.IndexOutOfRangeException"
  | .map (.negativeParallelRange _) => "System.ArgumentOutOfRangeException"
  | .callee "PerspectivePlayer" _ => "System.NullReferenceException"
  | f => "unmapped " ++ reprStr f

def guidSeq : StateT (List Int32) (Except EFault) Int32 := do
  match (← get) with
  | x :: rest => set rest; pure x
  | [] => throw (Lean4Terria.OriginalLightingEngine.Fault.callee "Guid" "exhausted")

def main (args : List String) : IO UInt32 := do
  let lines := (← IO.FS.lines (args.head!))
  -- provider tables
  let mut light : Std.HashMap String Vector3 := {}
  let mut mask : Std.HashMap String UInt8 := {}
  let mut maxX : Int32 := 0
  let mut maxY : Int32 := 0
  for l in lines do
    if l.startsWith "C " then
      let t := (toks l).toArray
      light := light.insert s!"{t[1]!} {t[2]!} {t[3]!} {t[4]!}" ⟨pF t[6]!, pF t[7]!, pF t[8]!⟩
      mask := mask.insert s!"{t[3]!} {t[4]!}" (UInt8.ofNat (pNat t[5]!))
    else if l.startsWith "W " then
      let t := (toks l).toArray
      maxX := pInt t[1]!
      maxY := pInt t[2]!
  let tb : Tables := { maxX, maxY, light, mask }
  let mut st : State := default
  let mut mainS : MainStatics := { mapDelay := 0, renderCount := 0, updateMap := none }
  let mut adopted := false
  let mut poisoned := false
  let mut scen := ""
  let mut ops := 0
  let mut compared := 0
  let mut fails := 0
  let mut faultsMatched := 0
  let mut lookups := 0
  let mut sceneCalls := 0
  let mut perScen : Array String := #[]
  let mut scenOps := 0
  let mut scenFails := 0
  let mut i := 0
  while i < lines.size do
    let l := lines[i]!
    if l.startsWith "S " || l == "Z" then
      if scen != "" then perScen := perScen.push s!"{scen}: ops={scenOps} mismatches={scenFails}{if poisoned then " (ended by native fault)" else ""}"
      if l == "Z" then break
      let t := (toks l).toArray
      scen := t[1]!
      scenOps := 0
      scenFails := 0
      poisoned := false
      let seeds := [t[2]!, t[3]!, t[4]!].map fun s => UInt64.ofNat (pNat s)
      if seeds.all (· < 2147483648) then
        match (create guidSeq |>.run (seeds.map fun s => Int32.ofNat s.toNat)) with
        | .ok (s, _) => st := s
        | .error f => IO.println s!"create failed {reprStr f}"; return 2
      else
        st := { engine := Engine.create ⟨seeds[1]!⟩ ⟨seeds[2]!⟩,
                scanner := { random := ⟨seeds[0]!⟩, drawInvisibleWalls := false } }
      i := i + 1
      continue
    if !l.startsWith "O " then
      i := i + 1
      continue
    -- gather the op's records
    let parts := (l.splitOn " | ").toArray
    let head := (toks parts[0]!).toArray
    let inp := parseInputs parts[1]! parts[2]!
    let mut j := i + 1
    let mut recs : Array String := #[]
    while j < lines.size && !(lines[j]!.startsWith "O ") && !(lines[j]!.startsWith "S ") && lines[j]! != "Z" do
      if !(lines[j]!.startsWith "C ") then recs := recs.push lines[j]!
      j := j + 1
    i := j
    ops := ops + 1
    scenOps := scenOps + 1
    if poisoned then continue
    let outcome := recs.find? (·.startsWith "X ") |>.getD "X ?"
    let nativeE := recs.find? (·.startsWith "E ") |>.getD ""
    let nativeMs := recs.filter (·.startsWith "M ")
    let nativeL := recs.find? (·.startsWith "L ") |>.getD ""
    let nativeR := recs.find? (·.startsWith "R ")
    let kind := head[1]!
    let a (k : Nat) := head[2 + k]!
    let mut leanOutcome := "X ok"
    let mut marker := true
    let mut mini : Array String := #[]
    let mut leanR : Option String := none
    let mut endScen := false
    let pre := st
    if kind == "area" then
      let area : Rectangle := ⟨pInt (a 0), pInt (a 1), pInt (a 2), pInt (a 3)⟩
      match (processArea (callees tb inp) st mainS area).run {} with
      | .ok ((s, m), g) =>
        st := s; mainS := m; mini := g.mini; lookups := lookups + g.lightLookups
        sceneCalls := sceneCalls + g.sceneCalls
        marker := !(g.sceneCalls > 0 && !inp.capturing)
      | .error f =>
        leanOutcome := "X ex " ++ nativeName f
        match f with
        | .lightingPassIndex _ => st := pre
        | _ => endScen := true
    else if kind == "addlight" then
      st := addLight st (pInt (a 0)) (pInt (a 1)) ⟨pF (a 2), pF (a 3), pF (a 4)⟩
    else if kind == "ladd" then
      st := lightingAddLight (pB (a 5)) (pInt (a 6)) st (pInt (a 0)) (pInt (a 1)) (pF (a 2)) (pF (a 3)) (pF (a 4))
    else if kind == "get" then
      match getColor st (pInt (a 0)) (pInt (a 1)) with
      | .ok v => leanR := some ("R " ++ vS v)
      | .error f => leanOutcome := "X ex " ++ nativeName f
    else if kind == "clear" then st := clear st
    else if kind == "rebuild" then
      match (rebuild guidSeq st |>.run [Int32.ofNat (pNat (a 0)), Int32.ofNat (pNat (a 1))]) with
      | .ok (s, _) => st := s
      | .error f => leanOutcome := "X ex " ++ nativeName f
    else if kind == "setstate" then st := { st with engine := { st.engine with state := pInt (a 0) } }
    else if kind == "setdelay" then mainS := { mainS with mapDelay := pInt (a 0) }
    else if kind == "setrender" then mainS := { mainS with renderCount := pInt (a 0) }
    else if kind == "perspective" then pure ()
    else
      IO.println s!"unknown op {kind}"; return 2
    if !adopted then
      -- the only native backfill: Main.renderCount's value at corpus start (before any engine op)
      let t := (toks nativeE).toArray
      let k := t.findIdx? (· == "|")
      match k with
      | some _ =>
        let segs := (nativeE.splitOn " | ").toArray
        let lastSeg := (toks segs[4]!).toArray
        mainS := { mainS with renderCount := pInt lastSeg[1]! }
        IO.println s!"note: adopted initial Main.renderCount={lastSeg[1]!} from the first native state line"
      | none => pure ()
      adopted := true
    let mut bad : Array String := #[]
    if outcome != leanOutcome then bad := bad.push s!"outcome native[{outcome}] lean[{leanOutcome}]"
    if endScen then
      if outcome == leanOutcome then faultsMatched := faultsMatched + 1
      poisoned := true
    else
      if leanOutcome.startsWith "X ex" && outcome == leanOutcome then faultsMatched := faultsMatched + 1
      let le := stateS st mainS marker
      if le != nativeE then bad := bad.push s!"E\n  native {nativeE}\n  lean   {le}"
      let lm := #[mapS st.engine.activeLightMap, mapS st.engine.workingLightMap]
      if lm != nativeMs then bad := bad.push s!"M\n  native {nativeMs}\n  lean   {lm}"
      let ll := mini.foldl (· ++ ·) s!"L {mini.size}"
      if ll != nativeL then bad := bad.push s!"L native {nativeL.take 200} lean {ll.take 200}"
      if leanR != nativeR then bad := bad.push s!"R native {nativeR} lean {leanR}"
      compared := compared + 1
    if bad.size > 0 then
      fails := fails + 1
      scenFails := scenFails + 1
      if fails ≤ 5 then
        IO.println s!"MISMATCH [{scen}] op#{ops} {parts[0]!}"
        for b in bad do IO.println s!"  {b}"
  for p in perScen do IO.println p
  IO.println s!"ops={ops} compared={compared} mismatches={fails} nativeFaultsMatched={faultsMatched} getTileLightLookups={lookups} updateSceneMetricsCalls={sceneCalls} tileLightSamples={tb.light.size}"
  return (if fails == 0 then 0 else 1)
