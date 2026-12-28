import Lean.Data.Json
import Lean4Terria.OriginalPlayerRandom
import Lean4Terria.OriginalStarterMelee
import Lean4Terria.OriginalCombat.Loot

open Lean Lean4Terria
open OriginalPlayerRandom
open OriginalCollision (Grid Vector)
open OriginalPlayerCollision (Body)

private def field (j : Json) (key : String) := j.getObjValD key
private def int (j : Json) := j.getInt?.toOption.getD 0
private def values (j : Json) := j.getArr?.toOption.getD #[]
private def floatBits (j : Json) : Float32 :=
  Float32.ofBits <| ((j.getStr?.toOption.getD "").toList.drop 2).foldl
    (fun n c => n * 16 + (if c.isDigit then c.toNat - 48 else c.toNat - 87).toUInt32) 0
private def vector (j : Json) : Vector := ⟨floatBits (values j)[0]!, floatBits (values j)[1]!⟩

private def nextSamples (random : UnifiedRandom) : Array Int := Id.run do
  let mut random := random
  let mut values := #[]
  for _ in [:55] do
    let (sample, next) := random.nextInt
    values := values.push sample
    random := next
  return values

private def samplesFromTable (table : Array Int) (last : Nat) : Array Int := Id.run do
  let mut table := table
  let mut values := #[]
  for i in [:55] do
    let x := (last + i) % 55 + 1
    let y := (x + 20) % 55 + 1
    let sample := table[x]! - table[y]!
    let sample := if sample == 2147483647 then sample - 1
      else if sample < 0 then sample + 2147483647 else sample
    table := table.set! x sample
    values := values.push sample
  return values

private def replay (path : String) : IO Unit := do
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let head := field data "head"
  let frames := values (field data "ticks")
  let neutralMana := (path.splitOn "-mana-1").length > 1
  let stone := (path.splitOn "-floor-1").length > 1
  let battle := path.endsWith "wooden_sword.json"
  let grid : Grid := ⟨4200, 1200, fun _ _ => {}, fun _ => {}⟩
  let mut random := UnifiedRandom.seed (int (field head "seed"))
  let mut playerDraws : Nat := 0
  let mut previousY : Float32 := 0
  let mut life := 14
  let mut previousLife := life
  for i in [:frames.size] do
    let frame := frames[i]!
    let p := field frame "P"
    let frameNumber := i + 1
    let position := vector (field p "pl.position")
    let velocity := vector (field p "pl.velocity")
    let body : Body := { position, velocity }
    if i == 0 && !neutralMana then
      random := initialManaHeatVisuals random
    random := crackedBrickCheck grid body false random
    if !stone && velocity.y == 0 then
      -- This fixture supplies ordinary positive gravity and no other Y force on landing.
      let beforeCollisionY := previousY + body.gravity
      random := dirtFloorDustWithoutAllocation (beforeCollisionY.abs > body.gravity) random
    random := otherItemRevolverDecay random
    previousY := velocity.y
    if battle then
      let nativeLife := int (field p "npc.life")
      if nativeLife < previousLife then
        let npc : OriginalStarterMelee.Npc :=
          { position := vector (field p "npc.position"), width := 21, height := 17
            life, lifeMax := 14, defense := 0, knockBackResist := 0 }
        let (crit, next) := random.next 1 101
        let (variance, _) := next.next (-15) 16
        let strike := OriginalStarterMelee.rollAndStrike npc 7 4 5 1 0 random
        life := strike.npc.life
        random := strike.random
        unless life == nativeLife do
          throw (IO.userError s!"frame {frameNumber}: NPC life {life}, native {nativeLife}")
        if strike.died then
          let slime : OriginalGreenSlime.Slime := { position := npc.position, ai1 := -1, damage := 0 }
          let loot := OriginalCombat.Loot.roll {} slime random
          random := loot.random
        IO.println s!"frame {frameNumber}: crit roll {crit}, damage variance {variance}, damage {strike.damage}, life {life}"
      previousLife := nativeLife
    playerDraws := playerDraws + (int (field p "rng_draws")).toNat
    let native := samplesFromTable ((values (field frame "rng_P")).map int) playerDraws
    unless nextSamples random == native do
      throw (IO.userError s!"{path} frame {frameNumber}: player random state differs")
  IO.println s!"{path}: {frames.size} frames, {playerDraws} draws"

def main (args : List String) : IO Unit := do
  for path in args do replay path
  let random := UnifiedRandom.seed 42
  let (crit, next) := random.next 1 101
  let (variance, _) := next.next (-15) 16
  IO.println s!"First hit without the player draws: crit roll {crit}, damage variance {variance}"
