import Lean.Data.Json
import Lean4Terria.OriginalSession

open Lean Lean4Terria
open OriginalWorld (Header Tile TileRun Terrain)

private def number (j : Json) (key : String) : Int := (j.getObjValD key).getInt?.toOption.getD 0
private def array (j : Json) (key : String) : Array Json := (j.getObjValD key).getArr?.toOption.getD #[]
private def bits (j : Json) : UInt32 :=
  ((j.getStr?.toOption.getD "").toList.drop 2).foldl
    (fun n c => n * 16 + (if c.isDigit then c.toNat - 48 else c.toNat - 87).toUInt32) 0

private def terrain (id : UInt16) : Terrain :=
  let header : Header :=
    { name := "player random fixture", seed := "42", generatorVersion := 0, id := 0
      width := 4200, height := 1200, gameMode := 0, spawnX := 2057, spawnY := 296
      surface := 300, rockLayer := 400, sectionOffsets := #[] }
  let floor : Tile := { id := some id }
  let runs : Array TileRun := #[⟨296, {}⟩, ⟨298, floor⟩, ⟨1200, {}⟩]
  { header, columns := Array.replicate 4200 runs }

private def check (path : String) : IO Unit := do
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let frames := array data "ticks"
  let stone := path.endsWith "-floor-1.json"
  let start ← IO.ofExcept (OriginalSession.start (terrain (if stone then 1 else 0)))
  let mut game := { start with
    initialManaHeatPending := !path.endsWith "-mana-1.json"
    player := { body := { position := ⟨32912, 4694⟩, velocity := ⟨0, 0⟩, fallStart := 293 } }
    inventory := (Array.replicate 50 none).set! 0 (some (.ofItem 24)) }
  let mut nativeRng := UnifiedRandom.seed 42
  for i in [:frames.size] do
    let f := frames[i]!
    let keys := (array f "keys").map (·.getStr?.toOption.getD "")
    game := game.step { jump := keys.contains "Jump" } 0 false none
    let p := f.getObjValD "P"
    let velocity := array p "pl.velocity"
    let body := game.player.body
    unless body.velocity.x.toBits == bits velocity[0]! && body.velocity.y.toBits == bits velocity[1]! do
      throw (IO.userError s!"{path} frame {i+1}: velocity mismatch")
    for _ in [:(number p "rng_draws").toNat] do
      nativeRng := nativeRng.nextInt.2
    unless game.itemRandom.nextInt.1 == nativeRng.nextInt.1 do
      throw (IO.userError s!"{path} frame {i+1}: player stream mismatch")
  IO.println s!"{path}: {frames.size} production floor frames"

def main (paths : List String) : IO Unit := do
  for path in paths do check path
