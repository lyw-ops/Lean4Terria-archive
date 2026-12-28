import Lean.Data.Json.FromToJson
import Lean.Data.Json.Parser
import Lean4Terria.OriginalRecipeCraft

open Lean Lean4Terria OriginalRecipeCatalog

structure BiomeCase where
  caseName : String
  tiles : Array (Array Nat)
  zoneSnow : Bool
  zoneGraveyard : Bool
  position : Array Float
  deriving FromJson

def main (arguments : List String) : IO Unit := do
  let [world, biomes, prefixes] := arguments | throw (IO.userError "Expected world, biome JSON and prefix TSV")
  let terrain ← IO.ofExcept ((OriginalWorld.decode (← IO.FS.readBinFile world)).mapError IO.userError)
  let raw ← IO.ofExcept ((Json.parse (← IO.FS.readFile biomes)).mapError IO.userError)
  let cases ← IO.ofExcept ((fromJson? raw : Except String (Array BiomeCase)).mapError IO.userError)
  for sc in cases do
    let mut changed := terrain
    for tile in sc.tiles do
      let [x,y,id] := tile.toList | throw (IO.userError "Invalid tile")
      changed := (changed.replaceTile x y { id := some id.toUInt16 }).getD changed
    let [x,y] := sc.position.toList | throw (IO.userError "Missing player position")
    let actual := biomeFlagsAt changed { position := ⟨x.toFloat32,y.toFloat32⟩, velocity := ⟨0,0⟩ }
    unless actual == (sc.zoneSnow, sc.zoneGraveyard) do
      throw (IO.userError s!"{sc.caseName}: {repr actual} != {repr (sc.zoneSnow, sc.zoneGraveyard)}")
    IO.println s!"{sc.caseName}: snow and graveyard flags agree"
  let mut checked := 0
  for line in (← IO.FS.readFile prefixes).splitOn "\n" do
    if line.isEmpty then continue
    let [item,seed,affix,next] := line.splitOn "\t" | throw (IO.userError "Invalid prefix data")
    let (some item, some seed, some affix, some next) := (item.toNat?,seed.toInt?,affix.toNat?,next.toInt?)
      | throw (IO.userError "Invalid prefix values")
    let (actual, rng) := rollNaturalPrefix item.toUInt16 (UnifiedRandom.seed seed)
    unless actual.toNat == affix && rng.nextInt.1 == next do
      throw (IO.userError s!"Item {item}, seed {seed}: {actual}/{rng.nextInt.1} != {affix}/{next}")
    checked := checked+1
  IO.println s!"{checked}/{checked} prefix and RNG checks"
