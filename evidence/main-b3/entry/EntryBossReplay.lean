import Lean.Data.Json
import Lean4Terria.OriginalSession

/-! main-b3: the Eye of Cthulhu leaf's `summon` corpus at the PRODUCTION entry. Each record becomes a
Suspicious Looking Eye (item 43, stack 2) in inventory slot 0 of a session started from a real world (`start`, no
forest), `itemRandom` seeded with the record's seed, `releaseUseItem` true; frame 1 presses (`State.step held`),
then 50 released frames run the whole use. Compared with the native record for the day / present (gate) cases:
`canUse` (lastItemUseAttemptSuccess after the press), `itemTime` (largest item time of the use), `spawnEye`, the
the use drawing nothing from the UpdatePlayers stream beyond the same frames with an empty hand (native: the stream
stays at the seed; Player.Update's own draws and the shared ItemCheck Next(3) exist at the entry), no Eye placed, no chat, nothing consumed.
Night records run the B3 night wiring (A's placeEyeOfCthulhu) on the REAL world's terrain, which is not the probe's
1000×600 arena: reported as a sanity run only (Eye placed, chat, itemTime 45, one item consumed), not as a native match.
Usage: `EntryBossReplay WORLD.wld CORPUS.ndjson`. -/
open Lean (Json)
open Lean4Terria

def jnum (j : Json) (k : String) : Int := ((j.getObjValD k).getInt?).toOption.getD 0
def jbool (j : Json) (k : String) : Bool := ((j.getObjValD k).getBool?).toOption.getD false
def jstr (j : Json) (k : String) : String := ((j.getObjValD k).getStr?).toOption.getD ""
def b01 (x : Bool) : String := if x then "1" else "0"
def rngLine (r : UnifiedRandom) : String :=
  let (t, i) := r.state
  s!"rng {i} " ++ ",".intercalate (t.toList.map fun x => toString x.toInt)

def main (args : List String) : IO UInt32 := do
  let archive ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile args[0]!)).mapError IO.userError)
  let base ← IO.ofExcept ((OriginalSession.start archive.terrain .declared).mapError IO.userError)
  let mut fails := 0
  let mut compared := 0
  let mut sanity := 0
  for line in (← IO.FS.lines args[1]!) do
    if line.all Char.isWhitespace then continue
    let rec_ ← IO.ofExcept (Json.parse line)
    let input := rec_.getObjValD "in"
    if jstr input "kind" != "summon" then continue
    let name := jstr input "name"
    let day := jbool input "day"
    let present := jbool input "present"
    let native := ((rec_.getObjValD "out").getObjValD "trace").getArr?.toOption.getD #[] |>.map fun j => j.getStr?.toOption.getD ""
    let header := { base.terrain.header with dayTime := day }
    let mut st : OriginalSession.State := { base with
      terrain := { base.terrain with header }
      inventory := base.inventory.set! 0 (some { item := 43, count := 2 })
      itemRandom := UnifiedRandom.seed (jnum input "seed")
      combat := { base.combat with use := { base.combat.use with releaseUseItem := true } } }
    if present then
      let body := st.player.body
      let pv : OriginalEyeOfCthulhu.PlayerView := { index := 0, position := body.position }
      let actors := st.combat.actors
      let view : OriginalEyeOfCthulhu.SlotView := { inUse := fun i => (actors[i]?.map (·.active)).getD false }
      let env : OriginalEyeOfCthulhu.Env :=
        { players := #[pv], isDay := day, slots := view, worldWidth := archive.terrain.header.width, worldHeight := archive.terrain.header.height }
      let (slot, a) := OriginalEyeOfCthulhu.newNPC env (body.position.x.toInt32.toInt + 300) (body.position.y.toInt32.toInt - 200) 4 0
      let some a := a | throw (IO.userError "present: no slot for the Eye")
      st := { st with combat := st.combat.placeEye { random := UnifiedRandom.seed 0, eye := some (slot, a) } }
    let eyesBefore := (st.combat.actors.filter fun a => a.active && a.typeId == 4).size
    let chatsBefore := st.combat.bossChats.size
    let cell : OriginalMining.Cell := { x := (st.player.body.position.x / 16).toUInt64.toNat, y := (st.player.body.position.y / 16).toUInt64.toNat }
    let mut maxTime := 0
    let mut canUse := false
    let mut boundary : Option String := none
    let mut extraDraws : Int := 0
    for f in [0:51] do
      let emptyHand : OriginalSession.State := { st with inventory := st.inventory.set! 0 none }
      let empty := emptyHand.step {} 0 (f == 0) (some cell)
      let next := st.step {} 0 (f == 0) (some cell)
      extraDraws := extraDraws + ((next.itemRandom.state.2 - st.itemRandom.state.2) - (empty.itemRandom.state.2 - st.itemRandom.state.2))
      st := next
      if let some (_, why) := st.combat.npcBoundary then boundary := some why; break
      if f == 0 then canUse := st.lastItemUseAttemptSuccess
      maxTime := max maxTime st.itemUse.itemTime
    let eyesAfter := (st.combat.actors.filter fun a => a.active && a.typeId == 4).size
    let left := ((st.inventory[0]?.join).map (·.count)).getD 0
    let spawnEye := true   -- no forest/time caller in this session: placeEyeOfCthulhu leaves nothing to clear
    let summary := s!"summon canUse {b01 canUse} itemTime {maxTime} spawnEye {b01 spawnEye}"
    if let some why := boundary then
      IO.println s!"BOUNDARY {name}: {why}"; fails := fails + 1; continue
    if day || present then
      compared := compared + 1
      let mut diffs : Array String := #[]
      if summary != native.getD 0 "" then diffs := diffs.push s!"lean {summary} native {native.getD 0 ""}"
      -- native: the branch drew nothing (stream at the seed); at the entry the use may add no draw beyond an empty hand
      if native.getD 1 "" != rngLine (UnifiedRandom.seed (jnum input "seed")) then diffs := diffs.push "native stream moved"
      if extraDraws != 0 then diffs := diffs.push s!"the use drew {extraDraws} beyond an empty hand"
      if eyesAfter != eyesBefore || st.combat.bossChats.size != chatsBefore then diffs := diffs.push "an Eye / chat was added"
      if left != 2 then diffs := diffs.push s!"stack {left} (consumed)"
      if diffs.isEmpty then IO.println s!"PASS {name}: {summary}, stream unchanged, stack 2"
      else fails := fails + 1; IO.println s!"FAIL {name}: {"; ".intercalate diffs.toList}"
    else
      sanity := sanity + 1
      IO.println s!"SANITY {name} (real world, not the probe arena): {summary}, Eyes {eyesBefore}→{eyesAfter}, chats +{st.combat.bossChats.size - chatsBefore}, stack 2→{left}, pendingStyleSamples {st.pendingStyleSamples}"
  IO.println s!"compared {compared} (day/gate), sanity {sanity} (night), failures {fails}"
  return if fails == 0 then 0 else 1
