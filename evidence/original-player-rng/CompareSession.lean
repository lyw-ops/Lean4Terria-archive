import Lean.Data.Json
import Lean4Terria.OriginalSession
import Lean4Terria.OriginalPlayerRandom

set_option linter.unusedVariables false

open Lean Lean4Terria
open OriginalCollision (Vector single)
open OriginalWorld (Header Tile TileRun Terrain)

private def field (j : Json) (key : String) : Json := j.getObjValD key
private def num (j : Json) : Int := j.getInt?.toOption.getD 0
private def dec (j : Json) : Float := match j with
  | .num n => n.toFloat
  | _ => 0
private def str (j : Json) : String := j.getStr?.toOption.getD ""
private def arr (j : Json) : Array Json := j.getArr?.toOption.getD #[]
private def jbool (j : Json) : Bool := j.getBool?.toOption.getD false
private def point (j : Json) : Int × Int :=
  ((dec (arr j)[0]!).toInt64.toInt, (dec (arr j)[1]!).toInt64.toInt)

private def bits (j : Json) : UInt32 :=
  ((str j).toList.drop 2).foldl (fun acc c =>
    16 * acc + (if c.isDigit then c.toNat - 48 else c.toNat - 87).toUInt32) 0

private def vecBits (j : Json) : UInt32 × UInt32 := (bits (arr j)[0]!, bits (arr j)[1]!)
private def vec (v : Vector) : UInt32 × UInt32 := (v.x.toBits, v.y.toBits)

private def arena (j : Json) : Terrain :=
  let hasWall := str (field j "variant") == "wall"
  let header : Header :=
    { name := "combat fixture", seed := toString (num (field j "seed")), generatorVersion := 0
      id := 0, width := 4200, height := 1200, gameMode := 0, spawnX := 2057, spawnY := 296
      surface := dec (field j "surface"), rockLayer := dec (field j "rockLayer")
      sectionOffsets := #[], dayTime := jbool (field j "dayTime") }
  let air : Tile := {}
  let dirt : Tile := { id := some 0 }
  let stone : Tile := { id := some 1 }
  let floor : Array TileRun := #[{endY := 296, tile := air}, {endY := 298, tile := dirt}, {endY := 1200, tile := air}]
  let wall : Array TileRun := #[{endY := 289, tile := air}, {endY := 296, tile := stone},
    {endY := 298, tile := dirt}, {endY := 1200, tile := air}]
  { header, columns := (Array.range 4200).map fun x => if hasWall && x == 2059 then wall else floor }

private def advance (r : UnifiedRandom) (n : Nat) : UnifiedRandom :=
  (List.range n).foldl (fun g _ => g.nextInt.2) r

private def check [BEq α] [Repr α] (path : String) (index : Nat) (label : String) (actual expected : α) :
    IO Unit := do
  unless actual == expected do
    throw (IO.userError s!"{path} frame {index}: {label} Lean {repr actual} original {repr expected}")

private def replay (path : String) (includeRolls : Bool) : IO Nat := do
  let test ← IO.ofExcept <| Json.parse (← IO.FS.readFile path)
  let name := str (field test "name")
  let (x, y) := point (field test "slime")
  let (px, py) := point (field test "position")
  let terrain := arena test
  let id := (num (field test "weapon")).toNat.toUInt16
  let variant := str (field test "variant")
  let contact := variant == "contact" || variant == "contact_death"
  let game ← IO.ofExcept (OriginalSession.start terrain)
  let mut game := { game.addGreenSlime x y with
    player := { body := { position := ⟨single px, single py⟩, velocity := ⟨0, 0⟩, fallStart := py / 16 } }
    inventory := (Array.replicate 50 none).set! 0 (some <| OriginalItems.Stack.ofItem id) }
  if contact then
    game := { game with health := { game.health with
      immune := false, immuneTime := 0, immuneNoBlink := false
      statLife := if variant == "contact_death" then 4 else 100 } }
  else
    let actors := game.combat.actors.modify 0 fun actor =>
      match actor with
      | .greenSlime slime =>
        .greenSlime { slime with
          damage := 0, defDamage := 0
          knockBackResist := if variant.startsWith "still" then 0 else slime.knockBackResist
          ai1 := if variant == "still_heart" then 58 else if variant == "still_money" then 71 else 0 }
      | other => other
    let health := if variant == "still_heart" then { game.health with statLife := 70 } else game.health
    game := { game with combat := { game.combat with actors }, health }
  let ticks := arr (field test "ticks")
  for idx in [:ticks.size] do
    let t := ticks[idx]!
    let player := field t "P"
    let npc := field t "N"
    let last := field t "J"
    let keys := (arr (field t "keys")).map str
    let (mx, my) := point (field t "mouse_px")
    let tryCheck {α : Type} [BEq α] [Repr α] := @check α _ _ name (idx + 1)
    let grid := OriginalCollision.Grid.ofTerrain game.terrain OriginalTileRules.collision
    let itemRandom := if !includeRolls then game.itemRandom else
      let random := if idx == 0 then OriginalPlayerRandom.initialManaHeatVisuals game.itemRandom
        else game.itemRandom
      let random := OriginalPlayerRandom.crackedBrickCheck grid game.player.body false random
      let random := OriginalPlayerRandom.dirtFloorDustWithoutAllocation false random
      OriginalPlayerRandom.otherItemRevolverDecay random
    let previousLife := game.combat.slimes[0]!.life
    game := { game with itemRandom }.step
      { left := keys.contains "Left", right := keys.contains "Right", jump := keys.contains "Jump" }
      0 (keys.contains "MouseLeft") none false (some (single mx, single my))
    let life := game.combat.slimes[0]!.life
    let nativeLife := num (field last "npc.life")
    if includeRolls && life != nativeLife then
      throw (IO.userError s!"{name} frame {idx+1}: Lean NPC health {life}, native {nativeLife}")
    if life != previousLife || idx + 1 == 45 || idx + 1 == 64 then
      IO.println s!"phase rolls={includeRolls}, frame {idx+1}: Lean health {life}, native health {nativeLife}"
  return ticks.size


def main (args : List String) : IO Unit := do
  let path :: _ := args | throw (IO.userError "Expected the session capture.")
  for includeRolls in [false, true] do
    discard <| replay path includeRolls
