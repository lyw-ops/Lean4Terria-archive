import Lean.Data.Json
import Lean4Terria.OriginalPlayerHurtText
import Lean4Terria.OriginalCombatTextChannel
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

open OriginalPlayerHurtText
private def declaredState (busy : Nat) (life : Int) (dirty : Bool) : State := Id.run do
  let mut state : State := {slots := Vector.ofFn fun k => if k.val < busy then {active:=true,lifeTime:=life} else {}}
  if dirty && busy < 100 then state := {slots:=state.slots.set! busy {velocity:=⟨1.25,-2.5⟩}}
  return state
private def channel (fonts : Fonts) (state : State) (mode : Int) (pooling : Bool) : OriginalCombatTextChannel.Channel :=
  {state,context:={netMode:=mode,noPooling:=pooling,gravity:=1},rect:=⟨5000,5000,20,42⟩,measure:=fonts.measure}
private def pool (enabled : Bool) : OriginalForestGuideArrow.DustPool :=
  {enabled,viewport:=some {position:=⟨4500,4500⟩,width:=1920,height:=1080}}
private def bloodInput (damage life dir : Int) : BloodInput :=
  {position:=⟨5000.25,5000.75⟩,width:=20,height:=42,damage,lifeAfter:=life,lifeMax:=500,hitDirection:=dir}
private def prefixCheck (tag : String) (out : Prefix) (j : Json) : IO Unit := do
  check (tag++" damage") out.damage (i (f j "result"))
  let h := f (f j "after") "health"
  check (tag++" life/immune/time") (out.lifeAfter,out.immune,out.immuneTime)
    (i (f h "statLife"),b (f h "immune"),i (f h "immuneTime"))
  check (tag++" explicit error boundary") out.boundary.isSome (b (f j "expectedError"))
  let some text := out.text.text | throw (IO.userError "lost actual text channel")
  stateCheck tag text.state (f j "after")
private def particleCheck (tag : String) (p : OriginalForestGuideArrow.DustParticle) (j : Json) : IO Unit := do
  check (tag++" slot/type") (p.slot,p.request.typeId) (n (f j "slot"),n (f j "type"))
  check (tag++" position") (p.position.x.toBits,p.position.y.toBits) ((vec (f j "position")).x.toBits,(vec (f j "position")).y.toBits)
  check (tag++" velocity") (p.velocity.x.toBits,p.velocity.y.toBits) ((vec (f j "velocity")).x.toBits,(vec (f j "velocity")).y.toBits)
  check (tag++" scale/rotation") (p.scale.toBits,p.rotation.toBits) ((num (f j "scale")).toBits,(num (f j "rotation")).toBits)
  check (tag++" alpha/noGravity") (p.request.alpha,p.noGravity) (i (f j "alpha"),b (f j "noGravity"))
  let r := f j "frame"
  check (tag++" frame") (p.frame.x,p.frame.y,p.frame.w,p.frame.h) (i (f r "Left"),i (f r "Top"),i (f r "Right")-i (f r "Left"),i (f r "Bottom")-i (f r "Top"))
private def bloodCheck (tag : String) (out : BloodResult) (events : Array Json) : IO Unit := do
  let requests := events.filter fun e => s (f e "kind") == "dustBefore"
  let allocated := (events.filter fun e => s (f e "kind") == "dustAfter").filterMap fun e =>
    if f e "particle" == Json.null then none else some (f e "particle")
  check (tag++" prefix count") out.prefixDraws requests.size
  check (tag++" allocation count") out.particles.size allocated.size
  for k in [:allocated.size] do
    let some particle := out.particles[k]? | throw (IO.userError "missing blood allocation")
    particleCheck s!"{tag} particle{k}" particle allocated[k]!
