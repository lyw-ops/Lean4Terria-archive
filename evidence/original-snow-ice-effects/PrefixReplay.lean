import Lean.Data.Json
import Lean4Terria.OriginalSnowIceEffects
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
private def bits (x : Float32) : UInt32 := x.toBits
private def particle (tag : String) (p : DustParticle) (j : Json) (x y : Int) : IO Unit := do
  check (tag++" slot/type/alpha/gravity") (p.slot,p.request.typeId,p.request.alpha,p.noGravity)
    (n (f j "slot"),n (f j "type"),i (f j "alpha"),b (f j "noGravity"))
  check (tag++" position") #[bits p.position.x,bits p.position.y] ((a (f j "position")).map fun x => (n x).toUInt32)
  check (tag++" velocity") #[bits p.velocity.x,bits p.velocity.y] ((a (f j "velocity")).map fun x => (n x).toUInt32)
  check (tag++" scale/rotation") (bits p.scale,bits p.rotation) ((n (f j "scale")).toUInt32,(n (f j "rotation")).toUInt32)
  check (tag++" atlas") #[p.frame.x,p.frame.y,p.frame.w,p.frame.h] ((a (f j "frame")).map i)
  check (tag++" active/noLight/noLightEmittance/color") (true,false,false,p.request.color)
    (b (f j "active"),b (f j "noLight"),b (f j "noLightEmittance"),(n (f j "color")).toUInt32)
  check (tag++" request") (p.request.width,p.request.height,bits p.request.speed.x,bits p.request.speed.y,bits p.request.scale,
      bits p.request.position.x,bits p.request.position.y)
    (16,16,0,0,1065353216,bits (OriginalCollision.single (x*16)),bits (OriginalCollision.single (y*16)))

