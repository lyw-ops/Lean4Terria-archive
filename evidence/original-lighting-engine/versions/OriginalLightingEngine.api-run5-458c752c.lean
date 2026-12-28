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
def processArea {σ μ : Type} (s : σ) (mu : μ) (e : OriginalLightMap.Engine)
    (area : OriginalLightMap.Rectangle) (env : Environment) (scanner : ScannerOps σ)
    (phases : PhaseOps μ) : Except Fault (ProcessResult σ μ) := do
  let phase := e.state
  if phase < 0 || phase > 3 then throw (.invalidState phase)
  if phase == 0 then
    let delayed := env.mapDelay > 0
    let env1 := if delayed then { env with mapDelay := env.mapDelay - 1 } else env
    let pair ← if delayed then pure (mu, e) else mapFault (phases.exportMiniMap mu e)
    let env2 := { env1 with renderCount := 3 }
    let e2 := pair.2.incrementState
    let calls := if delayed then ["mapDelay--", "IncrementState"] else ["ExportToMiniMap", "IncrementState"]
    return { scanner := s, effects := pair.1, engine := e2, environment := env2, phase := phase, calls := calls }
  else if phase == 1 then
    let mu2 ← mapFault (phases.updateSceneMetrics mu)
    let e2 := e.incrementState
    let env2 := { env with renderCount := 0 }
    let calls := ["UpdateSceneMetrics", "IncrementState"]
    return { scanner := s, effects := mu2, engine := e2, environment := env2, phase := phase, calls := calls }
  else if phase == 2 then
    let e1 := e.beginScan area
    let s1 := scanner.update s
    let pair ← mapFault (scanner.exportTo s1 e1)
    let e2 := pair.2.incrementState
    let env2 := { env with renderCount := 1 }
    let calls := ["Rectangle.Inflate(28,28)", "SetSize", "NonVisiblePadding=18", "TileLightScanner.Update", "TileLightScanner.ExportTo", "IncrementState"]
    return { scanner := pair.1, effects := mu, engine := e2, environment := env2, phase := phase, calls := calls }
  else
    let e1 ← mapFault (e.processBlur env.decay env.gameUpdateCount env.isCapturing)
    let e2 := e1.present.incrementState
    let env2 := { env with renderCount := 2 }
    let calls := ["UpdateLightDecay", "ApplyPerFrameLights", "LightMap.Blur", "Present", "IncrementState"]
    return { scanner := s, effects := mu, engine := e2, environment := env2, phase := phase, calls := calls }
def getColor (e : OriginalLightMap.Engine) (x y : Int32) := e.getColor x y
def addLight (e : OriginalLightMap.Engine) (x y : Int32) (c : OriginalLightMap.Vector3) := e.addLight x y c
def clear (e : OriginalLightMap.Engine) := e.clear
def rebuild (e : OriginalLightMap.Engine) (activeSeed workingSeed : OriginalLightMap.FastRandom) := e.rebuild activeSeed workingSeed
end Lean4Terria.OriginalLightingEngine