private def runCase (fonts : Fonts) (j : Json) : IO Unit := do
  let tag := s!"case{n (f j "index")}"
  let busy := n (f j "busy")
  let text := channel fonts (declaredState busy 500 true) (i (f j "mode")) (b (f j "noPooling"))
  let text := if b (f j "missingFont") then {text with measure:=fun _ _ => .error "declared font asset absent"} else text
  let random := UnifiedRandom.seed (i (f j "seed"))
  stateCheck (tag++" declared initial") text.state (f j "before")
  rngCheck (tag++" declared initial") random (f (f j "before") "random")
  let mode := n (f j "gameMode")
  let input : Input := {
    damage := i (f j "damage")
    defense := i (f j "defense")
    endurance := num (f j "endurance")
    difficulty := if mode == 2 then .master else if mode == 1 then .expert else .classic
    crit := b (f j "crit")
    creativeGodMode := s (f j "gate") == "god"
    immune := s (f j "gate") == "immune"
    dead := s (f j "gate") == "dead"
    life := 500
    lifeMax := 500
    longInvince := b (f j "longInvince") }
  let out := ordinaryPrefix input (some text) random
  prefixCheck tag out j
  let blood := if out.accepted then OriginalPlayerHurtText.blood
      ({bloodInput out.damage out.lifeAfter (i (f j "direction")) with stoned:=b (f j "stoned")})
      (pool (b (f j "allocate") && i (f j "mode") != 2)) out.text.random
    else ({pool:=pool false,random:=out.text.random} : BloodResult)
  rngCheck (tag++" after blood") blood.random (f (f j "after") "random")
  bloodCheck tag blood (a (f j "events"))
  if i (f j "mode") == 0 && busy == 0 && !(b (f j "missingFont")) then
    let legacy := ordinaryPrefix input none random
    let tail := if legacy.accepted then OriginalPlayerHurtText.blood
        (bloodInput legacy.damage legacy.lifeAfter (i (f j "direction"))) (pool true) legacy.text.random
      else ({pool:=pool false,random:=legacy.text.random} : BloodResult)
    rngCheck (tag++" None compatibility") tail.random (f (f j "after") "random")
private def timeline (fonts : Fonts) (data : Json) : IO Nat := do
  let name := s (f data "name")
  let mut channel := channel fonts (declaredState (n (f data "busy")) 10 false) 0 false
  let mut random := UnifiedRandom.seed 42
  let mut life : Int := 500
  let mut immune := false
  let mut timer : Int := 0
  let mut pool := pool true
  stateCheck (name++" initial") channel.state (f data "initial")
  rngCheck (name++" initial") random (f (f data "initial") "random")
  let mut count := 0
  for row in a (f data "rows") do
    let tag := s!"{name} tick{count}"
    if timer > 0 then
      timer := timer-1
      if timer == 0 then immune := false
    let out := ordinaryPrefix {damage:=11,crit:=count%3==0,life,lifeMax:=500,immune,immuneTime:=timer} (some channel) random
    prefixCheck tag out (Json.mkObj [("result",f row "result"),("after",f row "afterHurt")])
    let blood := if out.accepted then OriginalPlayerHurtText.blood (bloodInput out.damage out.lifeAfter 1) pool out.text.random
      else ({pool,random:=out.text.random} : BloodResult)
    bloodCheck tag blood (a (f row "events"))
    rngCheck (tag++" Hurt tail") blood.random (f (f row "afterHurt") "random")
    random := blood.random
    pool := blood.pool
    life := out.lifeAfter
    immune := out.immune
    timer := out.immuneTime
    let some next := out.text.text | throw (IO.userError "timeline lost pool")
    channel := {next with state:=next.state.advance}
    stateCheck (tag++" after full UpdateCombatText") channel.state (f row "after")
    rngCheck (tag++" after full UpdateCombatText") random (f (f row "after") "random")
    count := count+1
  IO.println s!"PASS {name}: {count} persistent Hurt + shared100 pool updates"
  return count

