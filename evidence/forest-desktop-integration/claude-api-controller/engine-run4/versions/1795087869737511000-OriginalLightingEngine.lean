import Lean4Terria.OriginalLightMap

namespace Lean4Terria.OriginalLightingEngine
open OriginalLightMap

/-- Typed boundary faults: native map faults are preserved; an uninitialised/raw EngineState is
reported rather than silently treated as Blur. -/
inductive Fault where
  | map (fault : OriginalLightMap.Fault)
  | invalidState (value : Int32)
  deriving Repr

/-- Stateful boundary for the two calls owned by TileLightScanner.  The scanner state is passed
through explicitly; neither callback is discarded or replaced by a default. -/
structure ScannerOps (σ : Type) where
  update : σ → σ
  exportTo : σ → OriginalLightMap.Engine → Except OriginalLightMap.Fault (σ × OriginalLightMap.Engine)

/-- Phase-0 and phase-1 effects are explicit resumable continuations. -/
structure PhaseOps (μ : Type) where
  exportMiniMap : μ → OriginalLightMap.Engine → Except OriginalLightMap.Fault (μ × OriginalLightMap.Engine)
  updateSceneMetrics : μ → Except OriginalLightMap.Fault μ

structure Environment where
  decay : OriginalLightMap.DecayInputs
  gameUpdateCount : UInt32
  isCapturing : Bool
  mapDelay : Int32
  renderCount : Int32

structure ProcessResult (σ μ : Type) where
  scanner : σ
  effects : μ
  engine : OriginalLightMap.Engine
  environment : Environment
  phase : Int32
  calls : List String

def mapFault {α : Type} : Except OriginalLightMap.Fault α → Except Fault α
  | .ok a => .ok a
  | .error f => .error (.map f)

/-- Exact ProcessArea dispatcher for initialized states 0..3. Phase 0 tests the OLD mapDelay:
positive values are decremented and skip minimap export; zero/negative values export. State is
advanced only after the phase, matching the native finally-like tail. -/
def processArea {σ μ : Type} (s : σ) (μs : μ) (e : OriginalLightMap.Engine)
    (area : OriginalLightMap.Rectangle) (env : Environment) (scanner : ScannerOps σ)
    (phases : PhaseOps μ) : Except Fault (ProcessResult σ μ) := do
  let phase := e.state
  if phase < 0 || phase > 3 then
    throw (.invalidState phase)
  if phase == 0 then
    let delayed := env.mapDelay > 0
    let env := if delayed then { env with mapDelay := env.mapDelay - 1 } else env
    let (μs, e) ← if delayed then pure (μs, e) else phases.exportMiniMap μs e |> mapFault
    let e := e.incrementState
    return { scanner := s, effects := μs, engine := e, environment := {env with renderCount := 3}, phase,
      calls := if delayed then ["mapDelay--", "IncrementState"] else ["ExportToMiniMap", "IncrementState"] }
  else if phase == 1 then
    let μs ← phases.updateSceneMetrics μs |> mapFault
    let e := e.incrementState
    return { scanner := s, effects := μs, engine := e, environment := {env with renderCount := 0}, phase,
      calls := ["UpdateSceneMetrics", "IncrementState"] }
  else if phase == 2 then
    let e := e.beginScan area
    let s := scanner.update s
    let (s, e) ← scanner.exportTo s e |> mapFault
    let e := e.incrementState
    return { scanner := s, effects := μs, engine := e, environment := {env with renderCount := 1}, phase,
      calls := ["Rectangle.Inflate(28,28)", "SetSize", "NonVisiblePadding=18", "TileLightScanner.Update",
        "TileLightScanner.ExportTo", "IncrementState"] }
  else
    let e ← e.processBlur env.decay env.gameUpdateCount env.isCapturing |> mapFault
    let e := e.present
    let e := e.incrementState
    return { scanner := s, effects := μs, engine := e, environment := {env with renderCount := 2}, phase,
      calls := ["UpdateLightDecay", "ApplyPerFrameLights", "LightMap.Blur", "Present", "IncrementState"] }

def getColor (e : OriginalLightMap.Engine) (x y : Int32) := e.getColor x y
def addLight (e : OriginalLightMap.Engine) (x y : Int32) (c : OriginalLightMap.Vector3) := e.addLight x y c
def clear (e : OriginalLightMap.Engine) := e.clear
def rebuild (e : OriginalLightMap.Engine) (activeSeed workingSeed : OriginalLightMap.FastRandom) := e.rebuild activeSeed workingSeed

end Lean4Terria.OriginalLightingEngine
