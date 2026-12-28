import Lean.Data.Json
import Lean4Terria.OriginalNightEnemies

open Lean Lean4Terria
open OriginalNightEnemies
open OriginalGreenSlime (Rng)
open OriginalCollision (Vector)

private def arr (j : Json) : Array Json := j.getArr?.toOption.getD #[]
private def int (j : Json) : Int := j.getInt?.toOption.getD 0
private def nat (j : Json) : Nat := (int j).toNat
private def flag (j : Json) : Bool := j.getBool?.toOption.getD false
private def str (j : Json) : String := j.getStr?.toOption.getD ""
private def f32 (j : Json) : Float32 := Float32.ofBits (nat j).toUInt32
private def vec (j : Json) : Vector := let a := arr j; ⟨f32 a[0]!,f32 a[1]!⟩
private def rng (j : Json) : Rng :=
  ⟨(arr (j.getObjValD "table")).map (Int32.ofInt ∘ int),nat (j.getObjValD "index")⟩
private def expect [BEq α] [Repr α] (name : String) (a b : α) : Except String Unit := do
  unless a == b do throw s!"{name}: Lean {repr a}; native {repr b}"

def main (args : List String) : IO Unit := do
  let some path := args.head? | throw <| IO.userError "native JSON required"
  let j ← IO.ofExcept <| (Json.parse (← IO.FS.readFile path)).mapError IO.userError
  let mut count := 0
  for row in arr (j.getObjValD "combat") do
    let f := row.getObjValD
    if (arr (f "frames")).isEmpty then
      let grid : OriginalCollision.Grid := {width:=512,height:=600,tileAt:=fun _ _ => {},rules:=fun _ => {}}
      let some enemy := spawn grid (int (f "id")) 3920 2400 | throw <| IO.userError "default enemy type"
      let check := do
        for (request,name) in #[(enemy.hitSound,"hit"),(enemy.deathSound,"death")] do
          expect "default sound" (request.typeId,request.style) (int ((f name).getObjValD "type"),int ((f name).getObjValD "style"))
          expect "default volume" ((1 : Float32).toBits) (nat ((f name).getObjValD "volume")).toUInt32
        expect "banner" (enemy.bannerInfo.1,enemy.bannerInfo.2.toNat) (int (f "banner"),nat (f "bannerItem"))
      IO.ofExcept <| check.mapError IO.userError
      count := count+1
      continue
    let context : AudioContext := {
      dedicatedServer:=flag (f "dedicated"),supported:=flag (f "supported"),generating:=flag (f "generating")
      netMode:=int (f "netMode"),volume:=f32 (f "volume"),cameraCenter:=vec (f "center")
      viewWidth:=f32 (f "viewWidth"),attenuationDistance:=f32 (f "attenuationDistance") }
    let mut state : AudioState := {}
    let mut random := Rng.seed (int (f "seed"))
    IO.ofExcept <| (expect "initial RNG" random (rng (f "initial"))).mapError IO.userError
    for frame in arr (f "frames") do
      let g := frame.getObjValD
      if flag (g "releaseSplash") then state := {state with splashBusy:=false}
      let result ← IO.ofExcept <| (playAudio context state
        {typeId:=int (g "type"),style:=int (g "style"),position:=vec (f "position")} random).mapError IO.userError
      let check := do
        expect "returned voice" result.played.isSome (flag (g "returned"))
        let operations := arr (g "voiceOps")
        let played := operations.filter fun (x : Json) => str (x.getObjValD "kind") == "play"
        let stopped := operations.filter fun (x : Json) => str (x.getObjValD "kind") == "stop"
        expect "play count" result.played.toArray.size played.size
        expect "stop count" (if result.played.any (fun (s : PlayedSound) => s.stopPrevious) then 1 else 0) stopped.size
        if let some sound := result.played then
          let p := played[0]!.getObjValD
          expect "asset" sound.asset (str (p "asset"))
          expect "volume/pan/pitch bits" (sound.volume.toBits,sound.pan.toBits,sound.pitch.toBits)
            ((nat (p "volume")).toUInt32,(nat (p "pan")).toUInt32,(nat (p "pitch")).toUInt32)
          if sound.stopPrevious then expect "stopped alias" sound.asset (str (stopped[0]!.getObjValD "asset"))
        expect "full56 RNG" result.random (rng (g "rng"))
      IO.ofExcept <| check.mapError fun e => IO.userError s!"context seed{int (f "seed")}, request{int (g "type")}/{int (g "style")}: {e}"
      state := result.state
      random := result.random
      count := count+1
  IO.println s!"PASS {count} full SoundEngine/LegacySoundPlayer calls, gate/voice/parameter/full56 RNG checks"
