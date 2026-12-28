import Lean.Data.Json
import Lean4Terria.OriginalPlayerLiquidHealth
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
private abbrev Health := OriginalPlayerLiquidHealth.Health
private abbrev HRng := OriginalPlayerLiquidHealth.Rng
private def healthInput (j : Json) : Health := {
  statLife:=i (f j "statLife"),statLifeMax:=i (f j "statLifeMax"),statLifeMax2:=i (f j "statLifeMax2")
  lifeRegen:=i (f j "lifeRegen"),lifeRegenCount:=i (f j "lifeRegenCount"),lifeRegenTime:=num (f j "lifeRegenTime")
  onFire:=b (f j "onFire"),honey:=b (f j "honey"),dead:=b (f j "dead"),lavaWet:=b (f j "lavaWet")
  lavaTime:=i (f j "lavaTime"),lavaMax:=i (f j "lavaMax"),immune:=b (f j "immune"),immuneTime:=i (f j "immuneTime")
  immuneNoBlink:=b (f j "immuneNoBlink"),hurtCooldowns:=(a (f j "hurtCooldowns")).map i
  buffType:=(a (f j "buffType")).map n,buffTime:=(a (f j "buffTime")).map i
  breath:=i (f j "breath"),breathMax:=i (f j "breathMax"),breathCD:=i (f j "breathCD") }
