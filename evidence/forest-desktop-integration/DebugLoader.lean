import Lean4Terria.OriginalSession
open Lean4Terria
def main (args : List String) : IO Unit := do
  let some world := args.head? | throw (IO.userError "Expected path")
  let archive ← IO.ofExcept <| OriginalWorld.decodeArchive (← IO.FS.readBinFile world)
  let rnd := UnifiedRandom.seed 20261117
  let header := archive.terrain.header
  IO.println (header.cloudBackgroundActive, header.slimeRainTime)
  let (cloud, r) := OriginalForestClock.rollCloudBackground header.cloudBackgroundActive rnd
  let (runt, rep) := OriginalLiquid.Runtime.load archive.terrain 42 r (hooks := OriginalLiquid.objectHooks)
  let (weather, outputRandom) := OriginalForestClock.finishOrdinaryLoad rep.loaderRandom header.tenthAnniversary
  IO.println s!"cloud {repr cloud}, settle {rep.settleCalls}, draws {rep.loaderDraws}, loader cursor {rep.loaderRandom.state.2}, cursor after critters {outputRandom.state.2}, result {repr weather}"
  IO.println s!"after header: {repr (OriginalForestClock.finishOrdinaryLoad r).1}"
  IO.println runt.liquid.numLiquid
