import Lean4Terria.OriginalLightMap

namespace Lean4Terria.OriginalLightingEngine
open OriginalLightMap

/-- Stateful boundary for the two calls owned by `TileLightScanner`.  The scanner state is
passed through explicitly: neither update nor export is discarded or replaced by a default. -/
structure ScannerOps (σ : Type) where
  update : σ → σ
  exportTo : σ → OriginalLightMap.Engine → Except OriginalLightMap.LightMap.Fault (σ × OriginalLightMap.Engine)

/-- Phase-0 and phase-1 effects are explicit resumable continuations. -/
structure PhaseOps (μ : Type) where
  exportMiniMap : μ → OriginalLightMap.Engine → Except OriginalLightMap.LightMap.Fault (μ × OriginalLightMap.Engine)
  updateSceneMetrics : μ → Except OriginalLightMap.LightMap.Fault μ

structure Environment where
  decay : OriginalLightMap.DecayInputs
  gameUpdateCount : UInt32
  isCapturing : Bool
  mapDelay : Int32
  renderCount : Int32

def stateName (s : OriginalLightMap.EngineState) : String :=
  if s == 0 then "MinimapUpdate" else if s == 1 then "ExportMetrics" else if s == 2 then "Scan" else "Blur"

structure ProcessResult (σ μ : Type) where
  scanner : σ
  effects : μ
  engine : OriginalLightMap.Engine
  environment : Environment
  phase : OriginalLightMap.EngineState
  calls : List String

/-- Exact phase-0/1/2/3 dispatcher.  `mapDelay` is decremented only in phase 0; when it is
zero the minimap callback runs.  State advances after the phase, just as ProcessArea calls
IncrementState after timing bookkeeping. -/
def processArea (s : σ) (μs : μ) (e : OriginalLightMap.Engine) (area : OriginalLightMap.Rectangle)
    (env : Environment) (scanner : ScannerOps σ) (phases : PhaseOps μ) :
    Except OriginalLightMap.LightMap.Fault (ProcessResult σ μ) := do
  let phase := e.state
  match phase with
  | 0 =>
      let env := if env.mapDelay > 0 then { env with mapDelay := env.mapDelay - 1 }
        else env
      let (μs, e) ← if env.mapDelay == 0 then phases.exportMiniMap μs e else pure (μs, e)
      let e := e.incrementState
      return { scanner := s, effects := μs, engine := e, environment := {env with renderCount := 3}, phase,
        calls := if env.mapDelay == 0 then ["ExportToMiniMap", "IncrementState"] else ["mapDelay--", "IncrementState"] }
  | 1 =>
      let μs ← phases.updateSceneMetrics μs
      let e := e.incrementState
      return { scanner := s, effects := μs, engine := e, environment := {env with renderCount := 0}, phase,
        calls := ["UpdateSceneMetrics", "IncrementState"] }
  | 2 =>
      let e := e.beginScan area
      let s := scanner.update s
      let (s, e) ← scanner.exportTo s e
      let e := e.incrementState
      return { scanner := s, effects := μs, engine := e, environment := {env with renderCount := 1}, phase,
        calls := ["Rectangle.Inflate(28,28)", "SetSize", "NonVisiblePadding=18", "TileLightScanner.Update",
          "TileLightScanner.ExportTo", "IncrementState"] }
  | _ =>
      let e ← e.processBlur env.decay env.gameUpdateCount env.isCapturing
      let e := e.present
      let e := e.incrementState
      return { scanner := s, effects := μs, engine := e, environment := {env with renderCount := 2}, phase,
        calls := ["UpdateLightDecay", "ApplyPerFrameLights", "LightMap.Blur", "Present", "IncrementState"] }

/-- Sampling is deliberately delegated to the released map implementation, retaining its
physical-array faults and active-area coordinate offset. -/
def getColor (e : OriginalLightMap.Engine) (x y : Int32) := e.getColor x y

def addLight (e : OriginalLightMap.Engine) (x y : Int32) (c : OriginalLightMap.Vector3) := e.addLight x y c

def clear (e : OriginalLightMap.Engine) := e.clear

def rebuild (e : OriginalLightMap.Engine) (activeSeed workingSeed : OriginalLightMap.FastRandom) := e.rebuild activeSeed workingSeed

end Lean4Terria.OriginalLightingEngine
