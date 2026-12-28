import Lean.Data.Json
import Lean4Terria.OriginalPlayerFile
open Lean Lean4Terria OriginalPlayerEquipment
private def a (j : Json) := j.getArr?.toOption.getD #[]
private def n (j : Json) := j.getNat?.toOption.getD 0
private def i (j : Json) := j.getInt?.toOption.getD 0
private def b (j : Json) := j.getBool?.toOption.getD false
private def s (j : Json) := j.getStr?.toOption.getD ""
private def f := Json.getObjValD
private def check [BEq α] [Repr α] (tag : String) (x y : α) : IO Unit := do
  unless x == y do throw (IO.userError s!"{tag}: Lean {repr x}, original {repr y}")

private def hexDigit (c : Char) : UInt8 :=
  if c.isDigit then (c.toNat - '0'.toNat).toUInt8 else (c.toNat - 'a'.toNat + 10).toUInt8
private def unhex (text : String) : ByteArray := Id.run do
  let chars := text.toList.toArray
  let mut bytes := ByteArray.emptyWithCapacity (chars.size / 2)
  for k in [:chars.size / 2] do
    bytes := bytes.push (hexDigit chars[2 * k]! * 16 + hexDigit chars[2 * k + 1]!)
  return bytes
private def hex (bytes : ByteArray) : String := Id.run do
  let digits := "0123456789abcdef".toList.toArray
  let mut out := ""
  for byte in bytes do
    out := (out.push digits[byte.toNat / 16]!).push digits[byte.toNat % 16]!
  return out

/-- A native item record as (type, stack, prefix, favorited). -/
private def native (j : Json) : Nat × Nat × Nat × Bool := (n (f j "type"), n (f j "stack"), n (f j "prefix"), b (f j "favorited"))
private def ofSlot (slot : Slot) : Nat × Nat × Nat × Bool := (slot.item.toNat, slot.stack, slot.prefixId.toNat, slot.favorited)
private def ofStack (slot : Option OriginalItems.Stack) : Nat × Nat × Nat × Bool :=
  match slot with
  | none => (0, 0, 0, false)
  | some stack => (stack.item.toNat, stack.count, stack.prefixId.toNat, stack.favorite)

private def compareEquipment (tag : String) (equipment : Equipment) (state : Json) : IO Unit := do
  check (tag++" armor") (equipment.armor.map ofSlot) ((a (f state "armor")).map native)
  check (tag++" dye") (equipment.dye.map ofSlot) ((a (f state "dye")).map native)
  check (tag++" miscEquips") (equipment.miscEquips.map ofSlot) ((a (f state "miscEquips")).map native)
  check (tag++" miscDyes") (equipment.miscDyes.map ofSlot) ((a (f state "miscDyes")).map native)
  check (tag++" hideVisibleAccessory") equipment.hideVisibleAccessory ((a (f state "hideVisibleAccessory")).map b)
  check (tag++" hideMisc") equipment.hideMisc.toNat (n (f state "hideMisc"))
  check (tag++" extraAccessory") equipment.extraAccessory (b (f state "extraAccessory"))
  check (tag++" CurrentLoadoutIndex") equipment.currentLoadout (n (f state "currentLoadout"))
  let loadouts := a (f state "loadouts")
  check (tag++" loadout count") equipment.loadouts.size loadouts.size
  for k in [:loadouts.size] do
    let loadout := equipment.loadouts[k]!
    check (tag++s!" loadout{k} armor") (loadout.armor.map ofSlot) ((a (f loadouts[k]! "armor")).map native)
    check (tag++s!" loadout{k} dye") (loadout.dye.map ofSlot) ((a (f loadouts[k]! "dye")).map native)
    check (tag++s!" loadout{k} hide") loadout.hide ((a (f loadouts[k]! "hide")).map b)

