import Lean.Data.Json
import Lean4Terria.OriginalStarterMelee
import Lean4Terria.OriginalTownCombat
import Lean4Terria.OriginalForestGuideArrow
import Lean4Terria.OriginalForestBird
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

private abbrev Npc := OriginalStarterMelee.Npc
private abbrev Text := OriginalNpcCombatText.State
private def initialPool (busy : Nat) (life : Int := 500) : State :=
  {slots := Vector.ofFn fun k =>
    {active := k.val < busy, lifeTime := if k.val < busy then life else 0,
     velocity := ⟨k.val.toFloat.toFloat32 * 0.125 - 3.5,7⟩}}
private def npcInput (j : Json) : Npc := {
  position := ⟨(vec (f j "position")).x,(vec (f j "position")).y⟩
  velocity := ⟨(vec (f j "velocity")).x,(vec (f j "velocity")).y⟩
  width := n (f j "width"),height := n (f j "height"),life := i (f j "life")
  lifeMax := i (f j "lifeMax"),defense := i (f j "defense"),friendly := b (f j "friendly")
  immortal := b (f j "immortal"),justHit := b (f j "justHit"),knockBackResist := 0.5 }
private def npcCheck (tag : String) (npc : Npc) (j : Json) : IO Unit := do
  check (tag++" life/justHit") (npc.life,npc.justHit) (i (f j "life"),b (f j "justHit"))
  check (tag++" NPC velocity bits") (npc.velocity.x.toBits,npc.velocity.y.toBits)
    ((vec (f j "velocity")).x.toBits,(vec (f j "velocity")).y.toBits)
private def textInput (fonts : Fonts) (pool : State) (j : Json) : Text :=
  {fromNet:=b (f j "fromNet"),fromPlayer:=i (f j "fromPlayer"),netMode:=i (f j "mode"),
   channel:=some {state:=pool,rect:=⟨-999,-999,1,1⟩, context:={netMode:=i (f j "mode"),noPooling:=b (f j "pooling"),gravity:=num (f j "gravity")}, measure:=if b (f j "missing") then fun _ _ => .error "declared actual missing font" else fonts.measure}}
private def snapshot (tag : String) (npc : Npc) (random : UnifiedRandom) (text : Text) (j : Json) : IO Unit := do
  npcCheck tag npc (f j "npc")
  rngCheck tag random (f j "random")
  let some channel := text.channel | throw (IO.userError (tag++" lost channel"))
  stateCheck tag channel.state j
private def delta (before after : UnifiedRandom) : Nat :=
  if after.state.2 ≥ before.state.2 then after.state.2-before.state.2 else after.state.2+55-before.state.2
private def skip (r : UnifiedRandom) (count : Nat) : UnifiedRandom := Id.run do
  let mut r := r
  for _ in [:count] do r := (r.sample).2
  return r
private def runCase (fonts : Fonts) (j : Json) : IO Bool := do
  let tag := s!"strike{n (f j "index")}"; let before := f j "before"
  let npc := npcInput (f before "npc")
  let random := UnifiedRandom.seed (i (f j "seed"))
  let text := textInput fonts (initialPool (n (f j "busy"))) j
  snapshot (tag++" initial") npc random text before
  let out := OriginalStarterMelee.strikeNpcWithText npc (i (f j "damage")) 0 1 (b (f j "crit")) random text
  check (tag++" explicit font boundary") out.text.boundary.isSome (b (f j "expectedError"))
  snapshot (tag++" after") out.npc out.random out.text (f j "after")
  check (tag++" sample count") (delta random out.random) (n (f (f j "after") "samples"))
  if !out.text.boundary.isSome then check (tag++" returned damage") out.damage (i (f j "result"))
  let legacy := n (f j "busy") == 0 && i (f j "mode") == 0 && !(b (f j "missing")) && i (f j "fromPlayer") == 0
  if legacy then
    let (n,d,r) := OriginalStarterMelee.strikeNpc npc (i (f j "damage")) 0 1 (b (f j "crit")) random
    npcCheck (tag++" old API") n (f (f j "after") "npc")
    check "old damage" d out.damage
    rngCheck (tag++" old RNG") r (f (f j "after") "random")
  return legacy
