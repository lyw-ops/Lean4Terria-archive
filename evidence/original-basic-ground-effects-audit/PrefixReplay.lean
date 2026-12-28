import Lean.Data.Json
import Lean4Terria.OriginalTileHitEffects
open Lean Lean4Terria OriginalForestGuideArrow
private def a (j : Json) := j.getArr?.toOption.getD #[]
private def n (j : Json) := j.getNat?.toOption.getD 0
private def i (j : Json) := j.getInt?.toOption.getD 0
private def b (j : Json) := j.getBool?.toOption.getD false
private def s (j : Json) := j.getStr?.toOption.getD ""
private def f := Json.getObjValD
private def check [BEq α] [Repr α] (tag : String) (x y : α) : IO Unit := do
  unless x == y do throw (IO.userError s!"{tag}: Lean {repr x}, native {repr y}")
private def rng (tag : String) (r : UnifiedRandom) (j : Json) : IO Unit := do
  check (tag++" cursor") r.state.2 (n (f j "index"))
  check (tag++" full table") (r.state.1.map Int32.toInt) ((a (f j "table")).map i)
private def particle (tag : String) (p : DustParticle) (j : Json) : IO Unit := do
  check (tag++" slot/type/alpha/gravity") (p.slot,p.request.typeId,p.request.alpha,p.noGravity)
    (n (f j "slot"),n (f j "type"),i (f j "alpha"),b (f j "noGravity"))
  check (tag++" position") #[p.position.x.toBits,p.position.y.toBits] ((a (f j "position")).map fun x => (n x).toUInt32)
  check (tag++" velocity") #[p.velocity.x.toBits,p.velocity.y.toBits] ((a (f j "velocity")).map fun x => (n x).toUInt32)
  check (tag++" scale/rotation") (p.scale.toBits,p.rotation.toBits) ((n (f j "scale")).toUInt32,(n (f j "rotation")).toUInt32)
  check (tag++" atlas") #[p.frame.x,p.frame.y,p.frame.w,p.frame.h] ((a (f j "frame")).map i)
  check (tag++" active/noLight/noLightEmittance/color") (true,false,false,p.request.color)
    (b (f j "active"),b (f j "noLight"),b (f j "noLightEmittance"),(n (f j "color")).toUInt32)
  check (tag++" default request") (p.request.width,p.request.height,p.request.speed.x.toBits,p.request.speed.y.toBits,p.request.scale.toBits)
    (16,16,0,0,1065353216)
  check (tag++" request position") #[p.request.position.x.toBits,p.request.position.y.toBits] #[1145569280,1153957888]

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected native ground JSON")
  let d ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let mut supported := 0
  let mut excluded := 0
  let mut births := 0
  let mut sounds := 0
  for t in a (f d "ground") do
    let name := s (f t "name")
    check (name++" native normal return") (f t "failure" == Json.null) true
    let mode := s (f t "mode")
    let id := n (f t "id")
    let far := mode == "far"
    let full := mode == "full" || mode == "mixed"
    let occupied := (Array.range 6000).map fun k =>
      (full || (mode == "pressure" && k < 4300)) && !(mode == "mixed" && (#[1,3,8,21] : Array Nat).contains k)
    let pool : DustPool := {
      viewport := some { position := if far then ⟨10000,10000⟩ else ⟨0,900⟩, width := 1920,height := 1080 }
      occupied, density := if mode == "pressure" then 0.5 else 0 }
    let ctx : OriginalTileHitEffects.Context := {
      dedicatedServer := mode == "dedicated",gameMenu := mode == "menu",paused := mode == "paused"
      generating := mode == "generating",stopDrops := mode == "stopDrops",effectOnly := mode == "effectOnly"
      audioSupported := mode != "audioOff",netMode := if mode == "net2" then 2 else 0
      soundVolume := if mode == "mute" then 0 else 0.7
      cameraCenter := if far then ⟨10960,10540⟩ else ⟨960,1440⟩ }
    let initial := UnifiedRandom.seed (i (f t "seed"))
    rng (name++" declared seed") initial (f t "before")
    let tile : OriginalWorld.Tile := { id := some id.toUInt16,frame := some (0,0),tilePaint := (n (f t "paint")).toUInt8 }
    let out := OriginalTileHitEffects.emit tile 50 100 (b (f t "fail")) ctx pool initial
    if (#[147,161,627,628] : Array Nat).contains id then
      check (name++" explicit unsupported") out.unsupported.isSome true
      check (name++" no unsupported effects") (out.particles.size,out.soundRequest.isSome,out.sound.isSome) (0,false,false)
      check (name++" preserves unsupported RNG") out.random.state initial.state
      check (name++" preserves unsupported pool") (out.pool.occupied,out.pool.density.toBits,out.pool.enabled)
        (pool.occupied,pool.density.toBits,pool.enabled)
      excluded := excluded+1
      continue
    check (name++" supported") out.unsupported none
    let events := (a (f t "events")).takeWhile fun e => s (f e "kind") != "prefixEnd"
    let req := events.filter fun e => s (f e "kind") == "soundRequest"
    let ret := events.filter fun e => s (f e "kind") == "soundReturn"
    check (name++" sound request count") out.soundRequest.isSome (req.size == 1)
    if let some request := out.soundRequest then
      check (name++" sound fields") (request.typeId,request.x,request.y,request.style,request.volumeScale.toBits,request.pitchOffset.toBits)
        (n (f req[0]! "type"),i (f req[0]! "x"),i (f req[0]! "y"),n (f req[0]! "style"),(n (f req[0]! "volume")).toUInt32,(n (f req[0]! "pitch")).toUInt32)
      rng (name++" sound before dust") initial (f req[0]! "random")
      check (name++" resolved sound count") ret.size 1
      check (name++" played sound gate") out.sound.isSome (b (f ret[0]! "played"))
      if let some played := out.sound then
        check (name++" actual sound instance") (played.variation,played.volume.toBits,played.pan.toBits,played.pitch.toBits)
          (n (f ret[0]! "index"),(n (f ret[0]! "volume")).toUInt32,(n (f ret[0]! "pan")).toUInt32,(n (f ret[0]! "pitch")).toUInt32)
        check (name++" sound asset family") (if request.typeId == 21 then "SoundInstanceTink" else "SoundInstanceDig") (s (f ret[0]! "assetField"))
        sounds := sounds+1
    let prefixEnd := ((a (f t "events")).find? fun e => s (f e "kind") == "prefixEnd").getD Json.null
    let finish := if f prefixEnd "state" == Json.null then f t "prefixState" else f prefixEnd "state"
    check (name++" native prefix present") (finish == Json.null) false
    rng (name++" complete independently generated prefix RNG") out.random (f finish "random")
    let dust := a (f finish "dust")
    check (name++" particle count") out.particles.size dust.size
    for k in [:dust.size] do
      let some p := out.particles[k]? | throw (IO.userError "missing independent particle")
      particle (name++s!" particle{k}") p dust[k]!
    let returns := events.filter fun e => s (f e "kind") == "dustReturn"
    let expectedOccupied := returns.foldl (init := occupied) fun slots e =>
      let slot := n (f e "slot")
      if slot < 6000 then slots.set! slot true else slots
    check (name++" shared slot reservations") out.pool.occupied expectedOccupied
    check (name++" restores enabled") out.pool.enabled true
    let density := if mode == "pressure" then 0.5 else (0 : Float32)
    check (name++" density") out.pool.density.toBits density.toBits
    supported := supported+1
    births := births+out.particles.size
  IO.println s!"PASS {supported} supported full native KillTile prefixes / {births} births / {sounds} resolved sound instances; {excluded} explicit unsupported cases; all particle bits, sound fields, shared pools and independent full RNG"
