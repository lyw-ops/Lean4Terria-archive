import Lean.Data.Json
import Lean4Terria.OriginalSession

open Lean Lean4Terria OriginalCollision OriginalItems

private def jn (j : Json) : Int := match j.getInt? with | .ok n => n | .error _ => match j.getBool? with | .ok true => 1 | _ => 0
private def jb (j : Json) : Bool := jn j != 0
private def arr (j : Json) : Array Json := (j.getArr?).toOption.getD #[]
private def get (j : Json) (k : String) : Json := j.getObjValD k
private def f32 (j : Json) : Float32 := Float32.ofBits (jn j).toNat.toUInt32
private def vec (j : Json) : Vector := ⟨f32 (arr j)[0]!, f32 (arr j)[1]!⟩
private def bits (v : Float32) : Nat := v.toBits.toNat

private def stackAt (row : Array Json) (i : Nat) : Option Stack :=
  let t := jn row[i]!
  let n := jn row[i+1]!
  let fav := row.size > i + 3 && jb row[i+3]!
  if t > 0 && n > 0 then
    some { item := t.toNat.toUInt16, count := n.toNat, prefixId := (jn row[i+2]!).toNat.toUInt8, favorite := fav }
  else none

private def inventoryOf (j : Json) : Inventory := Id.run do
  let mut inv : Inventory := Array.replicate 58 none
  for r in arr j do
    let row := arr r
    inv := inv.set! (jn row[0]!).toNat (stackAt row 1)
  return inv

private def invRows (inv : Inventory) : Array (Nat × Nat × Nat × Nat × Bool) := Id.run do
  let mut out := #[]
  for i in [0:min 58 inv.size] do
    if let some s := inv[i]! then out := out.push (i, s.item.toNat, s.count, s.prefixId.toNat, s.favorite)
  return out

private def expRows (j : Json) : Array (Nat × Nat × Nat × Nat × Bool) :=
  (arr j).map fun r => let row := arr r
    ((jn row[0]!).toNat, (jn row[1]!).toNat, (jn row[2]!).toNat, (jn row[3]!).toNat, jb row[4]!)

private def posBits (p : Vector) : Nat × Nat := (bits p.x, bits p.y)

private def asNat (j : Json) (key : String) : Nat := (jn (get j key)).toNat

private def initialState (terrain : OriginalWorld.Terrain) (s : Json) : OriginalSession.State :=
  let actor := get s "player"
  let position := vec (get actor "position")
  let velocity := vec (get actor "velocity")
  let body : OriginalPlayerCollision.Body :=
    { position, velocity, width := asNat actor "width", height := asNat actor "height",
      fallStart := tileIndex position.y }
  let state : OriginalSession.State := {
    terrain
    player := { body, direction := jn (get actor "direction") }
    mouseItem := stackAt (arr (get s "mouse")) 0
    throwRelease := jb (get actor "releaseThrow")
    throwNoThrow := asNat actor "noThrow"
    throwCursorSelected := asNat s "selected" == 58 }
  state.setCarriedItems (inventoryOf (get s "inventory"))

private def spawnData (item : Drop) : Array Nat :=
  let position := posBits item.position
  let velocity := posBits item.velocity
  #[item.stack.item.toNat, item.stack.count, item.stack.prefixId.toNat, position.1, position.2,
    velocity.1, velocity.2, item.age, item.delays.grabDelay, item.delays.enemyGrabDelay,
    if item.delays.grabDelayAllPlayers then 1 else 0]

private def nativeData (item : Json) : Array Nat :=
  let position := arr (get item "position")
  let velocity := arr (get item "velocity")
  #[asNat item "type", asNat item "stack", asNat item "prefix", (jn position[0]!).toNat,
    (jn position[1]!).toNat, (jn velocity[0]!).toNat, (jn velocity[1]!).toNat,
    asNat item "timeSinceItemSpawned", asNat item "grabDelayTime", asNat item "enemyGrabDelayTime",
    if asNat item "grabDelayPlayer" == 255 then 1 else 0]

private def hotbarFor (buttons : Array String) (old : Nat) : Nat := Id.run do
  for slot in [:10] do
    if buttons.contains s!"Hotbar{slot + 1}" then return slot
  return old

private def initialWorld (state : OriginalSession.State) (row : Json) : OriginalSession.State := Id.run do
  let mut items : WorldItems := #[]
  for item in arr row do
    if !jb (get item "active") then continue
    let slot := asNat item "slot"
    let d : Drop := {
      stack := { item := (asNat item "type").toUInt16, count := asNat item "stack",
                 prefixId := (asNat item "prefix").toUInt8 }
      position := vec (get item "position")
      velocity := vec (get item "velocity")
      liquid := { wet := jb (get item "wet") }
      age := asNat item "timeSinceItemSpawned"
      delays := {
        grabDelay := asNat item "grabDelayTime"
        enemyGrabDelay := asNat item "enemyGrabDelayTime"
        grabDelayAllPlayers := asNat item "grabDelayPlayer" == 255 } }
    if items.size ≤ slot then items := items ++ Array.replicate (slot + 1 - items.size) none
    items := items.set! slot (some d)
  return { state with worldItems := items }