private def otherOwner (fonts : Fonts) (text : Text) (random : UnifiedRandom) (j : Json) : IO (Text × UnifiedRandom) := do
  let some channel := text.channel | throw (IO.userError "other owner lost channel")
  let d := a (f j "area")
  let out ← IO.ofExcept (({channel with rect:=⟨i d[0]!,i d[1]!,i d[2]!,i d[3]!⟩,measure:=fonts.measure}).number
    (i (f j "amount")) healMana (b (f j "dramatic")) false random)
  check "other owner's allocated slot" (out.created.map (·.slot) |>.getD 100) (n (f j "slot"))
  return ({text with channel:=some out.channel},out.random)
private def advanceText (text : Text) : Text :=
  {text with channel:=text.channel.map fun c => {c with state:=c.state.advance}}
private def timeline (fonts : Fonts) (data : Json) : IO Nat := do
  let tag := s (f data "name")
  let mut npc := npcInput (f (f data "initial") "npc")
  let mut random := UnifiedRandom.seed (i (f data "seed"))
  let mut text : Text := {fromPlayer:=255,channel:=some {state:=initialPool (n (f data "busy")) (i (f data "busyLife")), context:={noPooling:=b (f data "pooling")},rect:=⟨-999,-999,1,1⟩,measure:=fonts.measure}}
  let mut samples := 0
  snapshot (tag++" initial") npc random text (f data "initial")
  for row in a (f data "rows") do
    let tag := s!"{tag} tick{n (f row "tick")}"
    let p := vec (f row "position")
    npc := {npc with position:=⟨p.x,p.y⟩,justHit:=false}
    text := {text with fromNet:=b (f row "fromNet"),channel:=text.channel.map fun c =>
      {c with context:={c.context with gravity:=num (f row "gravity")}}}
    if f row "other" != Json.null then
      let (t,r) ← otherOwner fonts text random (f row "other")
      samples := samples + delta random r; text:=t; random:=r
    snapshot (tag++" before") npc random text (f row "beforeOwner")
    random := skip random 1; samples:=samples+1
    let out := OriginalStarterMelee.strikeNpcWithText npc (i (f row "amount")) 0 1 (b (f row "crit")) random text
    check (tag++" no hidden boundary") out.text.boundary.isNone true
    samples:=samples+delta random out.random; npc:=out.npc; random:=out.random; text:=out.text
    if i (f data "type") == 22 then
      let (panic,r) := random.next 0 300
      let expectedAi := a (f (f (f row "afterOwner") "npc") "ai")
      check (tag++" panic draw after text") ((300+panic).toFloat.toFloat32.toBits) (n expectedAi[1]!).toUInt32
      random:=r; samples:=samples+1
    random:=skip random 1; samples:=samples+1
    snapshot (tag++" after owner") npc random text (f row "afterOwner")
    check (tag++" actual samples") samples (n (f (f row "afterOwner") "samples"))
    text:=advanceText text
    snapshot (tag++" after independent full pool update") npc random text (f row "after")
  IO.println s!"PASS continuous full StrikeNPC_Inner {tag} ({(a (f data "rows")).size})"
  return (a (f data "rows")).size

private def townTarget (n : Npc) : OriginalTownCombat.Target :=
  {typeId:=22,townNPC:=true,position:=n.position,velocity:=n.velocity,width:=n.width,height:=n.height,
   life:=n.life,lifeMax:=n.lifeMax,defense:=n.defense,direction:=0,immune255:=0,friendlyRegen:=0}
