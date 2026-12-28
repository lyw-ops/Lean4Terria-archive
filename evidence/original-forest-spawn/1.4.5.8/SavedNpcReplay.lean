import Lean.Data.Json
import Lean4Terria.OriginalWorld

open Lean Lean4Terria OriginalWorld

private def field (json : Json) (key : String) : Json := json.getObjValD key
private def int (json : Json) : Int := json.getInt?.toOption.getD 0
private def jsonBool (json : Json) : Bool := json.getBool?.toOption.getD false

def main (args : List String) : IO Unit := do
  let [world, capture] := args | throw (IO.userError "Expected a .wld and native NPC JSON.")
  let archive ← IO.ofExcept (decodeArchive (← IO.FS.readBinFile world))
  let saved ← IO.ofExcept archive.readNpcs
  let json ← IO.ofExcept (Json.parse (← IO.FS.readFile capture))
  let expected ← IO.ofExcept json.getArr?
  unless saved.town.size == expected.size && saved.shimmeredTypes.isEmpty && saved.persistent.isEmpty do
    throw (IO.userError "Saved NPC sections differ from the seed 42 native capture.")
  for (npc, native) in saved.town.zip expected do
    let position ← IO.ofExcept (field native "position").getArr?
    let expected : SavedTownNpc := {
      typeId := int (field native "type")
      name := (field native "name").getStr?.toOption.getD ""
      position := (Float32.ofBits (int position[0]!).toNat.toUInt32,
        Float32.ofBits (int position[1]!).toNat.toUInt32)
      homeless := jsonBool (field native "homeless")
      homeTile := (int (field native "homeTileX"), int (field native "homeTileY"))
      homelessDespawn := jsonBool (field native "homelessDespawn")
      variation := int (field native "townNpcVariationIndex") }
    unless npc == expected do throw (IO.userError s!"Lean {repr npc}, original {repr expected}")
    IO.println s!"NPC {npc.typeId}, {npc.name}, position {npc.position}, home {npc.homeTile}."
