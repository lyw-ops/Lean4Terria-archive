import Lean4Terria.OriginalItemIcon

/-!
Replay of the vanilla clock slices (`../cases/clocks-draw.txt`, `../cases/clocks-time.txt`, `clocks/clock_capture.py`:
Cecil copies of `Main.DoDraw` IL_139d..IL_13f8 and `Main.DoUpdate` IL_0066..IL_008c run in the game's Mono) against
`OriginalItemIcon`: the first values (`IconRuntime` defaults), 600 `drawTick` steps with `gamePaused` as recorded, and
`globalTimeOfTicks` for every recorded `TotalGameTime`.

usage: lean --run Clocks.lean casesdir
-/

open Lean4Terria.OriginalItemIcon

def nat (s : String) : Nat := s.toNat?.getD 0
def int (s : String) : Int := s.toInt?.getD 0

def main (args : List String) : IO UInt32 := do
  let [cases] := args | IO.eprintln "usage: Clocks.lean casesdir"; return 2
  let mut rt : IconRuntime := {}
  let mut n := 0
  let mut bad := 0
  let mut first : Array String := #[]
  for l in ← IO.FS.lines s!"{cases}/clocks-draw.txt" do
    match l.splitOn " " with
    | ["first", ess, dir, global, timerPaused] =>
      n := n + 1
      let got : List Int := [rt.essScale.toBits.toNat, rt.essDir, rt.globalTimeWrappedHourly.toBits.toNat]
      let want : List Int := [nat ess, int dir, nat global]
      if got != want || timerPaused != "0" then
        bad := bad + 1; first := first.push s!"first values {got} vs {want} (GlobalTimerPaused {timerPaused})"
    | ["e", k, paused, ess, dir] =>
      n := n + 1
      rt := rt.drawTick (paused == "1")
      if rt.essScale.toBits.toNat != nat ess || rt.essDir != int dir then
        bad := bad + 1
        if first.size < 5 then first := first.push s!"draw {k}: {rt.essScale.toBits} {rt.essDir} vs {ess} {dir}"
    | ["seed", ess0, dir0, ess, dir] =>
      -- a seeded state (essScale / essDir set directly), one step
      n := n + 1
      let r := ({ essScale := Float32.ofBits (nat ess0).toUInt32, essDir := int dir0 } : IconRuntime).drawTick false
      if r.essScale.toBits.toNat != nat ess || r.essDir != int dir then
        bad := bad + 1; first := first.push s!"seed {ess0} {dir0}: {r.essScale.toBits} {r.essDir} vs {ess} {dir}"
    | _ => pure ()
  IO.println s!"essScale / essDir (first values, DoDraw steps, seeded steps): {n - bad} / {n} identical"
  let mut tn := 0
  let mut tbad := 0
  let mut lastBits := 0
  for l in ← IO.FS.lines s!"{cases}/clocks-time.txt" do
    match l.splitOn " " with
    | ["t", ticks, bits] =>
      tn := tn + 1
      let got := (globalTimeOfTicks (nat ticks)).toBits.toNat
      lastBits := nat bits
      if got != nat bits then
        tbad := tbad + 1; first := first.push s!"ticks {ticks}: {got} vs {bits}"
    | ["timerPaused", _, bits] =>
      -- GlobalTimerPaused: the field keeps the previous value (the last recorded time above)
      tn := tn + 1
      if nat bits != lastBits then
        tbad := tbad + 1; first := first.push s!"GlobalTimerPaused: the field changed to {bits}"
    | _ => pure ()
  IO.println s!"GlobalTimeWrappedHourly (TotalGameTime ticks → float): {tn - tbad} / {tn} identical"
  -- LocalPlayer.miscCounter through the real Player.Update (alive, then dead): IconRuntime.playerTick per update
  let mut mrt : IconRuntime := {}
  let mut mn := 0
  let mut mbad := 0
  for l in ← IO.FS.lines s!"{cases}/clocks-misc.txt" do
    match l.splitOn " " with
    | ["start", misc] =>
      mn := mn + 1
      if int misc != mrt.miscCounter then mbad := mbad + 1; first := first.push s!"miscCounter start {misc}"
    | ["u", state, k, misc, _, _] =>
      mn := mn + 1
      mrt := mrt.playerTick
      if int misc != mrt.miscCounter then
        mbad := mbad + 1
        if first.size < 8 then first := first.push s!"miscCounter {state} update {k}: {mrt.miscCounter} vs {misc}"
    | _ => pure ()
  IO.println s!"miscCounter through Player.Update (alive 400, dead 400): {mn - mbad} / {mn} identical"
  for m in first do IO.println s!"  first difference: {m}"
  let ok := bad == 0 && tbad == 0 && mbad == 0
  IO.println s!"TOTAL {if ok then "identical" else "DIFFERENCES"}"
  return if ok then 0 else 1