private def contact (npc : Npc) (text : Text) (random : UnifiedRandom) (type amount : Int) :
    IO (Npc × Text × UnifiedRandom × Option Int) := do
  if type == 22 then
    let attacker : OriginalTownCombat.Other := {slot:=1,typeId:=1,active:=true,friendly:=false,damage:=amount, position:=⟨npc.position.x-20,npc.position.y⟩,width:=23,height:=45}
    let (t,hit,_,r) ← IO.ofExcept (OriginalTownCombat.hurt 0 #[attacker] {text} {enabled:=false} random (townTarget npc))
    let some hit := hit | throw (IO.userError "contact did not strike")
    return ({npc with life:=t.life,velocity:=t.velocity,justHit:=hit.text.boundary.isNone},hit.text,r,hit.panic)
  else
    let bird : OriginalForestBird.Bird := {kind:=.bird,position:=npc.position,velocity:=npc.velocity, width:=npc.width,height:=npc.height,life:=npc.life,lifeMax:=npc.lifeMax,friendly:=npc.friendly}
    let (bird,r,text) := OriginalForestBird.strikeByHostileWithText bird amount (npc.position.x-8.5) {} ⟨random.state.1,random.state.2⟩ text
    return ({npc with life:=bird.life,velocity:=bird.velocity,justHit:=bird.justHit},text,⟨r.table,r.inext⟩,none)
private def ownerCase (fonts : Fonts) (j : Json) : IO Unit := do
  let tag := s!"owner{n (f j "index")} type{i (f j "type")}"
  let npc := npcInput (f (f j "before") "npc")
  let random := UnifiedRandom.seed (i (f j "seed"))
  let text := {textInput fonts (initialPool (n (f j "busy"))) j with fromPlayer:=255}
  snapshot (tag++" initial") npc random text (f j "before")
  let (npc,text,r,panic) ← contact npc text random (i (f j "type")) (i (f j "amount"))
  check (tag++" explicit boundary") text.boundary.isSome (b (f j "expectedError"))
  snapshot (tag++" after") npc r text (f j "after")
  check (tag++" samples") (delta random r) (n (f (f j "after") "samples"))
  if let some panic := panic then
    check (tag++" town panic") panic ((num (a (f (f (f j "after") "npc") "ai"))[1]!).toInt32.toInt)
private def ownerTimeline (fonts : Fonts) (data : Json) : IO Nat := do
  let name := s (f data "name")
  let mut npc := npcInput (f (f data "initial") "npc")
  let mut random := UnifiedRandom.seed (i (f data "seed"))
  let mut text : Text := {fromPlayer:=255,channel:=some {state:=initialPool (n (f data "busy")) (i (f data "busyLife")), context:={noPooling:=b (f data "pooling")},rect:=⟨-999,-999,1,1⟩,measure:=fonts.measure}}
  let mut samples := 0
  snapshot (name++" initial") npc random text (f data "initial")
  for row in a (f data "rows") do
    let tag := s!"{name} tick{n (f row "tick")}"
    let p := vec (f row "position")
    npc:={npc with position:=⟨p.x,p.y⟩,justHit:=false}
    text:={text with channel:=text.channel.map fun c => {c with context:={c.context with gravity:=num (f row "gravity")}}}
    if f row "other" != Json.null then
      let (t,r) ← otherOwner fonts text random (f row "other")
      samples:=samples+delta random r; text:=t; random:=r
    snapshot (tag++" before") npc random text (f row "beforeOwner")
    random:=skip random 1; samples:=samples+1
    let (nextNpc,t,r,_) ← contact npc text random (i (f data "type")) (i (f row "amount"))
    samples:=samples+delta random r; npc:=nextNpc; text:=t; random:=skip r 1; samples:=samples+1
    check (tag++" no hidden boundary") text.boundary.isNone true
    snapshot (tag++" after owner") npc random text (f row "afterOwner")
    check (tag++" samples") samples (n (f (f row "afterOwner") "samples"))
    text:=advanceText text
    snapshot (tag++" after independent pool update") npc random text (f row "after")
  IO.println s!"PASS continuous full BeHurtByOtherNPC {name} ({(a (f data "rows")).size})"
  return (a (f data "rows")).size

private def ownerApiChecks (fonts : Fonts) : IO Unit := do
  let initial : Text := {channel:=some {state:=initialPool 99,context:={},rect:=⟨0,0,1,1⟩,measure:=fonts.measure}}
  let random := UnifiedRandom.seed 42
  let npc : Npc := {position:=⟨4900,4900⟩,width:=200,height:=200,life:=1,lifeMax:=500000,defense:=0}
  let checkFull (tag : String) (text : Text) : IO Unit := do
    let some channel := text.channel | throw (IO.userError (tag++" lost channel"))
    check (tag++" committed pool") channel.state.firstFreeSlot 100
    check (tag++" requested body") (channel.rect.x,channel.rect.y,channel.rect.w,channel.rect.h)
      ((4900 : Int),(4900 : Int),(200 : Int),(200 : Int))
    check (tag++" exact color/DOT") ((channel.state.slots.getD 99 {}).color.packed,(channel.state.slots.getD 99 {}).dot)
      (damagedHostile.packed,false)
  let effects : OriginalStarterMelee.OnStrike := fun _ _ _ strike =>
    let poolPresent := strike.text.channel.any fun c => c.state.firstFreeSlot == 100
    (#[],skip strike.random (if poolPresent then 1 else 9))
  let kills : OriginalStarterMelee.OnKill := fun _ _ r => (#[],skip r 1)
  let owner : OriginalStarterMelee.Owner := {position:=⟨5000,5000⟩,meleeCrit:=0}
  let (_,_,hits,r,text) := OriginalStarterMelee.meleeHitNpcsWithText OriginalStarterMelee.woodenSword owner
    {itemAnimation:=19,itemAnimationMax:=20} ⟨4900,4900,200,200⟩ #[npc,npc] none random kills effects initial
  check "sword attack cooldown keeps one hit" hits.size 1
  checkFull "sword" text
  check "sword text before dust and loot RNG" r.state (skip random 6).state
  let frame := OriginalStarterMelee.useFrame OriginalStarterMelee.woodenSword owner {} true ⟨5000,5000⟩
    #[npc] none random kills effects initial
  check "ItemCheck caller actual hit" frame.hits.size 1
  checkFull "ItemCheck" frame.text
  check "ItemCheck text before effects" frame.random.state (skip random 6).state
  let stab : OriginalStarterMelee.Stab := {position:=⟨5000,5000⟩,velocity:=⟨2.1,0⟩,damage:=7,knockBack:=0}
  let (_,_,hits,r,_,text) := stab.updateFrameWithText owner 1 0 #[npc,npc] none random kills effects initial
  check "stab first pass hits two NPCs" hits.size 2
  checkFull "stab" text
  check "stab each text allocation precedes its effects" r.state (skip random 14).state
  let grid : OriginalCollision.Grid := {width:=400,height:=500,tileAt:=fun _ _ => default,rules:=fun _ => {}}
  let arrow : OriginalForestGuideArrow.Arrow := {position:=⟨5000,5000⟩,velocity:=⟨0,0⟩,owner:=0,damage:=7,knockback:=0}
  let ctx : OriginalForestGuideArrow.Context := {grid,text:={initial with fromPlayer:=255},onStrike:=effects,onKill:=kills}
  let step := OriginalForestGuideArrow.step ctx arrow #[some {npc}] random {enabled:=false}
  check "Guide arrow actual hit" step.hit.isSome true
  checkFull "Guide arrow" step.text
  check "Guide text before effects/loot" step.random.state (skip random 5).state
  let bird : OriginalForestBird.Bird := {kind:=.bird,position:=⟨5000,5000⟩,life:=500000,lifeMax:=500000, friendly:=false,catchableNPCTempImmunityCounter:=0}
  let step := OriginalForestBird.update {grid,worldSurface:=80,rockLayer:=200} #[] ⟨random.state.1,random.state.2⟩ bird 18000
    (hostileHit:=fun _ => some (9,4990)) (text:={initial with fromPlayer:=255})
  let some channel := step.text.channel | throw (IO.userError "bird update dropped channel")
  check "bird update commits pool" channel.state.firstFreeSlot 100
  check "bird update threads stream" (step.rng.table,step.rng.inext) (skip random 3).state
  let bad := {initial with channel:=initial.channel.map fun c => {c with measure:=fun _ _ => .error "missing-real-font"}}
  let (_,ns,hits,r,_,text) := stab.updateFrameWithText owner 1 0 #[npc,npc] none random kills effects bad
  check "stab error recorded" text.boundary.isSome true
  check "stab font error stops at first attempt" hits.size 1
  check "stab font error before immunity" (ns[0]!.life,ns[0]!.immune) (npc.life,(0 : Nat))
  check "stab font error before effects and second hit" r.state (skip random 4).state
  let step := OriginalForestGuideArrow.step {ctx with text:=bad} arrow #[some {npc}] random {enabled:=false}
  check "Guide font boundary" step.text.boundary.isSome true
  check "Guide font error before hit result/timeLeft/effects" (step.hit.isNone,step.arrow.timeLeft) (true,(1200 : Nat))
  check "Guide font error RNG" step.random.state (skip random 1).state
  let frozen := {initial with boundary:=some "stop marker"}
  let strike := OriginalStarterMelee.rollAndStrike npc 7 0 0 1 2 random frozen
  check "pending boundary stops crit/variance/prefix" strike.random.state random.state
  let frame := OriginalStarterMelee.useFrame OriginalStarterMelee.woodenSword owner {} true ⟨5000,5000⟩
    #[npc] none random kills effects frozen
  check "pending boundary stops ItemCheck" (frame.started,frame.use.itemAnimation,frame.text.boundary) (false,(0 : Nat),frozen.boundary)
  -- Fixed NPC contact/npcProj owners cannot inherit a player owner's flags.
  let inherited := {bad with fromPlayer:=0,fromNet:=true}
  let largeNpc := {npc with life:=500000}
  let (n,t,r,_) ← contact {largeNpc with width:=23,height:=45,defense:=5,friendly:=true} inherited random 22 70000
  check "town fixed owner255 gate and no font access" t.boundary.isNone true
  let some c := t.channel | throw (IO.userError "town fixed-owner channel lost")
  check "town fixed owner255 skips text" c.state.firstFreeSlot 99
  check "town fixed owner255 panic only after variance" r.state (skip random 2).state
  check "town fixed owner changes actual life" (decide (n.life < 500000)) true
  let (_,t,r,_) ← contact {largeNpc with width:=14,height:=14,defense:=0} inherited random 74 70000
  check "bird fixed owner255 gate and no font access" t.boundary.isNone true
  check "bird fixed contact flags" (t.fromPlayer,t.fromNet) ((255 : Int),false)
  check "bird fixed owner255 only variance RNG" r.state (skip random 1).state
  let step := OriginalForestGuideArrow.step {ctx with text:=inherited,onStrike:=OriginalStarterMelee.noStrikeEffects,onKill:=fun _ _ r => (#[],r)} {arrow with damage:=70000}
    #[some {npc:=largeNpc}] random {enabled:=false}
  check "Guide fixed npcProj gate and no font access" step.text.boundary.isNone true
  check "Guide fixed owner255 only variance RNG" step.random.state (skip random 1).state
  check "Guide fixed npcProj flags" (step.text.fromPlayer,step.text.fromNet) ((255 : Int),false)
  IO.println "PASS public sword/ItemCheck/stab/Guide/bird channels, per-hit effects/loot, and font-error boundaries"

def main (args : List String) : IO Unit := do
  let fonts : Fonts := ⟨Font.parse "Fonts/Combat_Text" (← IO.FS.readFile ".lake/original-npc-combat-text/Combat_Text.font"),
    Font.parse "Fonts/Combat_Crit" (← IO.FS.readFile ".lake/original-npc-combat-text/Combat_Crit.font")⟩
  for path in args do
    let data ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
    let mut cases := 0; let mut legacy := 0; let mut ticks := 0
    for j in a (f data "cases") do
      if ← runCase fonts j then legacy:=legacy+1
      cases:=cases+1
    for j in a (f data "timelines") do ticks:=ticks+(← timeline fonts j)
    for j in a (f data "ownerCases") do ownerCase fonts j; cases:=cases+1
    for j in a (f data "ownerTimelines") do ticks:=ticks+(← ownerTimeline fonts j)
    IO.println s!"PASS {cases} full original owner calls; {ticks} continuous ticks; {legacy} legacy checks"
  ownerApiChecks fonts
