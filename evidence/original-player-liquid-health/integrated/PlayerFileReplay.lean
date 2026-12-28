import Lean4Terria.OriginalPlayerFile

open Lean4Terria OriginalPlayerFile OriginalPlayerLiquidHealth

def main (args : List String) : IO Unit := do
  let [file, destination] := args | throw (IO.userError "Expected plaintext character and output directory")
  let raw ← IO.FS.readBinFile file
  let a ← IO.ofExcept (decodePlain raw)
  let h := a.health
  unless h.statLife == 75 && h.statLifeMax == 220 && h.deathsPVE == 7 && !h.dead do
    throw <| IO.userError s!"Unexpected native input {repr h}"
  let unchanged ← IO.ofExcept (a.encodePlain a.inventory)
  unless unchanged == raw do throw (IO.userError "Untouched archive changed")
  let timestamp : Int := 5250423240427387904
  let edit := { h with
    statLife := 0
    dead := true
    respawnTimer := 360
    deathsPVE := 8
    buffType := h.buffType.set! 0 48 |>.set! 1 24 |>.set! 2 21
    buffTime := h.buffTime.set! 0 1000 |>.set! 1 420 |>.set! 2 120 }
  let cursor := some (OriginalItems.Stack.ofItem 9 15)
  let dead ← IO.ofExcept (a.encodePlain a.inventory cursor (health := some edit) (savedAt := timestamp))
  let b ← IO.ofExcept (decodePlain dead)
  unless b.health.dead && b.health.respawnTimer == 360 && b.health.deathsPVE == 8 &&
      b.health.buffType.extract 0 3 == #[0, 0, 21] && b.health.buffTime.extract 0 3 == #[0, 0, 120] &&
      b.mouseItem == cursor do
    throw (IO.userError s!"Decoded dead archive {repr b.health}")
  let pending := b.enterWorld (timestamp + 10000000)
  let revived := b.enterWorld (timestamp + 60000000)
  unless pending.dead && pending.respawnTimer == 300 && !revived.dead && revived.statLife == 110 &&
      revived.immuneTime == 60 && revived.deathsPVE == 8 do
    throw (IO.userError s!"Unexpected offline recovery {repr pending} / {repr revived}")
  let alive ← IO.ofExcept (b.encodePlain b.inventory none (health := some revived) (savedAt := timestamp))
  let c ← IO.ofExcept (decodePlain alive)
  unless !c.health.dead && c.health.respawnTimer == 0 && c.health.statLife == 110 &&
      c.health.statLifeMax == 220 && c.mouseItem.isNone && c.health.deathsPVE == 8 &&
      c.inventory == a.inventory && c.coinAndAmmo == a.coinAndAmmo do
    throw (IO.userError "Re-encoded living character did not round trip")
  IO.FS.writeBinFile (System.FilePath.mk destination / "dead-test.bin") dead
  IO.FS.writeBinFile (System.FilePath.mk destination / "revived-test.bin") alive
  IO.println "Player archive round trip: both death record lengths, cursor, offline time, persistent versus temporary buffs"