/-- The fields the module read before this change, against the original's loaded player. -/
private def compareRest (tag : String) (name : String) (inventory : OriginalItems.Inventory)
    (health : OriginalPlayerLiquidHealth.Health) (appearance : OriginalPlayerFile.Appearance) (state : Json) : IO Unit := do
  check (tag++" name") name (s (f state "name"))
  check (tag++" inventory") (inventory.map ofStack) ((a (f state "inventory")).map native)
  check (tag++" life/mana") (health.statLife, health.statLifeMax, health.statMana, health.statManaMax)
    (i (f state "statLife"), i (f state "statLifeMax"), i (f state "statMana"), i (f state "statManaMax"))
  check (tag++" dead") (health.dead, if health.dead then health.respawnTimer else 0)
    (b (f state "dead"), if b (f state "dead") then i (f state "respawnTimer") else 0)
  check (tag++" hair/skin") (appearance.hair.toNat, appearance.skinVariant.toNat) (n (f state "hair"), n (f state "skinVariant"))

/-- The stored voice against the original: the byte it wrote, the variant it uses after loading
(clamped to 1..4), the pitch bits, and `voiceOverride`, which is not in the file. -/
private def compareVoice (tag : String) (voice : OriginalPlayerFile.Voice) (writtenVariant : Nat) (state : Json) : IO Unit := do
  check (tag++" stored voice byte") voice.variant.toNat (writtenVariant % 256)
  check (tag++" voiceVariant after load") voice.loadedVariant (i (f state "voiceVariant"))
  check (tag++" voicePitchOffset bits") voice.pitchOffset.toBits.toNat (n (f state "voicePitchOffset"))
  check (tag++" voiceOverride is run-time only") (n (f state "voiceOverride")) 0

/-- The declared new voice of each fixture; `none` leaves the parameter out. -/
private def newVoice (name : String) : Option OriginalPlayerFile.Voice :=
  let v := fun (variant : UInt8) (bits : UInt32) => some ({ variant, pitchOffset := Float32.ofBits bits } : OriginalPlayerFile.Voice)
  match name with
  | "VoiceDefault" => v 1 0x80000000          -- same variant, -0 over the stored +0
  | "VoiceTwoHigh" => v 1 0xbf800000          -- -1
  | "VoiceOneFemaleSkin" => v 4 0x3eaaaaab    -- 1/3
  | "VoiceThreeLow" => none
  | "VoiceFourMax" => v 2 0
  | "VoiceTinyPitchDead" => v 2 0x3e800000    -- 0.25, same variant
  | "VoiceZero" => v 0 0x3f000001
  | "VoiceSeven" => v 9 0x3dcccccd
  | "VoiceTwoHundred" => v 255 0x7f800000     -- +infinity
  | _ => v 1 0x3dcccccd

private def set (slots : Array Slot) (index : Nat) (slot : Slot) : Array Slot := slots.set! index slot

