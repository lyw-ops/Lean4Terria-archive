import Lean4Terria.OriginalPlayerFile
open Lean4Terria
private def putI32 (bytes : ByteArray) (at_ : Nat) (value : Int) : ByteArray := Id.run do
  let v := UInt32.ofInt value
  let mut bytes := bytes
  for i in [:4] do bytes := bytes.set! (at_ + i) (v >>> (i*8).toUInt32).toUInt8
  return bytes
def main (args : List String) : IO Unit := do
  let [source, destination] := args | throw (IO.userError "source.plain destination.plain")
  let a ← IO.ofExcept ((OriginalPlayerFile.decodePlain (← IO.FS.readBinFile source)).mapError IO.userError)
  let health := { a.health with
    buffType := (Array.replicate 44 0).set! 0 2
    buffTime := (Array.replicate 44 0).set! 0 18000 }
  let coins := a.coinAndAmmo.set! 0 (some (OriginalItems.Stack.ofItem 71 99))
  let coins := coins.set! 1 (some (OriginalItems.Stack.ofItem 72 12))
  let coins := coins.set! 2 (some (OriginalItems.Stack.ofItem 73 3))
  let coins := coins.set! 3 (some (OriginalItems.Stack.ofItem 74 1))
  let mut bytes ← IO.ofExcept ((a.encodePlain a.inventory a.mouseItem coins a.banks (some health)).mapError IO.userError)
  let signature := (putI32 (putI32 (ByteArray.mk (Array.replicate (44*8) 0)) 0 2) 4 18000)
  let candidates := (Array.range bytes.size).filter fun i => bytes.extract i (i+44*8) == signature
  unless candidates.size == 1 do throw (IO.userError s!"ambiguous serialized buff block: {candidates}")
  let at_ := candidates[0]! - 1
  for i in [:44] do
    bytes := putI32 bytes (at_ + 1 + i*8) 0
    bytes := putI32 bytes (at_ + 5 + i*8) 0
  for (slot,id,time) in #[((0:Nat),(23:Int),(18000:Int)), (1,48,18000), (2,2,18000), (3,24,1800)] do
    bytes := putI32 bytes (at_+1+slot*8) id
    bytes := putI32 bytes (at_+5+slot*8) time
  let checked ← IO.ofExcept ((OriginalPlayerFile.decodePlain bytes).mapError IO.userError)
  unless checked.health.buffType.extract 0 4 == #[23,48,2,24] do throw (IO.userError "fixture layout")
  IO.FS.writeBinFile destination bytes
  IO.println s!"Buff fixture: ids {checked.health.buffType.extract 0 4}, health {checked.health.statLife}/{checked.health.statLifeMax}"
