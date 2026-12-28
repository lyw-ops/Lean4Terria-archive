import Lean.Data.Json
import Lean4Terria.OriginalBloodDust
import Lean4Terria.OriginalPlayerHurtEffects
import Lean4Terria.OriginalPlayerHurtText
open Lean Lean4Terria OriginalForestGuideArrow
private def a (j : Json) := j.getArr?.toOption.getD #[]
private def n (j : Json) := j.getNat?.toOption.getD 0
private def i (j : Json) := j.getInt?.toOption.getD 0
private def b (j : Json) := j.getBool?.toOption.getD false
private def s (j : Json) := j.getStr?.toOption.getD ""
private def f := Json.getObjValD
private def num (j : Json) := Float32.ofBits (n j).toUInt32
private def vec (j : Json) : OriginalCollision.Vector := ⟨num (a j)[0]!,num (a j)[1]!⟩
private def check [BEq α] [Repr α] (label : String) (x y : α) : IO Unit := do
  unless x == y do throw (IO.userError s!"{label}: Lean {repr x}, original {repr y}")
private def rngCheck (tag : String) (rng : UnifiedRandom) (j : Json) : IO Unit := do
  check (tag++" RNG index") rng.state.2 (n (f j "index"))
  check (tag++" full RNG") (rng.state.1.map Int32.toInt) ((a (f j "table")).map i)
private def rgba (j : Json) : UInt32 :=
  let v := (n j).toUInt32
  ((v &&& 255) <<< 24) ||| (((v >>> 8) &&& 255) <<< 16) ||| (((v >>> 16) &&& 255) <<< 8) ||| (v >>> 24)
private def particle (tag : String) (p : DustParticle) (j : Json) : IO Unit := do
  check (tag++" identity") (p.slot,p.request.typeId) (n (f j "slot"),n (f j "type"))
  check (tag++" position") (p.position.x.toBits,p.position.y.toBits) ((vec (f j "position")).x.toBits,(vec (f j "position")).y.toBits)
  check (tag++" velocity") (p.velocity.x.toBits,p.velocity.y.toBits) ((vec (f j "velocity")).x.toBits,(vec (f j "velocity")).y.toBits)
  check (tag++" scale/rotation") (p.scale.toBits,p.rotation.toBits) ((num (f j "scale")).toBits,(num (f j "rotation")).toBits)
  check (tag++" alpha/color") (p.request.alpha,p.request.color) (i (f j "alpha"),rgba (f j "color"))
  check (tag++" noGravity") p.noGravity (b (f j "noGravity"))
  check (tag++" native default fields") ((0 : UInt32),false,false,true,true,true)
    ((n (f j "fadeIn")).toUInt32,b (f j "noLight"),b (f j "noLightEmittance"),b (f j "firstFrame"),b (f j "customNull"),b (f j "shaderNull"))
  check (tag++" frame") #[p.frame.x,p.frame.y,p.frame.w,p.frame.h] ((a (f j "frame")).map i)
private def particles (tag : String) (actual : Array DustParticle) (j : Json) : IO Unit := do
  let actual := actual.qsort (fun x y => x.slot < y.slot)
  let expected := a (f j "particles")
  check (tag++" active count") actual.size expected.size
  for k in [:actual.size] do
    let some p := actual[k]? | throw (IO.userError "particle index missing")
    particle s!"{tag} slot{p.slot}" p expected[k]!
private def request (j : Json) : DustRequest := {
  position := vec (f j "position"),width := n (f j "width"),height := n (f j "height"),typeId := n (f j "type")
  alpha := i (f j "alpha"),color := rgba (f j "color"),scale := num (f j "scale"),speed := vec (f j "speed") }