private def replay (terrain : OriginalWorld.Terrain) (path : String) : IO (Nat × Nat) := do
  let root ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let scenario := get root "scenario"
  let ctl := arr (get scenario "frames")
  let frames := arr (get root "frames")
  if (get root "worldBefore").getArr?.isOk || !(arr (get scenario "liquids")).isEmpty ||
      !(arr (get scenario "tiles")).isEmpty || ctl.any (fun c => jb (get c "direct")) then
    return (0, 0)
  let init := get root "initial"
  let mut sim := initialWorld (initialState terrain init) (get init "items")
  let mut hotbar := min 9 (asNat init "selected")
  let mut buffered : Option Nat := none
  let mut ok := 0
  let mut firstGrab : Option Nat := none
  for ((cmd, native), index) in (ctl.zip frames).toList.zipIdx do
    let buttons := (arr (get cmd "keys")).map (·.getStr?.toOption.getD "")
    let controls : OriginalItemThrow.Controls := {
      controlThrow := buttons.contains "throw" && !jb (get cmd "chat")
      playerInventory := jb (get cmd "inventory")
      drawingPlayerChat := jb (get cmd "chat")
      mouseRight := jb (get cmd "mouseRight")
      mouseRightRelease := jb (get cmd "mouseRightRelease")
      mouseInterface := jb (get cmd "mouseInterface") }
    let previous := hotbar
    if !jb (get cmd "chat") then
      let requested := hotbarFor buttons (buffered.getD hotbar)
      buffered := if requested == hotbar then none else some requested
    if sim.itemUse.itemAnimation == 0 && sim.itemUse.itemTime == 0 then
      hotbar := buffered.getD hotbar
    if !((get cmd "seed").isNull) then
      let rng := UnifiedRandom.seed (jn (get cmd "seed"))
      sim := { sim with itemRandom := rng.nextInt.2.nextInt.2 }
    let prevItem := sim.worldItems[0]?.join
    let movement : OriginalPlayerMovement.Controls := {
      left := buttons.contains "left"
      right := buttons.contains "right"
      jump := buttons.contains "jump" }
    sim := sim.step movement hotbar false none false none (some ⟨controls, previous⟩)
    if sim.throwStarted then hotbar := previous
    buffered := buffered.filter (· != hotbar)
    let act := get native "player"
    let mut issues : Array String := #[]
    if invRows sim.carriedItems != expRows ((.arr <| (arr (get native "inventory")).filter
        (fun row => jn (arr row)[0]! < 58)) : Json) then issues := issues.push "inventory"
    if sim.mouseItem != stackAt (arr (get native "mouse")) 0 then issues := issues.push "cursor"
    if (if sim.throwCursorSelected then 58 else hotbar) != asNat native "selected" then
      issues := issues.push s!"selection {if sim.throwCursorSelected then 58 else hotbar}/{asNat native "selected"}"
    if sim.throwRelease != jb (get act "releaseThrow") then issues := issues.push "throw edge"
    if sim.throwNoThrow != asNat act "noThrow" then issues := issues.push "noThrow"
    if sim.itemUse.itemAnimation != asNat act "itemAnimation" || sim.throwAnimation != jb (get act "JustDroppedAnItem") then
      issues := issues.push s!"animation {sim.itemUse.itemAnimation}/{asNat act "itemAnimation"}"
    for item in arr (get native "afterItems") do
      let slot := asNat item "slot"
      let expected := if jb (get item "active") then some (nativeData item) else none
      let observed := (sim.worldItems[slot]?.join).map spawnData
      if observed != expected then
        issues := issues.push s!"slot {slot}: {observed} / {expected}"
    if prevItem.isSome && sim.collected && firstGrab.isNone then firstGrab := some (index + 1)
    if issues.isEmpty then ok := ok + 1
    else if index < 4 || ok > index - 3 then
      IO.println s!"mismatch {path} frame {index+1}: {issues}"
  IO.println s!"{(get scenario "name").getStr?.toOption.getD "?"}: {ok}/{frames.size} frames, first pickup {firstGrab}"
  return (ok, frames.size)

def main (args : List String) : IO UInt32 := do
  let source :: files := args | throw (IO.userError "Expected a world followed by the original throw traces")
  let terrain ← IO.ofExcept (OriginalWorld.decode (← IO.FS.readBinFile source))
  let mut ok := 0
  let mut total := 0
  for path in files do
    let (n, count) ← replay terrain path
    ok := ok + n
    total := total + count
  IO.println s!"Session {ok}/{total} frames match"
  return if ok == total then 0 else 1
