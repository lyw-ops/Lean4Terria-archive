
/-- `GenPassNameID.<field>`. -/
def nameId (field : String) : Except Fault String :=
  match genPassNameIds.find? (·.1 == field) with
  | some (_, v) => .ok v
  | none => .error (.unknownNameId field)

/-- `PassLegacy.GetWeight(name)`: `_weightMap[name]` or `1f`, as a `Single` (widened by the caller). -/
def legacyWeight (name : String) : Float32 :=
  match legacyWeightMap.find? (·.1 == name) with
  | some (_, bits) => Float32.ofBits bits
  | none => 1

/-! ## Passes and the generator -/

/-- What `Apply` dispatches to (`PassLegacy._method` = `WorldGen/<>c.<AddPasses>b__285_N`, or a
`GenPass` subclass). -/
inductive PassKind where
  | legacy (lambda : Nat)
  | terrain
  | jungle
  | ditherSnake
  /-- A pass registered by another caller (`AddGenerationPass(GenPass)` / custom delegate). -/
  | external (tag : String)
deriving Repr, Inhabited, BEq

/-- `Terraria.WorldBuilding.GenPass` (`Name`, `Weight : double`, `Enabled`) plus its kind. -/
structure GenPass where
  name : String
  weight : Float
  enabled : Bool
  kind : PassKind
deriving Repr, Inhabited

/-- `new PassLegacy(name, method)`: weight `(double)GetWeight(name)`. -/
def passLegacy (name : String) (kind : PassKind) : GenPass :=
  { name, weight := (legacyWeight name).toFloat, enabled := true, kind }
/-- `new PassLegacy(name, method, weight)`. -/
def passLegacyWeighted (name : String) (weight : Float) (kind : PassKind) : GenPass :=
  { name, weight, enabled := true, kind }

/-- `WorldGenerator._passes` (the only state `AddPasses` touches). -/
abbrev PassList := Array GenPass

/-- `WorldGenerator.Append(pass)`. -/
def append (ps : PassList) (p : GenPass) : PassList := ps.push p

/-- World flags `AddPasses` / `DisablePassesForSpecialSeeds` read. -/
structure SeedFlags where
  /-- `WorldGen.skyblockWorldGen` (also `Skyblock.denyAllGeneration`). -/
  skyblockWorldGen : Bool
  /-- `WorldGen.SecretSeed.dualDungeons.Enabled`. -/
  dualDungeons : Bool
deriving Repr, Inhabited

/-- `WorldGen.AddPasses()` appending to `ps` (`WorldGen._generator._passes`). -/
def addPasses (flags : SeedFlags) (ps : PassList) : Except Fault PassList := do
  let deny := flags.skyblockWorldGen
  let mut ps := append ps { name := ← nameId "Terrain", weight := 449.3721923828125, enabled := true, kind := .terrain }
  let mut k := 0
  if flags.skyblockWorldGen then
    if !deny then
      ps := append ps { name := ← nameId "Jungle", weight := 10154.65234375, enabled := true, kind := .jungle }
  for (field, lam) in addPassesLegacy do
    if lam == 0 && !flags.skyblockWorldGen then continue
    ps := append ps (passLegacy (← nameId field) (.legacy lam))
    k := k + 1
    if lam == 16 && !deny then
      ps := append ps { name := ← nameId "Jungle", weight := 10154.65234375, enabled := true, kind := .jungle }
    if lam == 30 && !deny && flags.dualDungeons then
      ps := append ps { name := ← nameId "DualDungeonsDitherSnake", weight := 1, enabled := true, kind := .ditherSnake }
  return ps

/-- `WorldGen.DisablePassesForSpecialSeeds(passes)`. -/
def disablePassesForSpecialSeeds (flags : SeedFlags) (ps : PassList) : Except Fault PassList := do
  if !flags.dualDungeons then return ps
  let fields := #["IceBiome", "DesertBiome", "Jungle", "JungleShrines", "ChestsInJungleShrines", "Beehives",
    "BeeLarvaInBeehives", "LihzahrdTemple", "LihzahrdTemplePart2", "LihzahrdAltar", "CorruptionAndCrimson", "Shimmer"]
  let names ← fields.mapM nameId
  return ps.map fun p => if names.contains p.name then { p with enabled := false } else p

/-! ## `GenerationProgress` -/

structure GenerationProgress where
  message : String
  value : Float
  totalWeightedProgress : Float
  totalWeight : Float
  currentPassWeight : Float
deriving Repr, Inhabited

namespace GenerationProgress
/-- `.ctor()`. -/
def create : GenerationProgress := { message := "", value := 0, totalWeightedProgress := 0, totalWeight := 0, currentPassWeight := 1 }
def start (p : GenerationProgress) (weight : Float) : GenerationProgress := { p with currentPassWeight := weight, value := 0 }
def «end» (p : GenerationProgress) : GenerationProgress :=
  { p with totalWeightedProgress := p.totalWeightedProgress + p.currentPassWeight, value := 0 }
/-- `Double.CompareTo` (NaN below everything). -/
def compareDouble (a b : Float) : Int :=
  if a < b then -1 else if a > b then 1 else if a == b then 0 else if a.isNaN then (if b.isNaN then 0 else -1) else 1
/-- `set_Value(v)` = `Utils.Clamp<double>(v, 0, 1)`. -/
def setValue (p : GenerationProgress) (v : Float) : GenerationProgress :=
  { p with value := if compareDouble v 1 > 0 then 1 else if compareDouble v 0 < 0 then 0 else v }
