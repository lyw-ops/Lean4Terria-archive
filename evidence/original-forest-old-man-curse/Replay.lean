import Lean.Data.Json
import Lean4Terria.OriginalForestOldManCurse

open Lean Lean4Terria
open OriginalForestOldManCurse
open OriginalCollision (Vector)
open OriginalForestGuideDialogue (Rng State)

private def field (j : Json) := j.getObjValD
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def str (j : Json) := j.getStr?.toOption.getD ""
private def int (j : Json) := j.getInt?.toOption.getD 0
private def nat (j : Json) := (int j).toNat
private def flag (j : Json) := j.getBool?.toOption.getD false
private def float32 (j : Json) := Float32.ofBits (nat j).toUInt32
private def vec (j : Json) : Vector := ⟨float32 (arr j)[0]!, float32 (arr j)[1]!⟩
private def bits (v : Vector) := #[v.x.toBits, v.y.toBits]

private def check [BEq α] [Repr α] (tag : String) (actual expected : α) : IO Unit :=
  unless actual == expected do throw (IO.userError s!"{tag}: Lean {repr actual}, desktop {repr expected}")

private def rngCheck (tag : String) (rng : Rng) (j : Json) : IO Unit := do
  check (tag ++ " RNG index") rng.inext (nat (field j "index"))
  check (tag ++ " RNG full table") (rng.table.map Int32.toInt) ((arr (field j "table")).map int)

private def phaseCheck (tag : String) (before after : Rng) (j : Json) : IO Nat := do
  rngCheck (tag ++ " before") before (field j "before")
  rngCheck (tag ++ " after") after (field j "after")
  let samples := arr (field j "samples")
  let mut random := before
  for (sample, i) in samples.zipIdx do
    let (value, next) := random.internalSample
    check s!"{tag} sample {i}" value.toInt (int sample)
    random := next
  check (tag ++ " per-sample vs phase replay") random after
  return samples.size

private def talkText (language : Json) (key : String) : String :=
  if key == "-" then "" else str (field language key)

private def talkCheck (language : Json) (tag : String) (state : State) (native : Json) : IO Unit := do
  check (tag ++ " talkNPC") state.talkNPC (int (field native "talk"))
  check (tag ++ " text") (talkText language state.text.toKey) (str (field native "text"))
  check (tag ++ " npcChatRelease") state.npcChatRelease (flag (field native "releasing"))

private def partCheck (tag : String) (part : Part) (native : Json) : IO Unit := do
  for (value, key) in #[(Int.ofNat part.slot, "slot"), (part.slot, "who"), (part.typeId, "type"),
      (part.typeId, "netID"), (part.width, "width"), (part.height, "height"), (part.life.toNat, "life"),
      (part.lifeMax, "lifeMax"), (part.damage, "damage"), (part.damage, "defDamage"),
      (part.defense, "defense"), (part.defense, "defDefense"), (part.aiStyle, "aiStyle"),
      (part.target, "target"), (part.direction, "direction"), (part.directionY, "directionY"),
      (part.spriteDirection, "spriteDirection"), (part.timeLeft, "timeLeft"), (2, "protect")] do
    check (tag ++ " " ++ key) value (int (field native key))
  for (value, key) in #[(part.position, "position"), (part.velocity, "velocity")] do
    check (tag ++ " " ++ key) (bits value) (bits (vec (field native key)))
  check (tag ++ " ai bits") (#[part.ai0.toBits, part.ai1.toBits, part.ai2.toBits, part.ai3.toBits])
    ((arr (field native "ai")).map (·.getNat?.toOption.getD 0 |>.toUInt32))
  check (tag ++ " localAI") ((arr (field native "localAI")).map int) #[0, 0, 0, 0]
  check (tag ++ " rotation") part.rotation.toBits (float32 (field native "rotation")).toBits
  check (tag ++ " scale and knockback") (float32 (field native "scale"), float32 (field native "knockback")) (1, 0)
  for (value, key) in #[(true, "active"), (part.netUpdate, "netUpdate"), (true, "noGravity"),
      (true, "noTileCollide"), (part.typeId == headType, "boss"), (false, "friendly"),
      (false, "townNPC"), (false, "wet")] do
    check (tag ++ " " ++ key) value (flag (field native key))

private def birthCheck (tag : String) (spawn : Spawn) (native : Json) : IO Unit := do
  check (tag ++ " NewNPC arguments") (spawn.part.slot, spawn.x, spawn.y, spawn.part.typeId, spawn.start)
    (nat (field native "slot"), int (field native "x"), int (field native "y"),
      nat (field native "type"), nat (field native "start"))
  check (tag ++ " source") (if spawn.part.typeId == headType then "EntitySource_BossSpawn" else "EntitySource_Parent")
    (str (field native "source"))
  check (tag ++ " RNG before allocation") (nat (field native "atSamples")) 0
  let base := { spawn.part with ai0 := 0, ai1 := 0, ai2 := 0, ai3 := 0, target := 255 }
  partCheck (tag ++ " NewNPC returned") base (field native "state")

