import Lean.Data.Json
import Lean4Terria.OriginalSceneMetricsClock
import Lean4Terria.OriginalCandleBuffs
import Lean4Terria.UnifiedRandom
open Lean Lean4Terria OriginalSceneMetricsClock
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def n (j : Json) := j.getNat?.toOption.getD 0
private def i (j : Json) := j.getInt?.toOption.getD 0
private def b (j : Json) := j.getBool?.toOption.getD false
private def s (j : Json) := j.getStr?.toOption.getD ""
private def f := Json.getObjValD
private def check [BEq α] [Repr α] (label : String) (a b : α) : IO Unit := do
  unless a == b do throw (IO.userError s!"{label}: Lean {repr a}, original {repr b}")
private structure Model where
  clock : State
  metrics : Nat := 0
  scan : Nat := 0
  scanTiles : Nat := 0
  playerEffects : Nat := 0
  scanPhase : Nat := 0
  blur : Nat := 0
  present : Nat := 0
  minimap : Nat := 0
  lastScan : Nat := 4294967295
  centerX : Float32 := 0
  zones : OriginalCandleBuffs.Zones := {}

private def Model.scanScene (m : Model) (ticks : Nat) (x : Float32) (held : Nat)
    (perspective : Bool) : Model :=
  let m := { m with scan := m.scan + 1 }
  let centerX := x + 10
  if m.lastScan == ticks && m.centerX == centerX then m else
  { m with
    scanTiles := m.scanTiles + 1
    playerEffects := m.playerEffects + if perspective then 1 else 0
    lastScan := ticks, centerX
    zones := if perspective then ({} : OriginalCandleBuffs.Zones).withHeld held else {} }

private def Model.mainMetrics (m : Model) (ticks : Nat) (x : Float32) (held : Nat)
    (capturing : Bool) : Model :=
  let m := { m with metrics := m.metrics + 1 }
  if capturing then m else m.scanScene ticks x held true

private def Model.processArea (m : Model) (ticks : Nat) (x : Float32) (held : Nat)
    (capturing : Bool) : Model := Id.run do
  let out := m.clock.processArea
  let mut m := { m with clock := out.state }
  if out.exportToMinimap then m := { m with minimap := m.minimap + 1 }
  if out.updateSceneMetrics then m := m.mainMetrics ticks x held capturing
  if out.processScan then m := { m with scanPhase := m.scanPhase + 1 }
  if out.processBlurAndPresent then m := { m with blur := m.blur + 1, present := m.present + 1 }
  return m

private def compare (tag : String) (m : Model) (rng : UnifiedRandom) (j : Json) : IO Unit := do
  check (tag++" phase/mapDelay/renderCount")
    (m.clock.phase.index,m.clock.mapDelay,m.clock.renderCount)
    (n (f j "phase"),i (f j "mapDelay"),i (f j "renderCount"))
  check (tag++" all observed phase call counts")
    (m.metrics,m.scan,m.scanTiles,m.playerEffects,m.scanPhase,m.blur,m.present,m.minimap)
    (n (f j "metrics"),n (f j "scan"),n (f j "scanTiles"),n (f j "playerEffects"),
      n (f j "scanPhase"),n (f j "blur"),n (f j "present"),n (f j "minimap"))
  check (tag++" cached scan time/zones")
    (m.lastScan,m.zones.water,m.zones.peace,m.zones.shadow)
    (n (f j "lastScan"),b (f j "water"),b (f j "peace"),b (f j "shadow"))
  let nativeRng := f j "random"
  check (tag++" full RNG table") (rng.state.1.map Int32.toInt) ((arr (f nativeRng "table")).map i)
  check (tag++" RNG cursor") rng.state.2 (n (f nativeRng "index"))

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected native clock trace")
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let mut operations := 0
  let mut areaCalls := 0
  let mut scenarios := 0
  for trace in arr (f data "scenarios") do
    let name := s (f trace "name")
    let rng := UnifiedRandom.seed 42
    let mut m : Model := { clock := { mapDelay := i (f trace "delay"), renderCount := 99 } }
    compare (name++" initial") m rng (f trace "initial")
    let mut ticks := 100
    for row in arr (f trace "rows") do
      let tag := s!"{name} operation {n (f row "index")}" 
      ticks := ticks + n (f row "updates")
      check (tag++" declared update count") ticks (n (f row "ticks"))
      compare (tag++" before") m rng (f row "before")
      let kind := s (f row "kind")
      let x := Float32.ofBits (n (f row "x")).toUInt32
      let held := n (f row "held")
      let capturing := b (f row "capturing")
      let mut calls := 0
      if kind == "clear" then m := { m with clock := m.clock.clear }
      else if kind == "rebuild" then m := { m with clock := m.clock.rebuild }
      else if kind == "blackFade" then
        m := { m with clock := m.clock.clear }
        m := m.mainMetrics ticks x held capturing
      else if kind == "playerMetrics" then m := m.scanScene ticks x held false
      else if kind == "forceDraw" then
        m := { m with clock.renderCount := 99 }
        m := (m.processArea ticks x held capturing).processArea ticks x held capturing
        m := { m with clock.renderCount := 99 }
        m := m.processArea ticks x held capturing
        calls := 3
      else if kind == "rise" || kind == "fade" then
        m := (m.processArea ticks x held capturing).processArea ticks x held capturing
        calls := 2
      else if kind == "area" || kind == "draw" then
        m := m.processArea ticks x held capturing
        calls := 1
      else if kind != "idle" then throw (IO.userError s!"unexpected action {kind}")
      check (tag++" ProcessArea call count") calls (n (f row "calls"))
      compare (tag++" after") m rng (f row "after")
      operations := operations + 1
      areaCalls := areaCalls + calls
    scenarios := scenarios + 1
  IO.println s!"PASS {scenarios} continuous scenarios, {operations} operations, {areaCalls} full ProcessArea calls; phase/global state, actual scan/cache/held flags and full RNG table/cursor"
