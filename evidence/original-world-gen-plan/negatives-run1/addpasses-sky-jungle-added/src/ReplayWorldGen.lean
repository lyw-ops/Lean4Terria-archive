import Lean4Terria.OriginalWorldGenPlan
/-!
Replay of the shipped-Mono `WorldGenProbe.cs` corpus through the compiled
`Lean4Terria.OriginalWorldGenPlan`: name and weight tables, `UnifiedRandom` streams, the
`AddPasses` registry for four flag combinations (+ `DisablePassesForSpecialSeeds`), and
`GenerateWorld` runs whose pass bodies follow the same declared actions natively and here (draw
`Main.rand`, move progress, reseed, throw, queue an abort). Everything compared as exact text
(doubles / singles as bit patterns). Usage: replay CORPUS
-/
open Lean4Terria.OriginalWorldGenPlan

abbrev WF := Lean4Terria.OriginalWorldGenPlan.Fault

def toks (s : String) : Array String := ((s.splitOn " ").filter (· ≠ "")).toArray
def pN (s : String) : Nat := s.toNat?.getD 0
def pI (s : String) : Int := s.toInt?.getD 0
def us (s : String) : String := s.replace " " "_"
def fbits (f : Float) : String := toString f.toBits.toNat
def b01 (b : Bool) : String := if b then "1" else "0"

structure Spec where
  over : String
  name : String
  weightBits : Nat
  disabled : Bool
  draws : Nat
  thr : Bool
  abort : Bool
  reseed : Int32
  setValue : Float
deriving Inhabited

structure RS where
  abort : Bool
  log : Array String
  hashes : Array String

abbrev M := StateT RS (Except WF)

def callees (specs : Array Spec) (passCount : Nat) : Callees M where
  setGenerator := pure ()
  pauseAfterPassSet := pure false
  setDebugUIVisibility := fun _ => pure ()
  queuedAbort := do return (← get).abort
  paused := pure false
  onPaused := pure ()
  passConfiguration := fun _ => pure .completed
  applyPass := fun pass s => do
    let i := match pass.kind with | .external t => pN t | _ => 0
    let sp := specs[i]!
    let mut r := s.mainRand
    let mut vals : Array String := #[]
    for _ in [0:sp.draws] do
      let (v, r2) := r.next
      vals := vals.push (toString v)
      r := r2
    let p := s.progress
    let mut line := s!"B {i} {fbits p.currentPassWeight} {fbits p.totalWeight} {fbits p.totalWeightedProgress} {fbits p.value} 0 {vals.size}"
    if vals.size > 0 then line := line ++ " " ++ " ".intercalate vals.toList
    let mut s := { s with mainRand := r }
    if !sp.setValue.isNaN then
      let p := if sp.setValue < (10 : Float) then s.progress.setValue sp.setValue else s.progress.set3 0.25 (sp.setValue - 10) (sp.setValue - 9)
      s := { s with progress := p }
      line := line ++ s!" tp {fbits p.totalProgress} {fbits p.value}"
    modify fun g => { g with log := g.log.push line }
    if sp.reseed != (0 : Int32) then s := { s with mainRand := UnifiedRandom.create sp.reseed }
    if sp.abort then modify fun g => { g with abort := true }
    return (s, if sp.thr then .threw "System.InvalidOperationException" else .completed)
  reportException := fun _ _ => pure ()
  liquidSettled := pure true
  invariantFailed := fun _ => pure ()
  -- default Controller(null): the result is hashed (`HashWorld`, a callee) iff no pass follows and
  -- the debug UI is inactive; the hash value is the native sample for that result index
  onPassCompleted := fun s => do
    if s.results.size ≥ passCount then
      let i := s.results.size - 1
      let h := ((← get).hashes[i]?).getD "0"
      let r := s.results[i]!
      return { s with results := s.results.set! i { r with hash := some (UInt32.ofNat (pN h)) } }
    return s