private def sprite (tag : String) (actual : OriginalForestChatLayout.Sprite) (expected : Json) : IO Unit := do
  check (tag++" texture") actual.tex (s (f expected "texture"))
  let values := (f expected "values").getObjValD
  let fields := #[actual.sourceX,actual.sourceY,actual.sourceW,actual.sourceH,actual.destX,actual.destY,
    actual.destW,actual.destH,actual.originX,actual.originY,actual.rotSin,actual.rotCos,actual.depth]
  let names := #["sourceX","sourceY","sourceW","sourceH","destinationX","destinationY",
    "destinationW","destinationH","originX","originY","rotationSin","rotationCos","depth"]
  for k in [:fields.size] do check (tag++" "++names[k]!) fields[k]!.toBits (n (values names[k]!)).toUInt32
  check (tag++" color/effects") (actual.color,actual.effects) ((n (values "color")).toUInt32,n (values "effects"))
private def scenario (data : Json) : IO Unit := do
  let name := s (f data "name")
  let mut particles' : Array DustParticle := #[]
  let mut rng := UnifiedRandom.seed (n (f data "seed"))
  let mut pool : DustPool := { capacity := 6000, drawBudget := n (f data "cap") }
  for row in a (f data "rows") do
    let tick := n (f row "tick")
    let tag := s!"{name} tick{tick}"
    let view : Viewport := {position := vec (f row "camera"),width := 1920,height := n (f data "height")}
    pool := {pool with viewport := some view}
    particles (tag++" before") particles' (f row "before")
    check (tag++" before density") pool.density.toBits (n (f (f row "before") "density")).toUInt32
    rngCheck (tag++" before") rng (f (f row "before") "random")
    for q in a (f row "requests") do
      rngCheck (tag++" before NewDust") rng (f q "beforeRandom")
      let (nextPool,born,nextRng) := pool.create (request q) rng
      pool := nextPool
      rng := nextRng
      match born with
      | none => check (tag++" failed allocation") (6000 : Nat) (n (f q "slot"))
      | some p =>
        let p := {p with noGravity := b (f q "noGravity")}
        particle (tag++" birth") p (f q "born")
        particles' := particles'.push p
      rngCheck (tag++" after NewDust") rng (f q "afterRandom")
    particles (tag++" after births") particles' (f row "afterBirth")
    check (tag++" birth density") pool.density.toBits (n (f (f row "afterBirth") "density")).toUInt32
    particles' := OriginalBloodDust.advanceParticles particles' pool.drawBudget view
    -- Every live particle remains represented; release vanished slots for next births.
    pool := {pool with occupied := Array.replicate pool.capacity false, density := 0}
    pool := pool.occupy particles'
    particles (tag++" after UpdateDust") particles' (f row "after")
    check (tag++" update density") pool.density.toBits (n (f (f row "after") "density")).toUInt32
    rngCheck (tag++" after UpdateDust") rng (f (f row "after") "random")
    for d in a (f row "draws") do
      rngCheck (tag++" before DrawDust") rng (f d "beforeRandom")
      check (tag++" external light") (rgba (f row "light")) (rgba (f d "light"))
      let output := OriginalBloodDust.drawParticles particles' pool.drawBudget view (fun _ _ => rgba (f row "light"))
      let expected := a (f d "sprites")
      check (tag++" sprite count") output.sprites.size expected.size
      for k in [:expected.size] do sprite s!"{tag} sprite{k}" output.sprites[k]! expected[k]!
      particles' := output.particles
      pool := pool.withLiveParticles particles' pool.density
      particles (tag++" after DrawDust") particles' (f d "after")
      check (tag++" draw density") pool.density.toBits (n (f (f d "after") "density")).toUInt32
      check (tag++" full GPU restoration seam calls") (1 : Nat) (n (f d "gpuRestoreCalls"))
      rngCheck (tag++" after DrawDust") rng (f d "afterRandom")
    particles (tag++" final after draws") particles' (f row "afterDraw")
    for c in a (f row "colors") do
      let some p := particles'.find? fun p => p.slot == n (f c "slot") | throw (IO.userError (tag++" missing color slot"))
      let (base,overlay) := OriginalBloodDust.drawColors p (rgba (f c "light"))
      check (tag++" GetAlpha") base (rgba (f c "alpha"))
      check (tag++" GetColor") overlay (rgba (f c "overlay"))

