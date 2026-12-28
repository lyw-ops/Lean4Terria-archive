import Lean4Terria.OriginalLightMap
namespace Lean4Terria.OriginalLightingEngine
open OriginalLightMap
inductive Fault where
  | map (fault : OriginalLightMap.Fault)
  | invalidState (value : Int32)
  deriving Repr
structure ScannerOps (σ : Type) where
  update : σ → σ
  exportTo : σ → OriginalLightMap.Engine → Except OriginalLightMap.Fault (σ × OriginalLightMap.Engine)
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
def processArea {σ μ : Type} (s : σ) (μs : μ) (e : OriginalLightMap.Engine)
    (area : OriginalLightMap.Rectangle) (env : Environment) (scanner : ScannerOps σ)
    (phases : PhaseOps μ) : Except Fault (ProcessResult σ μ) := do
  let phase := e.state
  if phase < 0 || phase > 3 then throw (.invalidState phase)
  if phase == 0 then
    let delayed := env.mapDelay > 0
    let env := if delayed then { env with mapDelay := env.mapDelay - 1 } else env
    let pair ← if delayed then pure (μs, e) else mapFault (phases.exportMiniMap μs e)
    let μs := pair.1
    let e := pair.2.incrementState
    let calls := if delayed then ["mapDelay--", "IncrementState"] else ["ExportToMiniMap", "IncrementState"]
    return { scanner := s, effects := μs, engine := e,
      environment := { env with renderCount := 3 }, phase := phase, calls := calls }
  else if phase == 1 then
    let μs ← mapFault (phases.updateSceneMetrics μs)
    let e := e.incrementState
    return { scanner := s, effects := μs, engine := e,
      environment := { env with renderCount := 0 }, phase := phase,
      calls := ["UpdateSceneMetrics", "IncrementState"] }
  else if phase == 2 then
    let e := e.beginScan area
    let s := scanner.update s
    let pair ← mapFault (scanner.exportTo s e)
    let e := pair.2.incrementState
    return { scanner := pair.1, effects := μs, engine := e,
      environment := { env with renderCount := 1 }, phase := phase,
      calls := ["Rectangle.Inflate(28,28)", "SetSize", "NonVisiblePadding=18",
        "TileLightScanner.Update", "TileLightScanner.ExportTo", "IncrementState"] }
  else
    let e ← mapFault (e.processBlur env.decay env.gameUpdateCount env.isCapturing)
    let e := e.present.incrementState
    return { scanner := s, effects := μs, engine := e,
      environment := { env with renderCount := 2 }, phase := phase,
      calls := ["UpdateLightDecay", "ApplyPerFrameLights", "LightMap.Blur", "Present", "IncrementState"] }
def getColor (e : OriginalLightMap.Engine) (x y : Int32) := e.getColor x y
def addLight (e : OriginalLightMap.Engine) (x y : Int32) (c : OriginalLightMap.Vector3) := e.addLight x y c
def clear (e : OriginalLightMap.Engine) := e.clear
def rebuild (e : OriginalLightMap.Engine) (activeSeed workingSeed : OriginalLightMap.FastRandom) := e.rebuild activeSeed workingSeed
end Lean4Terria.OriginalLightingEngine
