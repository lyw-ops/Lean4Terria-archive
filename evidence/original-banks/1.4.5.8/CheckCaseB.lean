import Lean4Terria.OriginalSession
open Lean4Terria

private def readCases (file : System.FilePath) : IO (List (List Int)) := do
  let lines := (← IO.FS.readFile file).splitOn "\n" |>.filter (!·.isEmpty)
  return lines.map fun line => (line.splitOn ",").filterMap (·.toInt?)

def main (args : List String) : IO Unit := do
  let world ← IO.ofExcept ((OriginalWorld.decode (← IO.FS.readBinFile ⟨args[0]!⟩)).mapError IO.userError)
  let directory : System.FilePath := ⟨args[1]!⟩
  let start ← IO.ofExcept ((OriginalSession.start world).mapError IO.userError)
  let start := { start with player.body.position := ⟨32880,4694⟩ }
  for kind in OriginalBanks.kinds do
    let rows ← readCases (directory / s!"placement-{kind.index}.csv")
    let placed ← readCases (directory / s!"tiles-{kind.index}.csv")
    let initial := Array.replicate 50 (none : Option OriginalItems.Stack)
    let inventory := initial.set! 0 (some (.ofItem kind.itemId))
    let inventory := if kind == .piggyBank then inventory.set! 1 (some (.ofItem 36)) else inventory
    let mut state := { start with inventory }
    let mut countStates := 0
    let mut countTimings := 0
    for row in rows do
      let [tick, slot, use, activate, walk, x, y, place, chest, cx, cy, animation, clock] := row
        | throw (IO.userError s!"Malformed row {row}")
      let target : Option OriginalMining.Cell :=
        if x < 0 || y < 0 then none else some ⟨x.toNat, y.toNat⟩
      if activate == 1 then
        if let some storage := target.bind state.storageAt then
          state := state.toggleStorage storage
      state := state.step {left := walk == 1} slot.toNat (use == 1) target
      let actual := match state.openStorage with
        | some (.bank b) => [-2 - Int.ofNat b.kind.index, Int.ofNat b.anchor.x, Int.ofNat b.anchor.y]
        | _ => [-1, 0, 0]
      let expected := if chest == -1 then [-1,0,0] else [chest, cx, cy]
      if actual != expected then
        throw (IO.userError s!"{kind.name} open state at native frame {tick}: {actual}, expected {expected}")
      countStates := countStates + 1
      if state.itemUse.itemAnimation == animation.toNat && state.itemUse.itemTime == clock.toNat then
        countTimings := countTimings + 1
      if place == 1 then
        for coords in placed do
          let [x,y,t,sx,sy] := coords | throw (IO.userError s!"Malformed tile {coords}")
          let cell := state.terrain.tile? x.toNat y.toNat
          if !cell.any (fun cell => cell.id == some t.toNat.toUInt16 && cell.frame == some (sx,sy)) then
            throw (IO.userError s!"{kind.name}: wrong tile at {x},{y} frame {tick}")
    IO.println s!"{kind.name}: {countStates}/{rows.length} storage states, {placed.length} placed frames, {countTimings}/{rows.length} item-use clocks"