private def runBlood (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected native JSON")
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let mut passed := 0
  let mut failed := 0
  for sc in a (f data "scenarios") do
    try
      scenario sc
      passed := passed + 1
      IO.println s!"PASS {s (f sc "name") }"
    catch e =>
      failed := failed + 1
      IO.println s!"FIRST DIFFERENCE {e.toString}"
  let mut alphaPassed := 0
  for c in a (f data "alphaMatrix") do
    let req : DustRequest := {position := ⟨0,0⟩,width:=16,height:=16,typeId:=n (f c "type"),alpha:=i (f c "alpha"),color:=rgba (f c "color")}
    let p : DustParticle := {slot:=0,request:=req,position:=⟨0,0⟩,velocity:=⟨0,0⟩,frame:=⟨0,0,8,8⟩,scale:=1}
    let (base,over) := OriginalBloodDust.drawColors p (rgba (f c "light"))
    check s!"alpha-matrix{alphaPassed} base" base (rgba (f c "result"))
    check s!"alpha-matrix{alphaPassed} overlay" over (rgba (f c "overlay"))
    alphaPassed := alphaPassed+1
  IO.println s!"BLOOD {passed} pass / {failed} fail; {alphaPassed} GetAlpha/GetColor pairs"
  if failed>0 then throw (IO.userError "baseline differences detected")

private abbrev AudioState := OriginalPlayerHurtEffects.State
private abbrev AudioResult := OriginalPlayerHurtEffects.Result
private abbrev TextState := OriginalCombatText.State
private abbrev Fonts := OriginalCombatText.Fonts
private def initialAudio (seed : Int) (occupied : Bool) : AudioState := {
  pitchRandom:=some (UnifiedRandom.seed (seed+100000))
  nextRef:=if occupied then 10 else 0
  slots:=if !occupied then #[] else
    #[ ("male:0",0),("male:1",1),("male:2",2),("female:0",3),("female:1",4),("female:2",5),
       ("dig:0",6),("dig:1",7),("dig:2",8),("trackable:317",9)] }
private def audioCheck (tag : String) (state : AudioState) (j : Json) : IO Unit := do
  check (tag++" next sound reference") state.nextRef (n (f j "nextRef"))
  let slots := a (f j "slots")
  check (tag++" audio slot count") state.slots.size slots.size
  for pair in state.slots do
    let some native := slots.find? (fun v => s (f v "key") == pair.1) |
      throw (IO.userError s!"{tag} missing sound slot {pair.1}")
    check (tag++" slot "++pair.1) pair.2 (n (f native "id"))
private def soundSnapshot (tag : String) (state : AudioState) (r : UnifiedRandom) (seed : Int) (j : Json) : IO Unit := do
  audioCheck tag state (f j "audio")
  rngCheck tag r (f j "random")
  let some pitch := state.pitchRandom | throw (IO.userError "lost independent pitch random")
  rngCheck (tag++" independent pitch") pitch (f j "styleRandom")
  rngCheck (tag++" unchanged style-selection random") (UnifiedRandom.seed (seed+200000)) (f j "legacyRandom")
private def ctxFor (j : Json) : OriginalTileHitEffects.Context := {
  audioSupported:=b (f j "audio"),dedicatedServer:=b (f j "ded"),generating:=b (f j "generating")
  netMode:=i (f j "mode"),soundVolume:=if f j "volume" == Json.null then 1 else num (f j "volume")
  cameraCenter:=vec (f (f j "context") "center"),maxWorldViewWidth:=(i (f (f j "context") "worldWidth")).toFloat.toFloat32
  attenuationDistance:=num (f (f j "context") "attenuation") }