private def buttonsCheck (language : Json) (tag : String) (visible : Bool) (native : Json) : IO Unit := do
  let actual := (arr native).map fun row => (str (field row "kind"), str (field row "text"))
  let close := ("CloseChat", talkText language "LegacyInterface.52")
  let curse := ("OldManCurse", talkText language "LegacyInterface.50")
  check tag actual (if visible then #[close, curse] else #[close])

private def emit : EmitEffect := sampleEffect fun pos =>
  let request : OriginalForestGuideDialogue.Rect := ⟨pos.x.toInt32.toInt, pos.y.toInt32.toInt, 10, 10⟩
  let screen : OriginalForestGuideDialogue.Rect := ⟨1350, 1420, 1920, 1504⟩
  screen.intersects request

private def replay (language case : Json) : IO (Nat × Nat × Nat) := do
  let label := str (field case "label")
  let oldIndex := nat (field case "oldSlot")
  let oldNative := field case "oldBefore"
  let old : Slot := {
    typeId := oldManType, active := true
    position := vec (field oldNative "position"), width := nat (field oldNative "width")
    height := nat (field oldNative "height") }
  let blocked := (arr (field case "blocked")).map nat
  let protectedSlots := (arr (field case "protectedSlots")).map nat
  let mut slots := (Array.range 200).map fun i =>
    if i == oldIndex then old
    else if blocked.contains i then { typeId := 1, active := true }
    else if protectedSlots.contains i then { protectedTicks := 2 }
    else {}
  let mouse := arr (field case "mouse")
  let input : OriginalForestGuideDialogue.Input := { mouse := ⟨int mouse[0]!, int mouse[1]!, 1, 1⟩, mouseRight := true }
  let target : LocalTarget := {
    position := ⟨float32 (field case "px"), float32 (field case "py")⟩
  }
  let player : OriginalForestGuideDialogue.Player := {
    body := ⟨target.position.x, target.position.y, target.width, target.height⟩
  }
  let npc : OriginalForestGuideDialogue.Npc := {
    index := oldIndex, type := oldManType, townNPC := true,
    body := ⟨old.position.x, old.position.y, old.width, old.height⟩,
    frameWidth := 40, frameHeight := 56, aiStyle := 7 }
  let day := flag (field case "day")
  let evening := flag (field case "evening")
  let stats : PlayerStats := { lifeMax := int (field case "maxLife"), defense := int (field case "defense") }
  let baseRng := OriginalGreenSlime.Rng.seed (int (field case "seed"))
  let looked := hover input player #[npc] ⟨day, false⟩ stats baseRng {}
  check (label ++ " supported interaction") looked.unsupported none
  check (label ++ " NPC hover") looked.effects.hovering (some oldIndex)
  check (label ++ " close windows and play opening sound") (looked.effects.closeWindows, looked.effects.sound) (true, some 24)
  talkCheck language (label ++ " open chat") looked.state (field case "chat")
  let mut sampleTotal ← phaseCheck (label ++ " hover") baseRng looked.rng (field case "looked")
  buttonsCheck language (label ++ " initial menu") (curseVisible ⟨day, false⟩ looked.state slots) (field case "firstButtons")
  let time : Time := ⟨day && !evening, false⟩
  let visible := curseVisible time looked.state slots
  buttonsCheck language (label ++ " latest menu") visible (field case "buttons")
  let menuSamples ← phaseCheck (label ++ " menu") looked.rng looked.rng (field case "menu")
  sampleTotal := sampleTotal + menuSamples
  let hovered := visible && !(flag (field case "pointerOutside"))
  check (label ++ " mouse hit") (if hovered then #["OldManCurse"] else #[]) ((arr (field case "hit")).map str)
  let leftRelease := !(flag (field case "holdLeft"))
  let pressed := click time ⟨hovered, !day || evening, leftRelease, true⟩ looked.state slots looked.rng
  let nativeClick := field case "click"
  let clickSamples ← phaseCheck (label ++ " click") looked.rng pressed.random nativeClick
  sampleTotal := sampleTotal + clickSamples
  talkCheck language (label ++ " click chat") pressed.state (field case "afterUi")
  check (label ++ " mouse edge") (leftRelease && !pressed.consumed) (flag (field (field case "afterUi") "mouseLeftRelease"))
  let maybeOld := (arr (field case "afterClick")).find? (fun actor => nat (field actor "slot") == oldIndex)
  let some oldAfterClick := maybeOld | throw (IO.userError (label ++ " missing Old Man after click"))
  check (label ++ " Old Man marked in click") pressed.slots[oldIndex]!.ai3.toBits
    (float32 (arr (field oldAfterClick "ai"))[3]!).toBits
  check (label ++ " Old Man remains active") pressed.slots[oldIndex]!.active true
  let clickBirths := arr (field nativeClick "births")
  check (label ++ " head count") clickBirths.size (if pressed.spawn.isSome then 1 else 0)
  let stage := arr (field case "stage")
  let some spawn := pressed.spawn | return (0, stage.size, sampleTotal)
  birthCheck (label ++ " head") spawn clickBirths[0]!
  let headNative := (arr (field case "afterClick")).find? (fun n => nat (field n "type") == headType)
  let some headNative := headNative | throw (IO.userError (label ++ " no active head after click"))
  partCheck (label ++ " head after click") spawn.part headNative
  check (label ++ " announcement request") pressed.announce true
  slots := pressed.slots
  let mut random := OriginalGreenSlime.Rng.seed (int (field case "npcSeed"))
  let mut head := spawn.part
  let mut hands : Array Spawn := #[]
  let mut visited := #[]
  for index in [:slots.size] do
    let slot := slots[index]!
    if !slot.active || !#[headType, handType, oldManType].contains slot.typeId then continue
    let row := stage[visited.size]!
    check (label ++ " NPC turn order") index (nat (field row "slot"))
    check (label ++ " NPC type") slot.typeId (nat (field row "type"))
    visited := visited.push index
    let after := field row "after"
    let movement := field row "movement"
    let beforeRng := random
    let sites := (arr (field movement "sites")).map fun site => (str site).splitOn " → "
    let effectSources := sites.map fun stack => stack[3]?.getD ""
    if slot.typeId == oldManType then
      let some ended := retireOldMan slot ⟨0, 0⟩ emit random | throw (IO.userError (label ++ " Old Man removal missing"))
      check (label ++ " retirement active and life") (ended.slot.active, ended.life)
        (flag (field after "active"), int (field after "life"))
      check (label ++ " effects on retirement") ended.effects.size 55
      check (label ++ " retirement RNG sources and order") effectSources
        (Array.replicate 300 "Dust.NewDust" ++ Array.replicate 10 "Gore.NewGore")
      slots := slots.set! index ended.slot
      random := ended.random
    else if slot.typeId == headType then
      partCheck (label ++ " head before its first turn") head (field row "before")
      let turn := firstHeadTurn head slots target emit random
      let births := arr (field movement "births")
      let initialized := arr (field row "encounter")
      check (label ++ " hand count") turn.hands.size births.size
      for (hand, i) in turn.hands.zipIdx do
        birthCheck (label ++ " hand " ++ toString i) hand births[i]!
        partCheck (label ++ " initialized hand " ++ toString i) hand.part initialized[i]!
      partCheck (label ++ " head after first turn") turn.head after
      check (label ++ " head effect RNG sites") effectSources (Array.replicate 18 "Dust.NewDust")
      head := turn.head
      hands := turn.hands
      slots := turn.slots
      random := turn.random
    else
      let some hand := hands.find? (fun spawn => spawn.part.slot == index)
        | throw (IO.userError (label ++ " unexpected hand turn"))
      partCheck (label ++ " hand before first turn") hand.part (field row "before")
      partCheck (label ++ " hand after first turn") (firstHandTurn hand.part head target) after
      check (label ++ " hand effect RNG sites") effectSources #[]
    let count ← phaseCheck (label ++ " NPC slot " ++ toString index) beforeRng random movement
    sampleTotal := sampleTotal + count
  check (label ++ " NPC turns") visited.size stage.size
  IO.println s!"{label}: head {spawn.part.slot}, hands {hands.map (·.part.slot)}, NPC turns {visited}, {sampleTotal} samples"
  return (1 + hands.size, visited.size, sampleTotal)

def main (args : List String) : IO Unit := do
  let some path := args.head? | throw (IO.userError "Pass native.json")
  let json ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let scenarios := arr (field json "scenarios")
  check "scenario count" scenarios.size 10
  let language := field json "localization"
  check "stock Curse label" (talkText language "LegacyInterface.50") "Curse"
  let mut births := 0
  let mut turns := 0
  let mut samples := 0
  for scenario in scenarios do
    let (b, t, s) ← replay language scenario
    births := births + b
    turns := turns + t
    samples := samples + s
  IO.println s!"PASS {scenarios.size} interaction scenarios, {births} NPC allocations, {turns} NPC turns, {samples} raw samples"