/-- The declared edits, by fixture name. Returns the new equipment, inventory, cursor item and health. -/
private def edit (name : String) (archive : OriginalPlayerFile.Archive) :
    Equipment × OriginalItems.Inventory × Option OriginalItems.Stack × Option OriginalPlayerLiquidHealth.Health :=
  let e := archive.equipment
  let name := match name with
    | "VoiceDefault" | "VoiceZero" | "VoiceNegativePitchBits" => "Bare"
    | "VoiceTwoHigh" | "VoiceSeven" | "VoiceThreeLow" => "Copper"
    | "VoiceFourMax" | "VoiceOneFemaleSkin" => "Loadouts"
    | "VoiceTinyPitchDead" | "VoiceTwoHundred" => "Dead"
    | other => other
  match name with
  | "Bare" =>
    let armor := set (set (set (set (set (set e.armor 0 (.ofItem 92)) 1 (.ofItem 83 0 true)) 2 (.ofItem 79)) 3 (.ofItem 54 65))
      8 (.ofItem 49)) 10 (.ofItem 264)
    let loadout0 := { e.loadouts[0]! with armor := set e.loadouts[0]!.armor 0 { item := 89, stack := 1, favorited := true } }
    let loadout1 := { e.loadouts[1]! with hide := e.loadouts[1]!.hide.set! 5 true }
    ({ e with armor, dye := set e.dye 0 (.ofItem 1007), miscEquips := set e.miscEquips 4 (.ofItem 84)
              miscDyes := set e.miscDyes 4 (.ofItem 1011)
              hideVisibleAccessory := (e.hideVisibleAccessory.set! 2 true).set! 9 true, hideMisc := 3
              extraAccessory := true, currentLoadout := 2
              loadouts := (e.loadouts.set! 0 loadout0).set! 1 loadout1 },
     archive.inventory.set! 0 (some { item := 3509 }), archive.mouseItem, none)
  | "Copper" =>
    -- everything off, the accessory in slot 3 loses its prefix, and a cursor item is added (nine more
    -- bytes in front of the loadouts)
    let armor := (Array.replicate 20 ({} : Slot)).set! 3 (.ofItem 54) |>.set! 4 (.ofItem 49 65 false)
    let loadout2 := { e.loadouts[2]! with dye := set e.loadouts[2]!.dye 3 { item := 1008, stack := 1 }
                                          armor := set e.loadouts[2]!.armor 19 { item := 285, stack := 1, prefixId := 76 } }
    ({ e with armor, dye := Array.replicate 10 {}, miscEquips := Array.replicate 5 {}, miscDyes := Array.replicate 5 {}
              hideVisibleAccessory := Array.replicate 10 false, hideMisc := 0, extraAccessory := false
              currentLoadout := 1, loadouts := e.loadouts.set! 2 loadout2 },
     archive.inventory, some { item := 8, count := 40 }, none)
  | "Loadouts" =>
    -- the cursor item goes away (the temporary section shrinks) and the player dies (the death record grows)
    let armor := set (set e.armor 0 e.armor[1]!) 1 e.armor[0]!
    ({ e with armor, currentLoadout := 0, loadouts := e.loadouts.set! 2 {}
              hideVisibleAccessory := e.hideVisibleAccessory.set! 8 true },
     archive.inventory.set! 1 none, none, some { archive.health with dead := true, respawnTimer := 300, statLife := 0 })
  | _ =>
    -- "Dead": back to life (the death record shrinks), Gold over Wood, a favourite accessory
    let armor := set (set (set (set e.armor 0 (.ofItem 92)) 1 (.ofItem 83)) 2 (.ofItem 79)) 9 (.ofItem 193 62 true)
    ({ e with armor, currentLoadout := 1, extraAccessory := true },
     archive.inventory, archive.mouseItem, some { archive.health with dead := false, respawnTimer := 0, statLife := 73 })

private def editedPlain (file : Json) : IO (OriginalPlayerFile.Archive × ByteArray × Equipment × OriginalItems.Inventory ×
    Option OriginalPlayerLiquidHealth.Health) := do
  let name := s (f file "name")
  let plain := unhex (s (f file "plaintext"))
  let archive ← IO.ofExcept ((OriginalPlayerFile.decodePlain plain).mapError IO.userError)
  let (equipment, inventory, mouse, health) := edit name archive
  let written ← IO.ofExcept (match newVoice name with
    | none => (archive.encodePlain inventory mouse archive.coinAndAmmo archive.banks health
        (savedAt := 5250000000000000000) (equipment := equipment)).mapError IO.userError
    | some voice => (archive.encodePlain inventory mouse archive.coinAndAmmo archive.banks health
        (savedAt := 5250000000000000000) (equipment := equipment) (voice := voice)).mapError IO.userError)
  return (archive, written, equipment, inventory, health)