private def voiceFor (j : Json) (full : Bool := false) : OriginalPlayerHurtEffects.Voice := {
  position:=⟨if n (f j "where") == 2 then 10000.25 else 5000.25,5000.75⟩
  whoAmI:=if n (f j "where") == 0 then 0 else 1,myPlayer:=0
  voiceVariant:=i (f j "voice"),voiceOverride:=i (f j "forced")
  voicePitchOffset:=if full then 0.33 else num (f j "pitch"),stoned:=b (f j "stoned") }
private def delta (before after : UnifiedRandom) : Nat :=
  if after.state.2 ≥ before.state.2 then after.state.2-before.state.2 else after.state.2+55-before.state.2
private def soundEvents (tag : String) (before : UnifiedRandom) (result : AudioResult) (events : Array Json) : IO Unit := do
  let kinds := events.map fun e => s (f e "kind")
  let mut expected := #[]
  if result.request.isSome then expected:=expected.push "request"
  if let some start := result.played then
    if start.stoppedRef.isSome then expected:=expected.push "Stop"
    expected:=expected++#["create","setVolume","setPan","setPitch"]
    if start.sound.request.typeId == 0 then expected:=expected.push "setPitch"
    expected:=expected++#["setVolume","Play"]
  if result.request.isSome then expected:=expected.push "return"
  check (tag++" exact ordered native audio operations") expected kinds
  let mut firstVolume := true
  for event in events do
    let kind := s (f event "kind")
    if kind == "request" then
      let some q := result.request | throw (IO.userError "unexpected native request")
      check (tag++" canonical request") (q.typeId,q.x,q.y,q.style,q.volumeScale.toBits,q.pitchOffset.toBits)
        (n (f event "type"),i (f event "x"),i (f event "y"),n (f event "style"),(n (f event "volumeScale")).toUInt32,(n (f event "pitchOffset")).toUInt32)
      rngCheck (tag++" request after text, before legacy sample") before (f event "random")
      let some pitch := result.state.pitchRandom | throw (IO.userError "lost pitch stream")
      rngCheck (tag++" pitch evaluated before canonical/backend gate") pitch (f event "styleRandom")
    else if kind == "return" then
      check (tag++" audible return") result.played.isSome (b (f event "played"))
      rngCheck (tag++" sound return") result.random (f event "random")
      if let some start := result.played then
        check (tag++" native played instance") start.instanceRef (n (f event "id"))
        check (tag++" final volume/pan/pitch bits") (start.sound.volume.toBits,start.sound.pan.toBits,start.sound.pitch.toBits)
          ((n (f event "volume")).toUInt32,(n (f event "pan")).toUInt32,(n (f event "pitch")).toUInt32)
    else
      let some start := result.played | throw (IO.userError "device event without sound")
      if kind == "Stop" then
        check (tag++" stop regardless of old Playing/Paused/Stopped state") start.stoppedRef (some (n (f event "id")))
      else check (tag++" sound instance reference") start.instanceRef (n (f event "id"))
      if kind == "create" then check (tag++" original sound asset") start.asset (s (f event "asset"))
      if kind == "setPan" then check (tag++" pan setter") start.sound.pan.toBits (n (f event "value")).toUInt32
      if kind == "setPitch" then check (tag++" pitch setter") start.sound.pitch.toBits (n (f event "value")).toUInt32
      if kind == "setVolume" then
        if firstVolume then
          check (tag++" volumeScale applied after first volume setter") start.sound.volume.toBits
            ((num (f event "value")*start.sound.request.volumeScale).toBits)
          firstVolume:=false
        else check (tag++" final volume setter") start.sound.volume.toBits (n (f event "value")).toUInt32
      let stage := if start.sound.request.typeId == 0 && (kind == "Stop" || kind == "create" || kind == "setPan" ||
          kind == "setVolume" && firstVolume == false && kinds.findIdx? (· == "setVolume") == events.findIdx? (· == event)) then
          (before.next 0 3).2
        else result.random
      rngCheck (tag++" device operation stream "++kind) stage (f event "random")