/-- Compare one `emit` result with the native events of one KillTile up to `prefixEnd`.
Returns (births, resolved sounds). `known` are the particles alive before the call. -/
private def compare (name : String) (out : OriginalTileHitEffects.Result) (initial : UnifiedRandom)
    (events : Array Json) (finish : Json) (x y : Int) (before : Array Bool) (known : Array Nat) : IO (Nat × Nat) := do
  check (name++" supported") out.unsupported none
  let events := events.takeWhile fun e => s (f e "kind") != "prefixEnd"
  let choice := events.filter fun e => s (f e "kind") == "soundChoice"
  let req := events.filter fun e => s (f e "kind") == "soundRequest"
  let ret := events.filter fun e => s (f e "kind") == "soundReturn"
  let mut sounds := 0
  check (name++" sound request count") out.soundRequest.isSome (req.size == 1)
  if let some request := out.soundRequest then
    check (name++" sound fields") (request.typeId,request.x,request.y,request.style,bits request.volumeScale,bits request.pitchOffset)
      (n (f req[0]! "type"),i (f req[0]! "x"),i (f req[0]! "y"),n (f req[0]! "style"),(n (f req[0]! "volume")).toUInt32,(n (f req[0]! "pitch")).toUInt32)
    -- snow: the native choice is one Next(2) recorded with its own before/after tables
    if request.style == 50 then check (name++" ice draws no choice") choice.size 0
    else
      check (name++" snow choice count") choice.size 1
      check (name++" snow choice bound") (i (f choice[0]! "min"),i (f choice[0]! "max")) (0,2)
      check (name++" snow style from choice") request.style (if i (f choice[0]! "value") == 0 then 48 else 49)
      rng (name++" choice starts at the declared state") initial (f choice[0]! "before")
    check (name++" resolved sound count") ret.size 1
    check (name++" played sound gate") out.sound.isSome (b (f ret[0]! "played"))
    if let some played := out.sound then
      check (name++" actual sound instance") (played.variation,bits played.volume,bits played.pan,bits played.pitch)
        (n (f ret[0]! "index"),(n (f ret[0]! "volume")).toUInt32,(n (f ret[0]! "pan")).toUInt32,(n (f ret[0]! "pitch")).toUInt32)
      check (name++" sound asset family") "SoundInstanceItem" (s (f ret[0]! "assetField"))
      check (name++" variation is the style") played.variation request.style
      sounds := 1
  else check (name++" no choice without the sound call") choice.size 0
  check (name++" native prefix present") (finish == Json.null) false
  rng (name++" complete independently generated prefix RNG") out.random (f finish "random")
  let dust := (a (f finish "dust")).filter fun d => !known.contains (n (f d "slot"))
  check (name++" particle count") out.particles.size dust.size
  for k in [:dust.size] do
    let some p := out.particles[k]? | throw (IO.userError "missing independent particle")
    particle (name++s!" particle{k}") p dust[k]! x y
  let returns := events.filter fun e => s (f e "kind") == "dustReturn"
  let expected := returns.foldl (init := before) fun slots e =>
    let slot := n (f e "slot")
    if slot < 6000 then (slots ++ Array.replicate (slot + 1 - slots.size) false).set! slot true else slots
  let pad := fun (slots : Array Bool) => slots ++ Array.replicate (6000 - slots.size) false
  check (name++" shared slot reservations") (pad out.pool.occupied) (pad expected)
  check (name++" restores enabled") out.pool.enabled true
  return (out.particles.size, sounds)

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected native snow/ice JSON")
  let d ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  check "desktop executable" (s (f d "desktopSha256")) "d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0"
  let mut prefixes := 0
  let mut births := 0
  let mut sounds := 0
  -- `ground`: the 147 / 161 rows of the audited capture of `.lake/original-basic-ground-effects-audit`
  -- (another run and other seeds, paint 0 / 1 / 31), when that file is given instead.
  let audited := (a (f d "ground")).filter fun t => n (f t "id") == 147 || n (f t "id") == 161
  for t in a (f d "traces") ++ audited do
    let name := s (f t "name")
    check (name++" native normal return") (f t "failure" == Json.null) true
    let mode := s (f t "mode")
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
    let tile : OriginalWorld.Tile := { id := some (n (f t "id")).toUInt16,frame := some (0,0)
                                       tilePaint := (n (f t "paint")).toUInt8 }
    let out := OriginalSnowIceEffects.emit tile 50 100 (b (f t "fail")) ctx pool initial
    let prefixEnd := ((a (f t "events")).find? fun e => s (f e "kind") == "prefixEnd").getD Json.null
    let finish := if f prefixEnd "state" == Json.null then f t "prefixState" else f prefixEnd "state"
    let (born, played) ← compare name out initial (a (f t "events")) finish 50 100 occupied #[]
    check (name++" density") (bits out.pool.density) (bits (if mode == "pressure" then 0.5 else 0))
    prefixes := prefixes+1; births := births+born; sounds := sounds+played
  -- Continuous chains: one declared seed and an empty pool; pool and random are threaded through
  -- every call. Nothing native is fed back.
  let mut chained := 0
  for c in a (f d "chains") do
    let cname := s (f c "name")
    let ctx : OriginalTileHitEffects.Context := {
      audioSupported := b (f c "audio"), soundVolume := Float32.ofBits (n (f c "volume")).toUInt32
      cameraCenter := ⟨960,1440⟩ }
    let mut random := UnifiedRandom.seed (i (f c "seed"))
    rng (cname++" declared seed") random (f c "first")
    let mut pool : DustPool := {
      viewport := some { position := ⟨0,900⟩, width := 1920,height := 1080 }, drawBudget := n (f c "cap") }
    let mut known : Array Nat := #[]
    let mut k := 0
    for call in a (f c "calls") do
      let name := s!"{cname} call{k}"
      check (name++" native normal return") (f call "failure" == Json.null) true
      rng (name++" state carried from the previous call") random (f call "before")
      let x := i (f call "x"); let y := i (f call "y"); let fail := b (f call "fail")
      let tile : OriginalWorld.Tile := { id := some (n (f call "id")).toUInt16,frame := some (0,0)
                                         tilePaint := (n (f call "paint")).toUInt8 }
      let before := pool.occupied
      let out := OriginalSnowIceEffects.emit tile x y fail ctx pool random
      let (born, played) ← compare name out random (a (f call "events")) (f call "prefixState") x y before known
      check (name++" density") (bits out.pool.density) (n (f call "density")).toUInt32
      known := known ++ out.particles.map (·.slot)
      pool := out.pool
      -- The caller's part after the prefix: with `fail` the tile stays and `SquareTileFrame(x, y)` re-rolls
      -- the frame number of this not frame-important tile with one `genRand.Next(0, 3)`.
      random := if fail then (out.random.next 0 3).2 else out.random
      rng (name++" state after the whole KillTile") random (f call "after")
      prefixes := prefixes+1; births := births+born; sounds := sounds+played; chained := chained+1; k := k+1
  IO.println s!"PASS {prefixes} native KillTile prefixes of Snow Block 147 / Ice Block 161 ({chained} in continuous chains) / {births} births / {sounds} resolved Item sound instances; all particle bits, sound fields, shared pools and the independent full RNG table and cursor"
