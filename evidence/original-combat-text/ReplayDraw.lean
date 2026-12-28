import Lean.Data.Json
import Lean4Terria.OriginalCombatText
open Lean Lean4Terria OriginalCombatText
open OriginalForestChatLayout (Font Color Rect)
private def a (j : Json) := j.getArr?.toOption.getD #[]
private def n (j : Json) := j.getNat?.toOption.getD 0
private def i (j : Json) := j.getInt?.toOption.getD 0
private def b (j : Json) := j.getBool?.toOption.getD false
private def s (j : Json) := j.getStr?.toOption.getD ""
private def f := Json.getObjValD
private def num (j : Json) := Float32.ofBits (n j).toUInt32
private def vec (j : Json) : Vec2 := ⟨num (a j)[0]!,num (a j)[1]!⟩
private def color (j : Json) : Color :=
  let v := (n j).toUInt32
  ⟨(v &&& 255).toNat,((v >>> 8) &&& 255).toNat,((v >>> 16) &&& 255).toNat,(v >>> 24).toNat⟩
private def check [BEq α] [Repr α] (label : String) (x y : α) : IO Unit := do
  unless x == y do throw (IO.userError s!"{label}: Lean {repr x}, original {repr y}")
private def rngCheck (tag : String) (rng : UnifiedRandom) (j : Json) : IO Unit := do
  check (tag++" RNG index") rng.state.2 (n (f j "index"))
  check (tag++" full RNG") (rng.state.1.map Int32.toInt) ((a (f j "table")).map i)
private def entryCheck (tag : String) (e : Entry) (j : Json) : IO Unit := do
  check (tag++" active/text") (e.active,e.text) (b (f j "active"),s (f j "text"))
  check (tag++" position") (e.position.x.toBits,e.position.y.toBits) ((vec (f j "position")).x.toBits,(vec (f j "position")).y.toBits)
  check (tag++" velocity") (e.velocity.x.toBits,e.velocity.y.toBits) ((vec (f j "velocity")).x.toBits,(vec (f j "velocity")).y.toBits)
  check (tag++" alpha/dir") (e.alpha.toBits,e.alphaDir) ((num (f j "alpha")).toBits,i (f j "alphaDir"))
  check (tag++" scale/rotation") (e.scale.toBits,e.rotation.toBits) ((num (f j "scale")).toBits,(num (f j "rotation")).toBits)
  check (tag++" color/lifetime") (e.color.packed,e.lifeTime) ((n (f j "color")).toUInt32,i (f j "lifeTime"))
  check (tag++" crit/dot") (e.crit,e.dot) (b (f j "crit"),b (f j "dot"))
private def stateCheck (tag : String) (state : State) (j : Json) : IO Unit := do
  let slots := a (f j "slots")
  check (tag++" fixed pool size") state.slots.toArray.size slots.size
  check (tag++" hasFreeSlot") state.hasFreeSlot (slots.any fun e => !(b (f e "active")))
  for k in [:100] do entryCheck s!"{tag} slot{k}" (state.slots.getD k {}) slots[k]!
private def declaredState (busy : Nat) (dirty : Bool) : State := Id.run do
  let mut state : State := {slots := Vector.ofFn fun k =>
    if k.val < busy then {active:=true,lifeTime:=500} else {}}
  if dirty && busy < 100 then
    state := {slots := state.slots.set! busy {
      position:=⟨-35.25,44.5⟩,velocity:=⟨1.25,-2.5⟩,alpha:=0.55,alphaDir:= -1,
      scale:=0.7,rotation:= -0.13,text:="stale",color:=⟨123,4,5,6⟩,lifeTime:= -2,crit:=true,dot:=true}}
  return state
private def declaredEntry (j : Json) : Entry := {
  active:=b (f j "active"),text:=s (f j "text"),position:=vec (f j "position"),velocity:=vec (f j "velocity")
  alpha:=num (f j "alpha"),alphaDir:=i (f j "alphaDir"),scale:=num (f j "scale"),rotation:=num (f j "rotation")
  color:=color (f j "color"),lifeTime:=i (f j "lifeTime"),crit:=b (f j "crit"),dot:=b (f j "dot") }
