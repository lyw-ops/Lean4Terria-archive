namespace OriginalLightingEngine
structure Rect where
  x : Int
  y : Int
  width : Nat
  height : Nat
def Rect.contains (r : Rect) (px py : Int) : Bool := r.x ≤ px && px < r.x + Int.ofNat r.width && r.y ≤ py && py < r.y + Int.ofNat r.height
def Rect.empty : Rect := { x := 0, y := 0, width := 0, height := 0 }
structure RGB where r : Float; g : Float; b : Float
instance : Inhabited RGB := ⟨{ r := 0, g := 0, b := 0 }⟩
def fmax (a b : Float) : Float := if a < b then b else a
def RGB.max (a b : RGB) : RGB := { r := fmax a.r b.r, g := fmax a.g b.g, b := fmax a.b b.b }
structure CellMap where
  width : Nat
  height : Nat
  cells : Array RGB
  nonVisiblePadding : Nat := 0
  decayAir : Float := 0.91
  decaySolid : Float := 0.56
namespace CellMap
def fresh : CellMap := { width := 0, height := 0, cells := #[] }
def resize (m : CellMap) (w h : Nat) : CellMap := { m with width := w, height := h, cells := Array.replicate (w * h) default }
def clear (m : CellMap) : CellMap := { m with cells := Array.replicate (m.width * m.height) default }
def setPadding (m : CellMap) (p : Nat) : CellMap := { m with nonVisiblePadding := p }
def get (m : CellMap) (x y : Nat) : RGB := m.cells.getD (y * m.width + x) default
def put (m : CellMap) (x y : Nat) (v : RGB) : CellMap := let i := y*m.width+x; if h : i < m.cells.size then {m with cells:=m.cells.set i v h} else m
end CellMap
structure PerFrameLight where x : Int; y : Int; color : RGB
inductive EngineState | minimapUpdate | exportMetrics | scan | blur deriving Repr
def EngineState.next : EngineState → EngineState | .minimapUpdate=>.exportMetrics | .exportMetrics=>.scan | .scan=>.blur | .blur=>.minimapUpdate
structure ScanOptions where drawInvisibleWalls : Bool := false
structure ScannerOps where update : Unit → Unit; exportTo : Rect → CellMap → ScanOptions → CellMap
structure Environment where gameUpdateCount : UInt32 := 0
structure Engine where
  perFrameLights : List PerFrameLight := []
  oldPerFrameLights : List PerFrameLight := []
  perFrameLightSwapUpdateCount : UInt32 := 0
  active : CellMap := CellMap.fresh
  activeArea : Rect := Rect.empty
  working : CellMap := CellMap.fresh
  workingArea : Rect := Rect.empty
  state : EngineState := .minimapUpdate
structure Ops where scanner : ScannerOps; exportMiniMap : Engine → Engine; updateSceneMetrics : Unit → Unit; blur : CellMap → CellMap
structure ProcessResult where engine : Engine; renderCount : Nat; called : List String
def addLight (e : Engine) (x y : Int) (c : RGB) : Engine := {e with perFrameLights:=e.perFrameLights.concat {x:=x,y:=y,color:=c}}
def clear (e : Engine) : Engine := {e with active:=e.active.clear,working:=e.working.clear,perFrameLights:=[],oldPerFrameLights:=[],perFrameLightSwapUpdateCount:=0}
def rebuild (e : Engine) : Engine := {e with active:=CellMap.fresh,working:=CellMap.fresh,activeArea:=Rect.empty,workingArea:=Rect.empty,state:=.minimapUpdate}
def present (e : Engine) : Engine := {e with active:=e.working,working:=e.active,activeArea:=e.workingArea,workingArea:=e.activeArea}
def getColor (e : Engine) (x y : Int) : RGB := if e.activeArea.contains x y then e.active.get (Int.toNat (x-e.activeArea.x)) (Int.toNat (y-e.activeArea.y)) else default
def processScan (e : Engine) (a : Rect) (o : Ops) : Engine := let m := (e.working.resize a.width a.height).setPadding 18; o.scanner.update (); {e with working:=o.scanner.exportTo a m {},workingArea:=a}
def processArea (e : Engine) (a : Rect) (_ : Environment) (o : Ops) : ProcessResult :=
  match e.state with
  | .minimapUpdate => let n:=o.exportMiniMap e; {engine:={n with state:=e.state.next},renderCount:=3,called:=["ExportToMiniMap"]}
  | .exportMetrics => let _:=o.updateSceneMetrics (); {engine:={e with state:=e.state.next},renderCount:=0,called:=["UpdateSceneMetrics"]}
  | .scan => let n:=processScan e a o; {engine:={n with state:=e.state.next},renderCount:=1,called:=["TileLightScanner.Update","TileLightScanner.ExportTo"]}
  | .blur => let n:=present {e with working:=o.blur e.working}; {engine:={n with state:=e.state.next},renderCount:=2,called:=["UpdateLightDecay","ApplyPerFrameLights","LightMap.Blur","Present"]}
end OriginalLightingEngine
