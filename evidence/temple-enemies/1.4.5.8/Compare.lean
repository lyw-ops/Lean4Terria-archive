import Lean4Terria.TempleEnemies
open Lean4Terria

def grid (mode : Nat) : World :=
  ⟨180, 320, ⟨(Array.range (180 * 320)).map fun i =>
    let x := i % 180
    let y := i / 180
    let wall := mode != 0 && ((x == 81 && y ≥ 82 && y < 94) || (95 ≤ x && x ≤ 99 && 91 ≤ y && y ≤ 93))
    let ledge := mode ≥ 2 && y == 93 && 71 ≤ x && x ≤ 75
    let platform := mode == 3 && y == 89 && 60 ≤ x && x ≤ 69
    (if platform then Tile.platform else if y ≥ 94 || wall || ledge then .lihzahrdBrick else .air).code⟩⟩

def actor (a : Array Int) : TempleEnemy :=
  let f (i : Nat) := Float32.ofBits (UInt32.ofInt a[i]!)
  let n (i : Nat) := a[i]!.toNat
  let b (i : Nat) := a[i]! != 0
  { id := 1, kind := (TempleEnemyKind.ofNpcId? (n 0)).getD default
    x := f 1, y := f 2, vx := f 3, vy := f 4, previousX := f 5, previousVx := f 6, previousVy := f 7
    health := n 8, direction := a[9]!, directionY := a[10]!, spriteDirection := a[11]!
    collideX := b 12, collideY := b 13, ai0 := n 14, ai1 := n 15, ai2 := a[16]!, ai3 := n 17
    frame := n 18, frameClock := Float.ofBits (UInt64.ofInt a[19]!), rotation := f 20
    timeLeft := n 21, wet := b 22, gfxOffsetY := f 23, stepSpeed := f 24, justHit := b 25 }

def sign32 (bits : UInt32) : Int := (Int32.ofUInt32 bits).toInt
def sign64 (bits : UInt64) : Int := (Int64.ofUInt64 bits).toInt
def fields (e : TempleEnemy) : Array Int :=
  #[e.kind.npcId, sign32 e.x.toBits, sign32 e.y.toBits, sign32 e.vx.toBits, sign32 e.vy.toBits,
    sign32 e.previousX.toBits, sign32 e.previousVx.toBits, sign32 e.previousVy.toBits, e.health,
    e.direction, e.directionY, e.spriteDirection, e.collideX.toNat, e.collideY.toNat, e.ai0, e.ai1, e.ai2, e.ai3,
    e.frame, sign64 e.frameClock.toBits, sign32 e.rotation.toBits, e.timeLeft, e.wet.toNat,
    sign32 e.gfxOffsetY.toBits, sign32 e.stepSpeed.toBits, e.justHit.toNat, 1]

def main (args : List String) : IO Unit := do
  let input ← IO.FS.readFile args[0]!
  let maps := (Array.range 4).map grid
  let mut totals := Array.replicate 3 0
  let mut failures := Array.replicate 3 0
  let mut differences := Array.replicate 27 0
  for line in (input.splitOn "\n").drop 1 do
    if line.isEmpty then continue
    let a := (line.splitOn ",").toArray.map (fun s => s.toInt?.getD 0)
    let world := maps[a[0]!.toNat]!
    let initial := actor (a.extract 6 33)
    let expected := a.extract 33 60
    let position (index : Nat) := ((Float32.ofBits (UInt32.ofInt a[index]!)) * 16).toInt32.toInt
    let player : Player := ⟨position 3, position 4, 0, 0, false⟩
    let result := (initial.advance world default default player (a[5]! != 0) false 44).1
    let actual := result.map fields |>.getD #[]
    let kind := if initial.kind == .lihzahrd then 0 else if initial.kind == .crawlingLihzahrd then 1 else 2
    totals := totals.modify kind (· + 1)
    let diff := (Array.range expected.size).filter fun i => expected[i]? != actual[i]?
    if !diff.isEmpty then
      failures := failures.modify kind (· + 1)
      for i in diff do differences := differences.modify i (· + 1)
      if failures[kind]! ≤ 8 then
        IO.println s!"case {a[0]!}/{a[1]!}/{a[2]!}, type {initial.kind.npcId}, diff {repr diff}. Exp {repr expected}\nActual {repr actual}"
  IO.println s!"Totals {repr totals}; cases with difference {repr failures}; differences by field {repr differences}"