/-- `Set(currentProgress, min, max)`. -/
def set3 (p : GenerationProgress) (cur lo hi : Float) : GenerationProgress := p.setValue (lo + cur * (hi - lo))
/-- `TotalProgress`. -/
def totalProgress (p : GenerationProgress) : Float :=
  if p.totalWeight == 0 then 0 else (p.value * p.currentPassWeight + p.totalWeightedProgress) / p.totalWeight
end GenerationProgress

/-! ## `WorldGenerator.GenerateWorld` / `RunPass` -/

/-- `Terraria.WorldBuilding.GenPassResult` (`DurationMs` is wall-clock and not modelled). -/
structure GenPassResult where
  name : String
  skipped : Bool
  randNext : Int32
  hash : Option UInt32
deriving Repr, Inhabited, BEq

/-- Mutable world-generation state the driver threads through: `Main.rand` (= `genRand`), the
progress object, `WorldGen.Manifest.GenPassResults` (may be non-empty: generation resumes there). -/
structure DriverState where
  mainRand : UnifiedRandom
  progress : GenerationProgress
  results : Array GenPassResult
deriving Inhabited

/-- How a pass body ended: normally, or with an exception (`RunPass` catches it). -/
inductive PassOutcome where
  | completed
  | threw (exceptionType : String)
deriving Repr, Inhabited, BEq

/-- Callees of the driver. `applyPass` is `GenPass.Apply(progress, configuration)` — the actual
terrain pass (not transcribed here); it receives and returns the driver state (it may draw from
`Main.rand`, move progress, …). The controller fields are `WorldGenerator.Controller` members. -/
structure Callees (m : Type → Type) where
  /-- `_controller.SetGenerator(this)`. -/
  setGenerator : m Unit
  /-- `_controller.PauseAfterPass != null`. -/
  pauseAfterPassSet : m Bool
  /-- `WorldGenerator.SetDebugWorldGenUIVisibility(visible)`. -/
  setDebugUIVisibility : Bool → m Unit
  /-- `_controller.QueuedAbort`. -/
  queuedAbort : m Bool
  /-- `_controller.Paused`. -/
  paused : m Bool
  /-- `_controller.OnPaused()`. -/
  onPaused : m Unit
  /-- `_configuration.GetPassConfiguration(name)` (inside the `try`; may throw). -/
  passConfiguration : String → m PassOutcome
  /-- `pass.Apply(progress, configuration)`. -/
  applyPass : GenPass → DriverState → m (DriverState × PassOutcome)
  /-- `_controller.ReportException("Exception in Pass: " + name, e, true)`. -/
  reportException : String → String → m Unit
  /-- `Liquid.numLiquid == 0 && LiquidBuffer.numLiquidBuffer == 0` (the `Invariant.Assert`). -/
  liquidSettled : m Bool
  /-- `Invariant.Assert(false, "Liquid left in flux by pass: {name}")`. -/
  invariantFailed : String → m Unit
  /-- `_controller.OnPassCompleted()` with the results so far (it may set the last result's
  `Hash`, snapshot, pause, …). -/
  onPassCompleted : DriverState → m DriverState

variable {m : Type → Type} [Monad m] [MonadExceptOf Fault m]

/-- `WorldGenerator.RunPass(pass)`. -/
def runPass (c : Callees m) (seed : Int32) (pass : GenPass) (s : DriverState) : m (GenPassResult × DriverState) := do
  if !pass.enabled then return ({ name := pass.name, skipped := true, randNext := 0, hash := none }, s)
  let mut s := { s with mainRand := UnifiedRandom.create seed, progress := s.progress.start pass.weight }
  let outcome ← match ← c.passConfiguration pass.name with
    | .threw e => pure (PassOutcome.threw e)
    | .completed => do
      let (s2, o) ← c.applyPass pass s
      s := s2
      pure o
  if let .threw e := outcome then c.reportException ("Exception in Pass: " ++ pass.name) e
  s := { s with progress := s.progress.«end» }
  if !(← c.liquidSettled) then c.invariantFailed s!"Liquid left in flux by pass: {pass.name}"
  let (n, r) := s.mainRand.next
  return ({ name := pass.name, skipped := false, randNext := n, hash := none }, { s with mainRand := r })

/-- `WorldGenerator.GenerateWorld()`; returns `!aborted` and the final state. `fuel` bounds the
pause loop (natively unbounded: `OnPaused` sleeps 10 ms and retries). -/
def generateWorld (c : Callees m) (seed : Int32) (passes : PassList) (s : DriverState) (fuel : Nat := 1000000) :
    m (Bool × DriverState) := do
  c.setGenerator
  let total := passes.foldl (fun acc p => if p.enabled then acc + p.weight else acc) 0
  let mut s := { s with progress := { s.progress with totalWeight := total } }
  if ← c.pauseAfterPassSet then c.setDebugUIVisibility true
  let mut aborted := false
  for _ in [0:fuel] do
    if ← c.queuedAbort then
      aborted := true
      break
    if ← c.paused then
      c.onPaused
      continue
    if s.results.size == passes.size then break
    let pass := passes[s.results.size]!
    let (r, s2) ← runPass c seed pass s
    s := { s2 with results := s2.results.push r }
    s ← c.onPassCompleted s
  c.setDebugUIVisibility false
  return (!aborted, s)

end Lean4Terria.OriginalWorldGenPlan
