import Lean.Data.Json
import Reference
open Lean Lean4Terria OriginalCollision OriginalForestGuideArrow CandleRemovalAudit
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def n (j : Json) := j.getNat?.toOption.getD 0
private def i (j : Json) := j.getInt?.toOption.getD 0
private def b (j : Json) := j.getBool?.toOption.getD false
private def s (j : Json) := j.getStr?.toOption.getD ""
private def f := Json.getObjValD
private def check [BEq α] [Repr α] (label : String) (a b : α) : IO Unit := do
  unless a == b do throw (IO.userError s!"{label}: Lean {repr a}, native {repr b}")
private def rng (label : String) (r : UnifiedRandom) (j : Json) : IO Unit := do
  check (label++" cursor") r.state.2 (n (f j "index"))
  check (label++" complete table") (r.state.1.map Int32.toInt) ((arr (f j "table")).map i)
private def particle (label : String) (p : DustParticle) (j : Json) : IO Unit := do
  check (label++" slot/type/alpha/gravity") (p.slot,p.request.typeId,p.request.alpha,p.noGravity)
    (n (f j "slot"),n (f j "type"),i (f j "alpha"),b (f j "noGravity"))
  check (label++" position") #[p.position.x.toBits,p.position.y.toBits]
    ((arr (f j "position")).map fun x => (n x).toUInt32)
  check (label++" velocity") #[p.velocity.x.toBits,p.velocity.y.toBits]
    ((arr (f j "velocity")).map fun x => (n x).toUInt32)
  check (label++" scale/rotation") (p.scale.toBits,p.rotation.toBits)
    ((n (f j "scale")).toUInt32,(n (f j "rotation")).toUInt32)
  check (label++" atlas frame") #[p.frame.x,p.frame.y,p.frame.w,p.frame.h] ((arr (f j "frame")).map i)
  check (label++" active/noLight") (true,false) (b (f j "active"),b (f j "noLight"))
def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected native dust contract")
  let j ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let mut attempts := 0
  let mut created := 0
  let mut advanced := 0
  for trace in arr (f j "traces") do
    let name := s (f trace "name")
    let outside := b (f trace "outside")
    let view : Viewport := {position := if outside then ⟨10000,10000⟩ else ⟨0,900⟩,width := 1920,height := 1080}
    let free := (arr (f trace "free")).map n
    let pool : DustPool := {
      viewport := some view,capacity := 6000
      occupied := (Array.range 6000).map (fun index => index < n (f trace "prefix") && !free.contains index)
      enabled := s (f trace "mode") == "client",density := Float32.ofBits (n (f trace "density")).toUInt32}
    let start := UnifiedRandom.seed (i (f trace "seed"))
    rng (name++" initial") start (f (f trace "initial") "random")
    let result := create (n (f trace "candle")) (b (f trace "fail")) pool start
    check (name++" effectOnly keeps declared tiles") (f (f trace "after") "tiles").compress (f (f trace "initial") "tiles").compress
    check (name++" prefix has no item drops") (arr (f (f trace "after") "items")).size 0
    let kills := (arr (f trace "events")).filter fun x => s (f x "kind") == "kill"
    check (name++" original KillTile entry count") kills.size 1
    check (name++" declared KillTile flags") (b (f kills[0]! "fail"),b (f kills[0]! "effectOnly"),b (f kills[0]! "noItem"))
      (b (f trace "fail"),true,true)
    let requests := (arr (f trace "events")).filter fun x => s (f x "kind") == "dustRequest"
    let returns := (arr (f trace "events")).filter fun x => s (f x "kind") == "dustReturn"
    check (name++" original failed/break dust calls") result.attempts.size requests.size
    check (name++" native return count") returns.size requests.size
    for index in [:requests.size] do
      let request := requests[index]!
      let ret := returns[index]!
      let some a := result.attempts[index]? | throw (IO.userError "missing reference attempt")
      let tag := s!"{name}/{index}"
      rng (tag++" before NewDust") a.before (f request "random")
      rng (tag++" after NewDust") a.after (f ret "random")
      check (tag++" request") (n (f request "width"),n (f request "height"),n (f request "type"),i (f request "alpha"),n (f request "scale"))
        (16,16,if n (f trace "candle") == 372 then 242 else 29,0,1065353216)
      check (tag++" zero speeds/color") (n (f request "speedX"),n (f request "speedY"),n (f request "color")) (0,0,0)
      check (tag++" return slot") ((a.particle.map (·.slot)).getD 6000) (n (f ret "slot"))
      if let some p := a.particle then
        particle tag p (f ret "particle")
        check (tag++" firstFrame") true (b (f (f ret "particle") "firstFrame"))
      attempts := attempts+1
    rng (name++" after KillTile visual prefix") result.random (f (f trace "after") "random")
    check (name++" shared density") result.pool.density.toBits (n (f (f trace "after") "density")).toUInt32
    let dust := arr (f (f trace "after") "dust")
    check (name++" created count") result.particles.size dust.size
    for index in [:dust.size] do
      let some p := result.particles[index]? | throw (IO.userError "missing reference particle")
      particle (name++" final") p dust[index]!
    created := created+result.particles.size
    if f trace "update" != Json.null then
      let after := f trace "update"
      let observed := arr (f after "dust")
      let life := result.particles.map fun p => OriginalHeldItemLight.advance p view
      check (name++" one-step live count") (life.filter (·.active)).size observed.size
      for index in [:observed.size] do
        let some next := life[index]? | throw (IO.userError "missing reference update")
        let p := next.particle
        particle (name++" one-step motion only") p observed[index]!
        -- This historical creation check preserves its native white-alpha assertion;
        -- LifecycleReplay separately checks the production GetAlpha path.
        check (name++" native GetAlpha(white)") (n (f observed[index]! "getAlphaWhite"))
          (if p.request.typeId == 29 then 4294967295 else 436207615)
      rng (name++" one UpdateDust RNG") result.random (f after "random")
      advanced := advanced+observed.size
  IO.println s!"PASS {(arr (f j "traces")).size} native KillTile visual-prefix cases / {attempts} NewDust calls / {created} allocations; {advanced} one-step motion observations. Creation contract with patched production module."