private def request (tag : String) (normal critical : Font) (state : State) (rng : UnifiedRandom)
    (j : Json) : IO (State × UnifiedRandom) := do
  rngCheck (tag++" before NewText") rng (f j "beforeRandom")
  let dims := a (f j "area")
  let input : NewTextInput := {
    rect := ⟨i dims[0]!,i dims[1]!,i dims[2]!,i dims[3]!⟩
    color := color (f j "color")
    text := s (f j "text")
    dramatic := b (f j "dramatic")
    dot := b (f j "dot")}
  let context : Context := {netMode:=i (f j "netMode"),noPooling:=b (f j "noPooling"),gravity:=num (f j "gravity")}
  let measure : Measure := fun crit text => do
    if b (f j "missingFont") then throw "native font array is intentionally absent"
    (Fonts.measure ⟨normal,critical⟩) crit text
  let result ← IO.ofExcept <| if b (f j "number") then newNumber state context input (Int32.ofInt (i (f j "amount"))) measure rng
    else newText state context input measure rng
  check (tag++" returned slot") result.slot (n (f j "slot"))
  match result.created with
  | none => check (tag++" no event") result.slot 100
  | some event =>
    check (tag++" event slot") event.slot result.slot
    entryCheck (tag++" created event") event.entry (f j "born")
  rngCheck (tag++" after NewText") result.random (f j "afterRandom")
  return (result.state,result.random)

private def spriteCheck (tag : String) (actual : OriginalForestChatLayout.Sprite) (expected : Json) : IO Unit := do
  check (tag++" texture") actual.tex (s (f expected "texture"))
  let values := (f expected "values").getObjValD
  let fields := #[actual.sourceX,actual.sourceY,actual.sourceW,actual.sourceH,actual.destX,actual.destY,
    actual.destW,actual.destH,actual.originX,actual.originY,actual.rotSin,actual.rotCos,actual.depth]
  let names := #["sourceX","sourceY","sourceW","sourceH","destinationX","destinationY",
    "destinationW","destinationH","originX","originY","rotationSin","rotationCos","depth"]
  for k in [:fields.size] do check (tag++" "++names[k]!) fields[k]!.toBits (n (values names[k]!)).toUInt32
  check (tag++" color/effects") (actual.color,actual.effects) ((n (values "color")).toUInt32,n (values "effects"))
private def drawCheck (tag : String) (fonts : Fonts) (state : State) (rng : UnifiedRandom) (j : Json) : IO Nat := do
  stateCheck (tag++" before draw") state (f j "before")
  rngCheck (tag++" before draw") rng (f (f j "before") "random")
  let ctx : DrawContext := {camera:=vec (f j "camera"),screenHeight:=n (f j "height"),gravity:=num (f j "gravity")}
  let sprites ← IO.ofExcept (draw state fonts ctx)
  let expected := a (f j "sprites")
  check (tag++" sprite count") sprites.size expected.size
  for k in [:sprites.size] do spriteCheck s!"{tag} sprite{k}" sprites[k]! expected[k]!
  stateCheck (tag++" after draw") state (f j "after")
  rngCheck (tag++" after draw") rng (f (f j "after") "random")
  return sprites.size

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected draw JSON")
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let normal := Font.parse "Fonts/Combat_Text" (← IO.FS.readFile ".lake/original-combat-text/Combat_Text.font")
  let critical := Font.parse "Fonts/Combat_Crit" (← IO.FS.readFile ".lake/original-combat-text/Combat_Crit.font")
  let fonts : Fonts := ⟨normal,critical⟩
  let mut calls := 0
  let mut sprites := 0
  for row in a (f data "draws") do
    let j := f row "draw"
    let slots := a (f (f j "before") "slots")
    let state : State := {slots := Vector.ofFn fun k => declaredEntry slots[k.val]!}
    sprites := sprites+(← drawCheck s!"draw matrix{calls}" fonts state (UnifiedRandom.seed 42) j)
    calls := calls+1
  IO.println s!"PASS {calls} complete inline CombatText draw blocks"
  let timeline := f data "timeline"
  let mut state : State := {}
  let mut rng := UnifiedRandom.seed (i (f timeline "seed"))
  let mut ticks := 0
  stateCheck "drawing timeline initial" state (f timeline "initial")
  for row in a (f timeline "rows") do
    let tag := s!"draw timeline tick{n (f row "tick") }"
    if b (f row "clear") then state := state.clearAll
    for request' in a (f row "requests") do
      let next ← request tag normal critical state rng request'
      state := next.1
      rng := next.2
    stateCheck (tag++" after births") state (f row "afterBirth")
    state := state.advance
    stateCheck (tag++" after update") state (f row "after")
    rngCheck (tag++" after update") rng (f (f row "after") "random")
    if f row "draw" != Json.null then
      sprites := sprites+(← drawCheck tag fonts state rng (f row "draw"))
      calls := calls+1
    ticks := ticks+1
  IO.println s!"PASS {calls} draw blocks / {sprites} FNA sprites / {ticks} independent continuous updates with drawing"