private def rolledDamage (base : Int) (random : UnifiedRandom) : Int × UnifiedRandom :=
  let (k,random) := random.next (-15) 16
  let value : Float32 := (Int32.ofInt base).toFloat32 * (1+(Int32.ofInt k).toFloat32*0.01)
  let x := value.toFloat
  let lo := x.floor.toInt64.toInt
  let frac := x-Float.ofInt lo
  (if frac < 0.5 then lo else if frac > 0.5 then lo+1 else if lo%2 == 0 then lo else lo+1,random)
private def caller (fonts : Fonts) (data : Json) : IO Nat := do
  let name := s (f data "name")
  let base : Int := if n (f data "type") == 70 then 32 else 26
  let direction : Int := if n (f data "type") == 70 then -1 else 1
  check (name++" SetDefaults metadata") base (i (f (f data "declaration") "damage"))
  let mut channel := channel fonts (declaredState (n (f data "busy")) 10 false) (i (f data "mode")) false
  let mut random := UnifiedRandom.seed 42
  let mut life : Int := 500
  let mut immune := b (f data "immune")
  let mut timer : Int := if immune then 20 else 0
  let mut pool := pool (i (f data "mode") != 2)
  if b (f data "fullDust") then pool := {pool with occupied:=Array.replicate 6000 true}
  stateCheck (name++" initial") channel.state (f data "initial")
  rngCheck (name++" initial") random (f (f data "initial") "random")
  let mut count := 0
  for row in a (f data "rows") do
    let tag := s!"{name} tick{count}"
    if timer > 0 then
      timer := timer-1
      if timer == 0 then immune := false
    let canContact := !immune && !(b (f data "god")) && !(b (f data "miss"))
    let (rolled,next) := if canContact then rolledDamage base random else (0,random)
    let out := if canContact then ordinaryPrefix {damage:=rolled,defense:=3,life,lifeMax:=500,dead:=b (f data "dead")} (some channel) next
      else ({lifeAfter:=life,immune,immuneTime:=timer,text:={text:=some channel,random}} : Prefix)
    let h := f (f row "afterContact") "health"
    check (tag++" life/immune/time") (out.lifeAfter,out.immune,out.immuneTime)
      (i (f h "statLife"),b (f h "immune"),i (f h "immuneTime"))
    let some text := out.text.text | throw (IO.userError "caller lost shared pool")
    stateCheck (tag++" after original contact") text.state (f row "afterContact")
    let blood := if out.accepted then OriginalPlayerHurtText.blood (bloodInput out.damage out.lifeAfter direction) pool out.text.random
      else ({pool,random:=out.text.random} : BloodResult)
    bloodCheck tag blood (a (f row "events"))
    rngCheck (tag++" contact tail") blood.random (f (f row "afterContact") "random")
    random := blood.random
    pool := blood.pool
    life := out.lifeAfter
    immune := out.immune
    timer := out.immuneTime
    channel := {text with state:=text.state.advance}
    stateCheck (tag++" after full UpdateCombatText") channel.state (f row "after")
    rngCheck (tag++" after full UpdateCombatText") random (f (f row "after") "random")
    count := count+1
  IO.println s!"PASS {name}: {count} complete NPCCollision/Hurt and shared100 updates"
  return count

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected native JSON")
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let fonts : Fonts := ⟨Font.parse "Fonts/Combat_Text" (← IO.FS.readFile ".lake/original-player-contact-text/Combat_Text.font"),
    Font.parse "Fonts/Combat_Crit" (← IO.FS.readFile ".lake/original-player-contact-text/Combat_Crit.font")⟩
  if f data "callers" != Json.null then
    let mut count := 0
    for j in a (f data "callers") do count := count+(← caller fonts j)
    IO.println s!"PASS {count} independently advanced complete NPCCollision phases"
    return
  for j in a (f data "cases") do runCase fonts j
  IO.println s!"PASS {(a (f data "cases")).size} complete Player.Hurt cases: text/full100 slots, actual damage, immunity, blood particles/full56 RNG"
  let mut ticks := 0
  for j in a (f data "timelines") do ticks := ticks+(← timeline fonts j)
  IO.println s!"PASS {ticks} continuous Hurt/CombatText updates, no observed state/RNG injection"