private def soundCase (j : Json) : IO Unit := do
  let seed := i (f j "seed")
  let state := initialAudio seed (b (f j "occupied"))
  let r := UnifiedRandom.seed seed
  let tag := s!"sound{n (f j "index")}"
  soundSnapshot (tag++" before") state r seed (f j "before")
  let out := OriginalPlayerHurtEffects.play (voiceFor j) (ctxFor j) state r
  check (tag++" supported") out.boundary.isNone true
  soundEvents tag r out (a (f j "events"))
  soundSnapshot (tag++" after") out.state out.random seed (f j "after")

private def entryCheck (tag : String) (e : OriginalCombatText.Entry) (j : Json) : IO Unit := do
  check (tag++" active/text") (e.active,e.text) (b (f j "active"),s (f j "text"))
  check (tag++" position") (e.position.x.toBits,e.position.y.toBits) ((vec (f j "position")).x.toBits,(vec (f j "position")).y.toBits)
  check (tag++" velocity") (e.velocity.x.toBits,e.velocity.y.toBits) ((vec (f j "velocity")).x.toBits,(vec (f j "velocity")).y.toBits)
  check (tag++" alpha/dir") (e.alpha.toBits,e.alphaDir) ((num (f j "alpha")).toBits,i (f j "alphaDir"))
  check (tag++" scale/rotation") (e.scale.toBits,e.rotation.toBits) ((num (f j "scale")).toBits,(num (f j "rotation")).toBits)
  check (tag++" color/lifetime") (e.color.packed,e.lifeTime) ((n (f j "color")).toUInt32,i (f j "lifeTime"))
  check (tag++" crit/dot") (e.crit,e.dot) (b (f j "crit"),b (f j "dot"))
private def textsCheck (tag : String) (state : TextState) (j : Json) : IO Unit := do
  let entries := a (f j "slots")
  check "fixed text pool size" entries.size 100
  for k in [:100] do entryCheck s!"{tag} text{k}" (state.slots.getD k {}) entries[k]!
private def initialTexts (busy : Nat) : TextState :=
  {slots:=Vector.ofFn fun k => if k.val < busy then {active:=true,lifeTime:=10} else {}}
private structure Carry where
  life : Int := 500
  immune : Bool := false
  immuneTime : Int := 0
  text : TextState
  sound : AudioState
  random : UnifiedRandom
  pool : DustPool
  dust : Array DustParticle := #[]
  samples : Nat := 0
