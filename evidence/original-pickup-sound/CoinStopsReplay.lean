import Lean.Data.Json
import Lean4Terria.OriginalPickupSound
open Lean Lean4Terria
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
  check (tag++" all56 RNG cells") (r.state.1.map Int32.toInt) ((a (f j "table")).map i)
private structure Voices where
  serial : Nat := 0
  grab : Nat := 0
  coins : Array Nat := #[0,0,0,0,0]
  tracked : Nat := 0
private def voices (tag : String) (v : Voices) (j : Json) : IO Unit := do
  check (tag++" voice identity/caches/tracking") (v.serial,v.grab,v.coins,v.tracked)
    (n (f j "serial"),n (f j "grab"),(a (f j "coins")).map n,n (f j "tracked"))
private def run (tag : String) (random : UnifiedRandom) (v : Voices) (isFna : Bool)
    (row : Json) : IO (UnifiedRandom × Voices × Nat × Nat) := do
  check (tag++" complete native return") (f row "failure" == Json.null) true
  rng (tag++" before") random (f (f row "before") "random")
  voices (tag++" before") v (f row "before")
  let input := f row "input"
  let kind := n (f input "typeId")
  let context : OriginalTileHitEffects.Context := {
    dedicatedServer := b (f input "dedicated"),audioSupported := b (f input "audio")
    soundVolume := Float32.ofBits (n (f input "volume")).toUInt32
    netMode := i (f input "net"),gameMenu := b (f input "menu")
    generating := b (f input "generating"),paused := b (f input "paused")
    stopDrops := b (f input "stopDrops"),effectOnly := b (f input "effectOnly")
    cameraCenter := ⟨1000320,-999760⟩,maxWorldViewWidth := 0,attenuationDistance := 0 }
  let (sound,next) := if kind == 7 then OriginalPickupSound.playGrab context random
    else OriginalPickupSound.playCoin context random (b (f input "star"))
  let actual := f row "result"
  check (tag++" presence") sound.isSome (actual != Json.null)
  let mut after := v
  let mut expectedOps : Array (String × Nat) := #[]
  let mut grabCalls := 0
  let mut coinCalls := 0
  if let some sound := sound then
    check (tag++" request") (sound.request.typeId,sound.request.x,sound.request.y,sound.request.style,
      sound.request.volumeScale.toBits,sound.request.pitchOffset.toBits)
      (kind,-1,-1,1,1065353216,0)
    check (tag++" resolved fields") (sound.variation,sound.volume.toBits,sound.pan.toBits,sound.pitch.toBits)
      (n (f actual "variation"),(n (f actual "volume")).toUInt32,(n (f actual "pan")).toUInt32,(n (f actual "pitch")).toUInt32)
    let fresh := v.serial+1
    check (tag++" fresh instance") fresh (n (f actual "id"))
    if kind == 7 then
      if v.grab != 0 then expectedOps := expectedOps.push ("stop",v.grab)
      after := {after with grab := fresh}
      grabCalls := 1
    else
      if v.coins[sound.variation]! != 0 then expectedOps := expectedOps.push ("stop",v.coins[sound.variation]!)
      after := {after with coins := after.coins.set! sound.variation fresh}
      coinCalls := 1
    expectedOps := expectedOps ++ #[("create",fresh),("play",fresh)]
    after := {after with serial := fresh,tracked := after.tracked + if isFna then 1 else 0}
  let nativeOps := (a (f row "ops")).map fun e => (s (f e "kind"),n (f e "id"))
  check (tag++" native Stop/create/play policy") expectedOps nativeOps
  voices (tag++" after") after (f row "after")
  rng (tag++" independently advanced RNG") next (f (f row "after") "random")
  return (next,after,grabCalls,coinCalls)

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected native pickup-sound JSON")
  let d ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  check "Grab not ambient" (b (f (f d "meta") "ambientGrab")) false
  check "Coin not ambient" (b (f (f d "meta") "ambientCoin")) false
  let isFna := b (f (f d "meta") "isFna")
  let mut calls := 0
  let mut grabCalls := 0
  let mut coinCalls := 0
  for m in a (f d "matrix") do
    let random := UnifiedRandom.seed (i (f m "seed"))
    let (_,_,grab,coin) ← run s!"matrix{calls}" random {} isFna (f m "row")
    calls := calls+1
    grabCalls := grabCalls+grab
    coinCalls := coinCalls+coin
  let mut sequences := 0
  for trace in a (f d "traces") do
    let mut random := UnifiedRandom.seed (i (f trace "seed"))
    let mut state : Voices := {}
    rng "trace declared initial seed" random (f (f trace "initial") "random")
    voices "trace declared empty voices" state (f trace "initial")
    let mut step := 0
    for row in a (f trace "rows") do
      let (next,after,grab,coin) ← run s!"{s (f trace "name")}/{step}" random state isFna row
      random := next
      state := after
      step := step+1
      calls := calls+1
      grabCalls := grabCalls+grab
      coinCalls := coinCalls+coin
    sequences := sequences+1
  IO.println s!"PASS {calls} complete native calls / {sequences} continuous sequences / {grabCalls} Grab and {coinCalls} Coin instances; full RNG, bitwise fields, gates and distinct Stop/overlap policy"