def main (args : List String) : IO UInt32 := do
  let lines := (← IO.FS.lines args.head!)
  let mut fails := 0
  let mut checks := 0
  let report (msg : String) (fails : Nat) : IO Unit := do if fails ≤ 10 then IO.println msg
  -- tables
  let ns := lines.filter (·.startsWith "N ")
  let lean := genPassNameIds.map fun (f, v) => s!"N {f} {us v}"
  checks := checks + 1
  if ns != lean then
    fails := fails + 1
    report s!"MISMATCH GenPassNameID table ({ns.size} native vs {lean.size} lean)" fails
  let ws := lines.filter (·.startsWith "W ")
  let leanW := legacyWeightMap.map fun (k, b) => s!"W {us k} {b.toNat}"
  checks := checks + 1
  if ws != leanW then
    fails := fails + 1
    report s!"MISMATCH weight map ({ws.size} native vs {leanW.size} lean)" fails
  for l in lines.filter (·.startsWith "U ") do
    let t := toks l
    let mut r := UnifiedRandom.create (Int32.ofInt (pI t[1]!))
    let mut vs : Array String := #[]
    for _ in [0:pN t[2]!] do
      let (v, r2) := r.next
      vs := vs.push (toString v)
      r := r2
    checks := checks + 1
    if s!"U {t[1]!} {t[2]!} " ++ " ".intercalate vs.toList != l then
      fails := fails + 1
      report s!"MISMATCH UnifiedRandom {t[1]!}" fails
  -- registry
  let mut i := 0
  while i < lines.size do
    let l := lines[i]!
    i := i + 1
    if l.startsWith "F " then
      let t := toks l
      let flags : SeedFlags := { skyblockWorldGen := t[1]! == "1", dualDungeons := t[2]! == "1" }
      match addPasses flags #[] with
      | .error f => do
        fails := fails + 1
        report s!"addPasses fault {reprStr f}" fails
      | .ok ps =>
        let kindS (k : PassKind) : String × String := match k with
          | .terrain => ("TerrainPass", "-") | .jungle => ("JunglePass", "-") | .ditherSnake => ("DitherSnakePass", "-")
          | .legacy n => ("PassLegacy", s!"<AddPasses>b__285_{n}") | .external x => ("?", x)
        let leanP := (ps.toList.zipIdx.map fun (p, j) =>
          let (ty, lam) := kindS p.kind
          s!"P {j} {ty} {us p.name} {fbits p.weight} {b01 p.enabled} {lam}").toArray
        let natP := (lines.extract i (i + 2000)).toList.takeWhile (·.startsWith "P ") |>.toArray
        checks := checks + 1
        if natP != leanP then
          fails := fails + 1
          let d := (natP.zip leanP).find? (fun (a, b) => a != b)
          report s!"MISMATCH registry {l}: sizes {natP.size}/{leanP.size} first {d}" fails
        match disablePassesForSpecialSeeds flags ps with
        | .error f => do
          fails := fails + 1
          report s!"disable fault {reprStr f}" fails
        | .ok ps2 =>
          let leanQ := (ps2.toList.zipIdx.map fun (p, j) => s!"Q {j} {b01 p.enabled}").toArray
          let natQ := (lines.extract (i + natP.size) (i + natP.size + 2000)).toList.takeWhile (·.startsWith "Q ") |>.toArray
          checks := checks + 1
          if natQ != leanQ then
            fails := fails + 1
            report s!"MISMATCH DisablePassesForSpecialSeeds {l}" fails
    else if l.startsWith "S " then
      let t := toks l
      let name := t[1]!
      let seed := Int32.ofInt (pI t[2]!)
      let mut j := i
      let mut prefill : Array GenPassResult := #[]
      let mut initSeed : Int32 := 0
      let mut haveInit := false
      let mut specs : Array Spec := #[]
      let mut native : Array String := #[]
      while j < lines.size && !(lines[j]!.startsWith "S ") && lines[j]! != "Z" do
        let x := lines[j]!
        let u := toks x
        if x.startsWith "I " then
          initSeed := Int32.ofInt (pI u[1]!)
          haveInit := true
        else if x.startsWith "M " then
          let r : GenPassResult := GenPassResult.mk u[1]! (u[2]! == "1") (Int32.ofInt (pI u[3]!)) none
          prefill := prefill.push r
        else if x.startsWith "X " then
          let sp : Spec := Spec.mk u[2]! u[3]! (pN u[4]!) (u[5]! == "1") (pN u[6]!) (u[7]! == "1") (u[8]! == "1")
            (Int32.ofInt (pI u[9]!)) (Float.ofBits (UInt64.ofNat (pN u[10]!)))
          specs := specs.push sp
        else native := native.push x
        j := j + 1
      i := j
      -- passes through the three AddGenerationPass overloads
      let mut ps : PassList := #[]
      for (sp, k) in specs.toList.zipIdx do
        let nm := sp.name.replace "_" " "
        let w := Float.ofBits (UInt64.ofNat sp.weightBits)
        let p := if sp.over == "legacy" then passLegacy nm (.external (toString k))
          else if sp.over == "weighted" then passLegacyWeighted nm w (.external (toString k))
          else { name := nm, weight := w, enabled := true, kind := .external (toString k) }
        checks := checks + 1
        if fbits p.weight != toString sp.weightBits then
          fails := fails + 1
          report s!"MISMATCH [{name}] weight of {sp.name}: native {sp.weightBits} lean {fbits p.weight}" fails
        ps := append ps (if sp.disabled then { p with enabled := false } else p)
      let hashes := (native.filter (·.startsWith "T ")).map fun x => (toks x)[5]!
      let st0 : DriverState := { mainRand := UnifiedRandom.create initSeed, progress := GenerationProgress.create, results := prefill }
      let rs0 : RS := { abort := t[3]! == "1", log := #[], hashes }
      if !haveInit then
        fails := fails + 1
        report s!"scenario {name}: no declared Main.rand" fails
      let out : Array String := match (generateWorld (callees specs ps.size) seed ps st0).run rs0 with
        | .error f => #["E ex " ++ (match f with | .argumentOutOfRange _ => "System.ArgumentOutOfRangeException" | g => reprStr g)]
        | .ok ((ret, s), g) =>
          let (a1, r1) := s.mainRand.next
          let (a2, _) := r1.next
          let p := s.progress
          g.log ++ #["E ok", s!"R {b01 ret}"] ++
            (s.results.map fun r => s!"T {us r.name} {b01 r.skipped} {r.randNext} " ++ (match r.hash with | none => "0 0" | some h => s!"1 {h}")) ++
            #[s!"G {fbits p.totalWeight} {fbits p.totalWeightedProgress} {fbits p.currentPassWeight} {fbits p.value}", s!"A {a1} {a2}"]
      -- after a native exception the probe still prints the untouched results / progress; compare only up to E
      let nat := if native.any (·.startsWith "E ex") then native.filter (·.startsWith "E ") else native
      checks := checks + 1
      if out != nat then
        fails := fails + 1
        let d := (nat.zip out).find? (fun (a, b) => a != b)
        report s!"MISMATCH scenario {name}: sizes {nat.size}/{out.size} first {d}" fails
  IO.println s!"checks={checks} mismatches={fails}"
  return (if fails == 0 then 0 else 1)