private def initialCarry (j : Json) (occupied : Bool) : Carry := {
  text:=initialTexts (n (f j "busy")),sound:=initialAudio (i (f j "seed")) occupied,random:=UnifiedRandom.seed (i (f j "seed"))
  pool:={viewport:=some ⟨⟨4500,4500⟩,1920,1080⟩, occupied:=if b (f j "fullDust") then Array.replicate 6000 true else #[]} }
private def hurtParticles (tag : String) (ps : Array DustParticle) (j : Json) : IO Unit := do
  let expected := a (f j "particles")
  check (tag++" active blood count") ps.size expected.size
  for p in ps do
    let some e := expected.find? (fun e => n (f e "slot") == p.slot) | throw (IO.userError "missing blood slot")
    check (tag++" blood physical type") p.request.typeId (n (f e "type"))
    check (tag++" blood position") (p.position.x.toBits,p.position.y.toBits) ((vec (f e "position")).x.toBits,(vec (f e "position")).y.toBits)
    check (tag++" blood velocity") (p.velocity.x.toBits,p.velocity.y.toBits) ((vec (f e "velocity")).x.toBits,(vec (f e "velocity")).y.toBits)
    check (tag++" blood scale/rotation") (p.scale.toBits,p.rotation.toBits) ((num (f e "scale")).toBits,(num (f e "rotation")).toBits)
    check (tag++" blood flags") (p.request.alpha,p.request.color,p.noGravity) (i (f e "alpha"),rgba (f e "color"),b (f e "noGravity"))
    check (tag++" blood frame") #[p.frame.x,p.frame.y,p.frame.w,p.frame.h] ((a (f e "frame")).map i)
private def carryCheck (tag : String) (m : Carry) (seed : Int) (j : Json) : IO Unit := do
  check (tag++" health") (m.life,m.immune,m.immuneTime)
    (i (f (f j "health") "statLife"),b (f (f j "health") "immune"),i (f (f j "health") "immuneTime"))
  check (tag++" sample count") m.samples (n (f j "samples"))
  soundSnapshot tag m.sound m.random seed j
  textsCheck tag m.text j
  hurtParticles tag m.dust j
private def applyHurt (fonts : Fonts) (j : Json) (m : Carry) (crit : Bool) : Carry × AudioResult × Bool := Id.run do
  let voice := voiceFor j true
  let channel : OriginalCombatTextChannel.Channel := {
    state:=m.text,context:={},rect:=⟨voice.position.x.toInt32.toInt,voice.position.y.toInt32.toInt,20,42⟩
    measure:=if b (f j "missing") then fun _ _ => .error "declared absent actual font" else fonts.measure}
  let hurtPrefix := OriginalPlayerHurtText.ordinaryPrefix
    {damage:=9,life:=m.life,lifeMax:=500,crit,immune:=(m.immune && voice.whoAmI == voice.myPlayer),immuneTime:=m.immuneTime} (some channel) m.random
  let text := hurtPrefix.text.text.map (·.state) |>.getD m.text
  let m := {m with text,random:=hurtPrefix.text.random,samples:=m.samples+delta m.random hurtPrefix.text.random}
  if hurtPrefix.boundary.isSome || !hurtPrefix.accepted then
    return (m,{state:=m.sound,random:=m.random},hurtPrefix.boundary.isSome)
  let m := {m with life:=m.life-hurtPrefix.damage,immune:=hurtPrefix.immune,immuneTime:=hurtPrefix.immuneTime}
  let audio := OriginalPlayerHurtEffects.play voice (ctxFor j) m.sound m.random
  let m := {m with sound:=audio.state,random:=audio.random,samples:=m.samples+delta m.random audio.random}
  if audio.boundary.isSome then return (m,audio,true)
  let birth := OriginalPlayerHurtText.blood {
    position:=voice.position,width:=20,height:=42,damage:=hurtPrefix.damage,lifeAfter:=m.life,lifeMax:=500
    hitDirection:=1,stoned:=voice.stoned} m.pool m.random
  return ({m with life:=max 0 m.life,pool:=birth.pool,random:=birth.random,dust:=m.dust++birth.particles,samples:=m.samples+delta m.random birth.random},audio,false)
private def hurtCase (fonts : Fonts) (j : Json) : IO Unit := do
  let tag := s!"Hurt{n (f j "index")}"
  let m := initialCarry j false
  let seed := i (f j "seed")
  carryCheck (tag++" initial") m seed (f j "before")
  let (m,audio,error) := applyHurt fonts j m (b (f j "crit"))
  check (tag++" explicit font error") error (b (f j "expectedError"))
  let textDraws := if n (f j "busy") == 100 || error then 0 else if b (f j "crit") then 3 else 2
  let mut beforeAudio := UnifiedRandom.seed seed
  for _ in [:textDraws] do beforeAudio:=beforeAudio.sample.2
  soundEvents tag beforeAudio audio (a (f j "events"))
  for e in a (f j "events") do
    if s (f e "kind") == "request" then check (tag++" raw life at sound boundary") (500-9 : Int) (i (f e "life"))
  carryCheck (tag++" after complete original") m seed (f j "after")

private def hurtTimeline (fonts : Fonts) (j : Json) : IO Unit := do
  let name := s (f j "name"); let seed := i (f j "seed")
  let mut m := initialCarry j true
  carryCheck (name++" initial") m seed (f j "initial")
  let view : Viewport := ⟨⟨4500,4500⟩,1920,1080⟩
  for row in a (f j "rows") do
    let tag := s!"{name} tick{n (f row "tick")}"
    if m.immuneTime > 0 then
      m:={m with immuneTime:=m.immuneTime-1,immune:=m.immuneTime-1 != 0}
    if f row "other" != Json.null then
      let ds := a (f (f row "other") "rect")
      let out ← IO.ofExcept (OriginalCombatText.newNumber m.text {} {
        rect:=⟨i ds[0]!,i ds[1]!,i ds[2]!,i ds[3]!⟩,color:=OriginalCombatText.healMana,text:=""}
        20 fonts.measure m.random)
      check "other owner slot" out.slot (n (f (f row "other") "slot"))
      m:={m with text:=out.state,random:=out.random,samples:=m.samples+delta m.random out.random}
    carryCheck (tag++" before") m seed (f row "before")
    let (next,audio,error) := applyHurt fonts j m (n (f row "tick") % 3 == 0)
    check "continuous no hidden errors" error false
    let draws := if (m.immune && n (f j "where") == 0) || !m.text.hasFreeSlot then 0 else if n (f row "tick")%3==0 then 3 else 2
    let mut beforeAudio:=m.random
    for _ in [:draws] do beforeAudio:=beforeAudio.sample.2
    soundEvents tag beforeAudio audio (a (f row "events"))
    for e in a (f row "events") do
      if s (f e "kind") == "request" then check (tag++" raw pending life before sound/death clamp") (m.life-9) (i (f e "life"))
    m:=next
    carryCheck (tag++" Hurt") m seed (f row "afterHurt")
    let ps := OriginalBloodDust.advanceParticles m.dust 6000 view
    m:={m with dust:=ps,pool:=m.pool.withLiveParticles ps 0}
    carryCheck (tag++" Dust") m seed (f row "afterDust")
    m:={m with text:=m.text.advance}
    carryCheck (tag++" Text") m seed (f row "afterText")
    for d in a (f row "draws") do
      let output := OriginalBloodDust.drawParticles m.dust 6000 view (fun _ _ => rgba (f d "light"))
      let expected := a (f d "sprites")
      check (tag++" native Sprite count") output.sprites.size expected.size
      for k in [:expected.size] do sprite s!"{tag} sprite{k}" output.sprites[k]! expected[k]!
      m:={m with dust:=output.particles,pool:=m.pool.withLiveParticles output.particles 0}
      carryCheck (tag++" actual/repeated DrawDust") m seed (f d "after")
    carryCheck (tag++" final") m seed (f row "after")
  IO.println s!"PASS {name}: {(a (f j "rows")).size} independent Hurt/sound/Dust/text/draw ticks"

def main (args : List String) : IO Unit := do
  let fonts : Fonts := ⟨OriginalForestChatLayout.Font.parse "Fonts/Combat_Text" (← IO.FS.readFile ".lake/original-player-hurt-effects/Combat_Text.font"),
    OriginalForestChatLayout.Font.parse "Fonts/Combat_Crit" (← IO.FS.readFile ".lake/original-player-hurt-effects/Combat_Crit.font")⟩
  for path in args do
    let data ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
    if f data "scenarios" != Json.null then runBlood [path]
    else
      for j in a (f data "direct") do soundCase j
      IO.println s!"PASS {(a (f data "direct")).size} whole original PlayHurtSound/Legacy calls"
      for j in a (f data "cases") do hurtCase fonts j
      IO.println s!"PASS {(a (f data "cases")).size} whole original Hurt calls"
      for j in a (f data "timelines") do hurtTimeline fonts j
