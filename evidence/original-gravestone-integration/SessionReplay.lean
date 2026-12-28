import Lean.Data.Json
import Lean4Terria.OriginalSession

open Lean Lean4Terria
open OriginalWorld (Terrain Header Tile TileRun)
open OriginalCollision (Vector single tileIndex)

private def field (j : Json) (key : String) : Json := j.getObjValD key
private def int (j : Json) : Int := j.getInt?.toOption.getD 0
private def str (j : Json) : String := j.getStr?.toOption.getD ""
private def arr (j : Json) : Array Json := j.getArr?.toOption.getD #[]
private def jsonBool (j : Json) : Bool := j.getBool?.toOption.getD false
private def bits (j : Json) : UInt32 :=
  ((str j).toList.drop 2).foldl (fun n c =>
    n * 16 + (if c.isDigit then c.toNat - 48 else c.toNat - 87).toUInt32) 0
private def vector (j : Json) : Vector :=
  ⟨Float32.ofBits (bits (arr j)[0]!), Float32.ofBits (bits (arr j)[1]!)⟩
private def vecBits (v : Vector) : UInt32 × UInt32 := (v.x.toBits, v.y.toBits)

private def check [BEq α] [Repr α] (file label : String) (actual expected : α) : IO Unit :=
  unless actual == expected do
    throw (IO.userError s!"{file}: {label}: Lean {repr actual}, original {repr expected}")

private def nativeSamples (table : Array Int) (index : Nat) : Array Int := Id.run do
  let mut table := table
  let mut samples := #[]
  for i in [:55] do
    let x := (index + i) % 55 + 1
    let y := (x + 20) % 55 + 1
    let sample := table[x]! - table[y]!
    let sample := if sample == 2147483647 then sample - 1
      else if sample < 0 then sample + 2147483647 else sample
    table := table.set! x sample
    samples := samples.push sample
  return samples

private def samples (random : UnifiedRandom) : Array Int := Id.run do
  let mut stream := random
  let mut values := #[]
  for _ in [:55] do
    let (value, next) := stream.nextInt
    stream := next
    values := values.push value
  return values

private def arena (layout : String) (seed : Int) : Terrain :=
  let header : Header :=
    { name := "Death Probe World", seed := toString seed, generatorVersion := 0, id := 0
      width := 4200, height := 1200, gameMode := 0, spawnX := 2057, spawnY := 296
      surface := 310, rockLayer := 400, sectionOffsets := #[] }
  let ground : Tile := { id := some 0 }
  let floor (top : Nat) : Array TileRun :=
    #[⟨top, {}⟩, ⟨298, ground⟩, ⟨1200, {}⟩]
  let wall := #[⟨278, {}⟩, ⟨296, { id := some 1 }⟩, ⟨298, ground⟩, ⟨1200, {}⟩]
  { header, columns := (Array.range header.width).map fun x =>
    if layout == "wall" && x == 2055 then wall
    else floor (if layout == "short-anchor" && x != 2057 then 297 else 296) }

private def replay (templates : Array String) (path : String) : IO Nat := do
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let c {α : Type} [BEq α] [Repr α] := @check α _ _ path
  let before := field data "before"
  let after := field data "after"
  let position := vector (field before "position")
  let layout := str (field data "layout")
  let spawnY := position.y.toInt32.toInt + 42
  let spawnX := position.x.toInt32.toInt + 10 + 12 * int (field data "npcSide")
  let start ← IO.ofExcept (OriginalSession.start (arena layout (int (field data "seed"))))
  let carried := (arr (field data "inputCoins")).foldl (fun slots coin =>
    let row := arr coin
    slots.set! (int row[0]!).toNat (some (.ofItem (int row[1]!).toNat.toUInt16 (int row[2]!).toNat)))
    ((Array.replicate 58 none : OriginalItems.Inventory).set! 0 (some (.ofItem 24)))
  let text ← IO.ofExcept <| match (str (field data "spawnText")).splitOn "\n" with
    | [_, date] => .ok date
    | _ => .error "Expected one line feed in the native inscription"
  let categorySize := (int (field data "deathTextCount")).toNat
  let templates := if categorySize == 0 then #[] else templates
  c "ordered English text category size" templates.size categorySize
  let mut state : OriginalSession.State := { (start.addGreenSlime spawnX spawnY).setCarriedItems carried with
    player := { body := { position, velocity := vector (field before "velocity"), fallStart := tileIndex position.y }
                direction := int (field before "direction") }
    health := { statLife := 4 }
    contactDeathDust := if jsonBool (field data "visible") then 100 else 0
    contactDeathText := { playerName := "Death Probe", date := text, templates } }
  let native := arr (field data "flight")
  let table := (arr (field data "afterRng")).map int
  let draws := (int (field data "draws")).toNat
  let grave := field data "projectile"
  for i in [:native.size] do
    state := state.step {} 0 false none
    if i == 0 then
      c "death counted" state.health.deathsPVE (int (field after "numberOfDeathsPVE"))
      c "player RNG after death" (samples state.itemRandom) (nativeSamples table draws)
      let some corpse := state.corpse | throw (IO.userError "Missing corpse")
      c "corpse head" (vecBits corpse.head) (vecBits (vector (field after "headVelocity")))
      c "corpse body" (vecBits corpse.body) (vecBits (vector (field after "bodyVelocity")))
      c "corpse legs" (vecBits corpse.legs) (vecBits (vector (field after "legVelocity")))
    let reference := native[i]!
    if jsonBool (field reference "active") then
      let some active := state.gravestones[0]? | throw (IO.userError s!"Missing projectile at {i+1}")
      c "projectile type" active.projectileType.toNat (int (field grave "type")).toNat
      c "projectile text" active.inscription (str (field data "spawnText"))
      c s!"flight {i+1} position" (vecBits active.position) (vecBits (vector (field reference "position")))
      c s!"flight {i+1} velocity" (vecBits active.velocity) (vecBits (vector (field reference "velocity")))
      c s!"flight {i+1} rotation" active.rotation.toBits (bits (field reference "rotation"))
      c s!"flight {i+1} lifetime" active.timeLeft (int (field reference "timeLeft")).toNat
    else
      c "projectile expired" state.gravestones.size 0
      let tiles := (arr (field data "tiles")).map fun row => (arr row).map int
      for tile in tiles do
        let actual := state.terrain.tile? tile[0]!.toNat tile[1]!.toNat
        c "gravestone tile" (actual.bind (·.id)) (some 85)
        c "gravestone frame" (actual.bind (·.frame)) (some (tile[2]!, tile[3]!))
      let origin := (arr (field data "signOrigin")).map int
      c "placement saved inscription" state.signs
        #[⟨str (field data "landedText"), origin[0]!, origin[1]!⟩]
      c "sign change recorded" state.signsChanged true
      IO.println s!"{path}: production placement after {i+1} ticks"
      return i + 1
  c "no sign during flight" state.signs.size 0
  IO.println s!"{path}: no placement after {native.size} ticks"
  return native.size

def main (args : List String) : IO Unit := do
  let templateFile :: fixtures := args | throw (IO.userError "Expected English templates and native flight fixtures")
  let values ← IO.ofExcept ((← IO.ofExcept (Json.parse (← IO.FS.readFile templateFile))).getArr?)
  let templates ← values.mapM (IO.ofExcept ∘ Json.getStr?)
  let mut frames := 0
  for fixture in fixtures do
    frames := frames + (← replay templates fixture)
  IO.println s!"{fixtures.length} death and gravestone cases, {frames} production ticks."
