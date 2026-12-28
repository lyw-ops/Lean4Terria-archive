import Lean.Data.Json
import Lean4Terria.OriginalSnowIceDust
import Lean4Terria.OriginalSnowIceEffects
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
      let (nextPool,born,nextRng) := OriginalSnowIceDust.newDust pool (request q) rng
      pool := nextPool
      rng := nextRng
      match born with
      | none => check (tag++" failed allocation") (6000 : Nat) (n (f q "slot"))
      | some p =>
        let p := {p with noGravity := b (f q "noGravity")}
        particle (tag++" birth") p (f q "born")
        particles' := particles'.push p
      rngCheck (tag++" after NewDust") rng (f q "afterRandom")
    -- Real `WorldGen.KillTile` calls of the joint scenarios (audio backend absent in this probe).
    for k in a (f row "kills") do
      check (tag++" native KillTile returned normally") (f k "failure" == Json.null) true
      rngCheck (tag++" before KillTile") rng (f k "beforeRandom")
      let fail := b (f k "fail")
      let tile : OriginalWorld.Tile := { id := some (n (f k "id")).toUInt16, frame := some (0,0), tilePaint := (n (f k "paint")).toUInt8 }
      let ctx : OriginalTileHitEffects.Context := { paused := b (f k "paused"), audioSupported := false }
      let out := OriginalSnowIceEffects.emit tile (i (f k "x")) (i (f k "y")) fail ctx pool rng
      check (tag++" KillTile supported") out.unsupported none
      check (tag++" KillTile asks for a sound, none resolves") (out.soundRequest.isSome,out.sound.isSome) (true,false)
      pool := out.pool
      particles' := particles' ++ out.particles
      -- caller's part: with `fail` the tile stays and SquareTileFrame re-rolls its frame number
      rng := if fail then (out.random.next 0 3).2 else out.random
      check (tag++" tile after KillTile") (b (f k "activeAfter")) fail
      rngCheck (tag++" after KillTile") rng (f k "afterRandom")
    particles (tag++" after births") particles' (f row "afterBirth")
    check (tag++" birth density") pool.density.toBits (n (f (f row "afterBirth") "density")).toUInt32
    particles' := OriginalSnowIceDust.advanceParticles particles' pool.drawBudget view
    -- Every live particle remains represented; release vanished slots for next births.
    pool := pool.withLiveParticles particles' 0
    particles (tag++" after UpdateDust") particles' (f row "after")
    check (tag++" UpdateDust adds no light") (a (f row "lights")).size 0
    check (tag++" update density") pool.density.toBits (n (f (f row "after") "density")).toUInt32
    rngCheck (tag++" after UpdateDust") rng (f (f row "after") "random")
    -- births between UpdateDust and DrawDust (slots at or above the budget stay until the next update)
    for q in a (f row "lateRequests") do
      rngCheck (tag++" before late NewDust") rng (f q "beforeRandom")
      let (nextPool,born,nextRng) := OriginalSnowIceDust.newDust pool (request q) rng
      pool := nextPool
      rng := nextRng
      match born with
      | none => check (tag++" failed late allocation") (6000 : Nat) (n (f q "slot"))
      | some p =>
        particle (tag++" late birth") p (f q "born")
        particles' := particles'.push p
      rngCheck (tag++" after late NewDust") rng (f q "afterRandom")
    if f row "afterLate" != Json.null then
      particles (tag++" after late births") particles' (f row "afterLate")
      check (tag++" late density") pool.density.toBits (n (f (f row "afterLate") "density")).toUInt32
    let drawView : Viewport := if f row "drawCamera" == Json.null then view else {view with position := vec (f row "drawCamera")}
    let table := f data "lightTable"
    let lightAt : Int → Int → UInt32 := fun tx ty =>
      if table == Json.null then rgba (f row "light")
      else
        let dx := tx - i (f table "x0"); let dy := ty - i (f table "y0")
        if dx < 0 || dy < 0 || dx ≥ i (f table "w") || dy ≥ i (f table "h") then 0xdeadbeef
        else rgba ((a (f table "values"))[(dx * i (f table "h") + dy).toNat]!)
    for d in a (f row "draws") do
      rngCheck (tag++" before DrawDust") rng (f d "beforeRandom")
      check (tag++" external light") (rgba (f row "light")) (rgba (f d "light"))
      let output := OriginalSnowIceDust.drawParticles particles' pool.drawBudget drawView lightAt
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
      let (base,overlay) := p.drawColors (rgba (f c "light"))
      check (tag++" GetAlpha") base (rgba (f c "alpha"))
      check (tag++" GetColor") overlay (rgba (f c "overlay"))

def main (args : List String) : IO Unit := do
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
    let (base,over) := p.drawColors (rgba (f c "light"))
    check s!"alpha-matrix{alphaPassed} base" base (rgba (f c "result"))
    check s!"alpha-matrix{alphaPassed} overlay" over (rgba (f c "overlay"))
    alphaPassed := alphaPassed+1
  IO.println s!"SNOW/ICE DUST {passed} pass / {failed} fail; {alphaPassed} GetAlpha/GetColor pairs"
  if failed>0 then throw (IO.userError "baseline differences detected")