private def healthCheck (tag : String) (h : Health) (j : Json) : IO Unit := do
  check (tag++" life/regen") #[h.statLife,h.statLifeMax,h.statLifeMax2,h.lifeRegen,h.lifeRegenCount]
    (#["statLife","statLifeMax","statLifeMax2","lifeRegen","lifeRegenCount"].map fun k => i (f j k))
  check (tag++" regenTime Float32") h.lifeRegenTime.toBits (n (f j "lifeRegenTime")).toUInt32
  check (tag++" liquid/immune") (h.onFire,h.honey,h.dead,h.lavaWet,h.immune,h.immuneNoBlink)
    (b (f j "onFire"),b (f j "honey"),b (f j "dead"),b (f j "lavaWet"),b (f j "immune"),b (f j "immuneNoBlink"))
  check (tag++" timers/breath") #[h.lavaTime,h.lavaMax,h.immuneTime,h.breath,h.breathMax,h.breathCD]
    (#["lavaTime","lavaMax","immuneTime","breath","breathMax","breathCD"].map fun k => i (f j k))
  check (tag++" cooldowns") h.hurtCooldowns ((a (f j "hurtCooldowns")).map i)
  check (tag++" buff types") h.buffType ((a (f j "buffType")).map n)
  check (tag++" buff time") h.buffTime ((a (f j "buffTime")).map i)
private def rectOf (position : Vec2) (width height : Nat) : Rect :=
  ⟨position.x.toInt32.toInt,position.y.toInt32.toInt,width,height⟩
private def measureFor (fonts : Fonts) (missing : Bool) : Measure :=
  if missing then fun _ _ => .error "declared real font asset absent" else fonts.measure
private def channel (fonts : Fonts) (state : State) (mode : Int) (pooling : Bool)
    (gravity : Float32) (rect : Rect) (missing : Bool) : OriginalCombatTextChannel.Channel :=
  {state,context:={netMode:=mode,noPooling:=pooling,gravity},rect,measure:=measureFor fonts missing}
private def snapshot (tag : String) (h : Health) (rng : HRng) (j : Json) : IO Unit := do
  healthCheck tag h (f j "health")
  rngCheck tag rng.stream (f j "random")
  check (tag++" actual sample count") rng.draws (n (f j "samples"))
  let some text := rng.text | throw (IO.userError (tag++" text channel lost"))
  stateCheck tag text.state j
private def invoke (name : String) (h : Health) (rng : HRng) (amount defense : Int) : Health × HRng :=
  if name == "hurtRegen" then h.hurtLifeRegen amount rng
  else if name == "regen" then
    let (h,_,r) := h.updateLifeRegen 0 rng
    (h,r)
  else
    let (h,_,r) := h.liquidChecks false true defense rng
    (h,r)
private def runCase (fonts : Fonts) (j : Json) : IO Bool := do
  let tag := s!"case{n (f j "index")} {s (f j "operation")}"
  let before := f j "before"
  let h := healthInput (f before "health")
  let text := channel fonts (declaredState (n (f j "busy")) false)
    (i (f j "mode")) (b (f j "pooling")) (num (f j "gravity"))
    (rectOf (vec (f j "position")) (n (f j "width")) (n (f j "height"))) (b (f j "missingFont"))
  let rng : HRng := {stream:=UnifiedRandom.seed (i (f j "seed")),text:=some text}
  snapshot (tag++" initial") h rng before
  let rng := rng.skip (n (f j "prefix"))
  snapshot (tag++" prefix") h rng (f j "afterPrefix")
  let (h,rng) := invoke (s (f j "operation")) h rng (i (f j "amount")) (i (f j "defense"))
  check (tag++" explicit error boundary") rng.boundary.isSome (b (f j "expectedError"))
  let rng := if rng.boundary.isSome then rng else rng.skip (n (f j "suffix"))
  snapshot (tag++" after owner/suffix") h rng (f j "after")
  -- The old API remains a valid assumed-free, single-player RNG contract.
  let legacy := n (f j "busy") == 0 && i (f j "mode") == 0 && !(b (f j "missingFont"))
  if legacy then
    let initial := healthInput (f before "health")
    let r : HRng := {stream:=UnifiedRandom.seed (i (f j "seed"))}
    let (h,r) := invoke (s (f j "operation")) initial (r.skip (n (f j "prefix"))) (i (f j "amount")) (i (f j "defense"))
    let r := r.skip (n (f j "suffix"))
    healthCheck (tag++" default legacy") h (f (f j "after") "health")
    rngCheck (tag++" default legacy") r.stream (f (f j "after") "random")
    check (tag++" legacy sample count") r.draws (n (f (f j "after") "samples"))
    check (tag++" legacy channel stays none") r.text.isNone true
  return legacy
private def otherOwner (fonts : Fonts) (rect : Rect) (rng : HRng) (j : Json) : IO HRng := do
  let some text := rng.text | throw (IO.userError "other owner channel lost")
  let dims := a (f j "area")
  let other : OriginalCombatTextChannel.Channel := {text with rect:=⟨i dims[0]!,i dims[1]!,i dims[2]!,i dims[3]!⟩,measure:=fonts.measure}
  let out ← IO.ofExcept (other.number (i (f j "amount")) healMana (b (f j "dramatic")) (b (f j "dot")) rng.stream)
  check "other owner's returned slot" (out.created.map (·.slot) |>.getD 100) (n (f j "slot"))
  return {rng with stream:=out.random,draws:=rng.draws+out.draws,text:=some {out.channel with rect}}
private def timeline (fonts : Fonts) (data : Json) : IO Nat := do
  let name := s (f data "name")
  let mut h := healthInput (f (f data "initial") "health")
  let busy := n (f data "busy")
  let busyLife := i (f data "busyLife")
  let state : State := {slots := Vector.ofFn fun k =>
    if k.val < busy then {active:=true,lifeTime:=busyLife} else {}}
  let mut rng : HRng := {stream:=UnifiedRandom.seed (i (f data "seed")),text:=some (channel fonts state 0 false 1 ⟨5000,5000,20,42⟩ false)}
  snapshot (name++" initial") h rng (f data "initial")
  let mut ticks := 0
  for row in a (f data "rows") do
    let tag := s!"{name} tick{n (f row "tick")}"
    let rect := rectOf (vec (f row "position")) 20 42
    let some text := rng.text | throw (IO.userError "timeline text channel lost")
    rng := {rng with text:=some {text with rect,context:={text.context with gravity:=num (f row "gravity")}}}
    h := {h with
      onFire := !(b (f data "lava"))
      honey := b (f row "honey")
      lifeRegen := 0
      hurtCooldowns := h.hurtCooldowns.map fun c => if c>0 then c-1 else c}
    if f row "other" != Json.null then rng ← otherOwner fonts rect rng (f row "other")
    snapshot (tag++" before health") h rng (f row "beforeOwner")
    rng := rng.skip 1
    let next := invoke (if b (f data "lava") then "lava" else "regen") h rng 0 0
    h := next.1
    rng := next.2.skip 1
    check (tag++" no hidden failure") rng.boundary.isNone true
    snapshot (tag++" after health") h rng (f row "afterOwner")
    let some text := rng.text | throw (IO.userError "post-health channel lost")
    rng := {rng with text:=some {text with state:=text.state.advance}}
    snapshot (tag++" after full100 text update") h rng (f row "after")
    ticks := ticks+1
  IO.println s!"PASS independent shared-pool timeline {name} ({ticks})"
  return ticks

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected native JSON")
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let fonts : Fonts := ⟨Font.parse "Fonts/Combat_Text" (← IO.FS.readFile ".lake/original-health-combat-text/Combat_Text.font"),
    Font.parse "Fonts/Combat_Crit" (← IO.FS.readFile ".lake/original-health-combat-text/Combat_Crit.font")⟩
  let mut count := 0
  let mut legacy := 0
  for j in a (f data "cases") do
    if ← runCase fonts j then legacy := legacy+1
    count := count+1
  IO.println s!"PASS {count} complete original health cases / {legacy} default legacy API comparisons"
  let mut ticks := 0
  for j in a (f data "timelines") do ticks := ticks+(← timeline fonts j)
  let text := channel fonts {} 0 false (-1) ⟨-3,8,20,42⟩ false
  let before : HRng := {stream:=UnifiedRandom.seed 7,text:=some text,boundary:=some "preserve-marker"}
  let after := before.skip 3
  check "skip preserves boundary" after.boundary before.boundary
  let some kept := after.text | throw (IO.userError "skip discarded channel")
  stateCheck "skip preserves entire shared pool" kept.state (Json.mkObj [("slots",Json.arr (a (f (f (a (f data "cases"))[0]! "before") "slots")))])
  check "skip preserves rectangle/context" (kept.rect.x,kept.rect.y,kept.context.gravity.toBits) ((-3 : Int),(8 : Int),(-1 : Float32).toBits)
  check "skip actual sample count" after.draws 3
  IO.println s!"PASS {ticks} continuous original health+100-slot updates; pool/RNG/boundaries; skip field preservation"
