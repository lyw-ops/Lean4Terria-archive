import Lean.Data.Json
import Lean4Terria.OriginalTileHitEffects
open Lean Lean4Terria OriginalCollision OriginalForestGuideArrow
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

private def context (trace : Json) : OriginalTileHitEffects.Context :=
  let screen := arr (f trace "screen")
  { dedicatedServer := b (f trace "dedicated"),gameMenu := b (f trace "menu")
    paused := b (f trace "paused"),generating := b (f trace "generating")
    stopDrops := b (f trace "stopDrops"),effectOnly := b (f trace "effectOnly")
    audioSupported := b (f trace "audio"),netMode := i (f trace "netMode")
    soundVolume := Float32.ofBits (n (f trace "volume")).toUInt32
    cameraCenter := ⟨Float32.ofBits (n screen[0]!).toUInt32+960,Float32.ofBits (n screen[1]!).toUInt32+540⟩ }

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected native prefix")
  let j ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let mut calls := 0
  let mut births := 0
  let mut audible := 0
  for trace in arr (f j "traces") do
    let name := s (f trace "name")
    let ctx := context trace
    let screen := arr (f trace "screen")
    let view : Viewport := {
      position := ⟨Float32.ofBits (n screen[0]!).toUInt32,Float32.ofBits (n screen[1]!).toUInt32⟩
      width := 1920,height := 1080}
    let free := (arr (f trace "free")).map n
    let pool : DustPool := {
      viewport := some view,capacity := 6000
      occupied := (Array.range 6000).map (fun idx => idx < n (f trace "prefix") && !free.contains idx)
      density := Float32.ofBits (n (f trace "density")).toUInt32}
    let initial := UnifiedRandom.seed (i (f trace "seed"))
    rng (name++" initial") initial (f trace "before")
    let tile : OriginalWorld.Tile := {id := some (n (f trace "id")).toUInt16,frame := some (0,0)}
    let result := OriginalTileHitEffects.emit tile 50 100 (b (f trace "fail")) ctx pool initial
    check (name++" supported") result.unsupported none
    let events := (arr (f trace "events")).takeWhile fun e => s (f e "kind") != "prefixEnd"
    let soundReq := events.filter fun e => s (f e "kind") == "soundRequest"
    let soundRet := events.filter fun e => s (f e "kind") == "soundReturn"
    check (name++" sound request count") result.soundRequest.isSome (soundReq.size == 1)
    let mut random := initial
    if let some req := result.soundRequest then
      rng (name++" before sound") initial (f soundReq[0]! "random")
      check (name++" request fields") (req.typeId,req.x,req.y,req.style,req.volumeScale.toBits,req.pitchOffset.toBits)
        (n (f soundReq[0]! "type"),i (f soundReq[0]! "x"),i (f soundReq[0]! "y"),n (f soundReq[0]! "style"),(n (f soundReq[0]! "volume")).toUInt32,(n (f soundReq[0]! "pitch")).toUInt32)
      let (resolved,next) := OriginalTileHitEffects.playDig req ctx random
      random := next
      let soundFields := fun (p : OriginalTileHitEffects.PlayedSound) => (p.variation,p.volume.toBits,p.pan.toBits,p.pitch.toBits)
      check (name++" returned sound state") (result.sound.map soundFields) (resolved.map soundFields)
      check (name++" sound return count") soundRet.size 1
      check (name++" sound audible") resolved.isSome (b (f soundRet[0]! "played"))
      if let some played := resolved then
        check (name++" dig variant/volume/pan/pitch") (played.variation,played.volume.toBits,played.pan.toBits,played.pitch.toBits)
          (n (f soundRet[0]! "index"),(n (f soundRet[0]! "volume")).toUInt32,(n (f soundRet[0]! "pan")).toUInt32,(n (f soundRet[0]! "pitch")).toUInt32)
        audible := audible+1
      rng (name++" after sound") random (f soundRet[0]! "random")
    let requests := events.filter fun e => s (f e "kind") == "dustRequest"
    let returns := events.filter fun e => s (f e "kind") == "dustReturn"
    check (name++"3/10 requests") requests.size (if b (f trace "fail") then 3 else 10)
    let mut sequence := #["kill"]
    if result.soundRequest.isSome then sequence := sequence ++ #["soundRequest","soundReturn"]
    for _ in [:requests.size] do sequence := sequence ++ #["dustRequest","dustReturn"]
    check (name++" original sound/dust event order") sequence (events.map fun e => s (f e "kind"))
    check (name++" dust return count") returns.size requests.size
    let mut samplePool := {pool with enabled := !ctx.gameMenu && !ctx.paused && !ctx.generating && ctx.netMode != 2}
    for idx in [:requests.size] do
      let req := requests[idx]!
      let ret := returns[idx]!
      rng (name++s!"/{idx} before NewDust") random (f req "random")
      let expectedKind := if n (f trace "id") == 18 || n (f trace "id") == 19 then 7 else if n (f trace "id") == 372 then 242 else 29
      check (name++" exact request") (n (f req "type"),n (f req "width"),n (f req "height"),i (f req "alpha"),n (f req "color"),n (f req "scale"),n (f req "speedX"),n (f req "speedY"))
        (expectedKind,16,16,0,0,1065353216,0,0)
      let request : DustRequest := {position := ⟨800,1600⟩,width := 16,height := 16,typeId := expectedKind}
      let (nextPool,created,next) := OriginalHeldItemLight.newDust samplePool request random
      random := next
      samplePool := nextPool
      check (name++" return slot") ((created.map (·.slot)).getD 6000) (n (f ret "slot"))
      if let some p := created then particle name p (f ret "particle")
      rng (name++s!"/{idx} after NewDust") random (f ret "random")
      calls := calls+1
    check (name++" returned shared slot reservations") result.pool.occupied samplePool.occupied
    check (name++" returned shared density") result.pool.density.toBits samplePool.density.toBits
    check (name++" preserves caller enable config") result.pool.enabled pool.enabled
    let finish := f trace "prefixState"
    check (name++" prefix captured") (finish == Json.null) false
    rng (name++" prefix independently threaded") random (f finish "random")
    rng (name++" emit returned RNG") result.random (f finish "random")
    let dust := arr (f finish "dust")
    check (name++" particle count") result.particles.size dust.size
    for idx in [:dust.size] do
      let some p := result.particles[idx]? | throw (IO.userError "missing independently created particle")
      particle name p dust[idx]!
    births := births+result.particles.size
  IO.println s!"PASS {(arr (f j "traces")).size} native KillTile prefixes, {calls} NewDust calls, {births} births, {audible} native dig instances; exact requests, slots, particle bits, event order and full RNG tables/cursors."
