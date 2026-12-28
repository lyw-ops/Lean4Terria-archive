import Lean4Terria.OriginalForestClock
open Lean4Terria Lean4Terria.OriginalForestClock
private def check [BEq α] (a b : α) : IO Unit := unless a == b do throw (IO.userError "saved weather mismatch")
def main (args : List String) : IO Unit := do
  let [world,weatherOffset] := args | throw (IO.userError "world path")
  let bytes ← IO.FS.readBinFile world
  let archive ← IO.ofExcept (OriginalWorld.decodeArchive bytes)
  let saved ← IO.ofExcept (readSavedWorldWeather bytes archive.terrain.header)
  let h := archive.terrain.header
  check (saved.raining,saved.slimeRainTime.toBits,saved.cloudBackgroundActive,saved.clouds,saved.windTarget.toBits)
    (h.raining,h.slimeRainTime.toBits,h.cloudBackgroundActive,h.cloudCount,h.windSpeedTarget.toBits)
  IO.println s!"SAVED {repr (saved.raining,saved.rainTime,saved.maxRain.toBits,saved.slimeRainTime.toBits,saved.cloudBackgroundActive,saved.clouds,saved.windTarget.toBits,saved.sandstorm.active,saved.sandstorm.timeLeft,saved.sandstorm.severity.toBits,saved.sandstorm.intendedSeverity.toBits)}"
  check (readSavedWorldWeather (bytes.extract 0 500) h).toOption.isNone true
  let badNames := bytes.set! (weatherOffset.toNat! + 10) 255 |>.set! (weatherOffset.toNat! + 11) 255 |>.set! (weatherOffset.toNat! + 12) 255 |>.set! (weatherOffset.toNat! + 13) 255
  check (readSavedWorldWeather badNames h).toOption.isNone true
  IO.println "PASS raw saved weather parsing plus truncation/negative-array rejection; separate from native load effects"