def main (args : List String) : IO Unit := do
  match args with
  | ["decode", codec, out] =>
    -- Phase 1: what the original wrote, read by Lean, against what the original read back itself.
    let d ← IO.ofExcept (Json.parse (← IO.FS.readFile codec))
    check "desktop executable" (s (f d "desktopSha256")) "d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0"
    let mut written := #[]
    for file in a (f d "files") do
      let name := s (f file "name")
      check (name++" original load status") (s (f (f file "loaded") "loadStatus")) "0"
      let state := f (f file "loaded") "state"
      let plain := unhex (s (f file "plaintext"))
      let archive ← IO.ofExcept ((OriginalPlayerFile.decodePlain plain).mapError IO.userError)
      compareVoice name archive.voice (n (f (f file "written") "voiceVariant")) state
      compareEquipment name archive.equipment state
      compareRest name archive.name (archive.inventory ++ archive.coinAndAmmo) archive.health archive.appearance state
      let same ← IO.ofExcept ((archive.encodePlain archive.inventory).mapError IO.userError)
      check (name++" unchanged encode is the original plaintext") (hex same) (hex plain)
      let (_, edited, _, _, _) ← editedPlain file
      -- Lean reads its own output back
      let again ← IO.ofExcept ((OriginalPlayerFile.decodePlain edited).mapError IO.userError)
      let (_, _, equipment, inventory, _) ← editedPlain file
      check (name++" Lean reads its own equipment") (again.equipment == equipment) true
      let wanted := (newVoice name).getD archive.voice
      check (name++" Lean reads its own voice") (again.voice.variant, again.voice.pitchOffset.toBits) (wanted.variant, wanted.pitchOffset.toBits)
      check (name++" Lean reads its own inventory") (again.inventory.map ofStack) (inventory.map ofStack)
      written := written.push (Json.mkObj [("name", name), ("plaintext", hex edited)])
    IO.FS.writeFile out (Json.arr written).compress
    IO.println s!"PASS decode: {written.size} original character files; voice, equipment, loadouts, inventory, life and appearance equal the original's own read-back; unchanged encode is byte-identical; {written.size} edited plaintexts written"
  | ["verify", codec, readback] =>
    -- Phase 2: what Lean wrote, read by the original.
    let d ← IO.ofExcept (Json.parse (← IO.FS.readFile codec))
    let r ← IO.ofExcept (Json.parse (← IO.FS.readFile readback))
    check "desktop executable" (s (f r "desktopSha256")) "d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0"
    let files := a (f d "files")
    let loaded := a (f r "files")
    check "file count" loaded.size files.size
    let mut differing := 0
    for k in [:files.size] do
      let name := s (f files[k]! "name")
      check (name++" same file") (s (f loaded[k]! "name")) name
      let (archive, written, equipment, inventory, health) ← editedPlain files[k]!
      check (name++" original load status of the Lean-written file") (s (f (f loaded[k]! "loaded") "loadStatus")) "0"
      let state := f (f loaded[k]! "loaded") "state"
      compareEquipment (name++" read by the original") equipment state
      let wanted := (newVoice name).getD archive.voice
      compareVoice (name++" read by the original") wanted wanted.variant.toNat state
      compareRest (name++" read by the original") archive.name (inventory ++ archive.coinAndAmmo)
        (health.getD archive.health) archive.appearance state
      -- The original then saved it again: same length, and Lean reads the same equipment from it.
      check (name++" original re-save succeeded") (f loaded[k]! "failure" == Json.null) true
      let resaved := unhex (s (f loaded[k]! "resaved"))
      let again ← IO.ofExcept ((OriginalPlayerFile.decodePlain resaved).mapError IO.userError)
      check (name++" equipment after the original's re-save") (again.equipment == equipment) true
      -- the re-save stores the clamped variant
      check (name++" voice after the original's re-save") (again.voice.variant.toNat, again.voice.pitchOffset.toBits)
        (wanted.loadedVariant.toNat, wanted.pitchOffset.toBits)
      -- The probe re-saves with an empty cursor (`Main.mouseItem` is not part of the player), so a file
      -- written with a cursor item comes back nine bytes shorter; equal lengths are compared byte by byte.
      if resaved.size == written.size then
        let count := ((List.range written.size).filter fun k => written[k]! != resaved[k]!).length
        IO.println s!"  {name}: re-save has the same length {written.size}; {count} bytes differ"
        differing := differing + count
      else IO.println s!"  {name}: re-save length {resaved.size}, Lean wrote {written.size}"
    IO.println s!"PASS verify: {files.size} Lean-written character files loaded by the original with status Ok; voice, equipment, loadouts, inventory, life and appearance as written; Lean reads the same equipment from the original's re-save ({differing} bytes differ in the same-length re-saves)"
  | _ => throw (IO.userError "usage: decode CODEC.json OUT.json | verify CODEC.json READBACK.json")
