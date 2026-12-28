import Lean4Terria.OriginalPlayerArmorDraw

/-! Replay of an ImmuneProbe corpus (shipped Mono, real `Player.GetImmuneAlpha` / `GetImmuneAlphaPure`) against the
released public `immuneAlpha` / `immuneAlphaPure`, including alphaReduction (shadow) > 0 (Root review item 3).
Usage: `ReplayImmune CORPUS [MAX_FAILURE_LINES]`. -/

open Lean4Terria.OriginalPlayerArmorDraw

def hexNat (s : String) : Nat :=
  s.foldl (fun acc c =>
    let d := if c.isDigit then c.toNat - '0'.toNat else if 'A' ≤ c ∧ c ≤ 'F' then c.toNat - 'A'.toNat + 10
      else c.toNat - 'a'.toNat + 10
    acc * 16 + d) 0
def f32h (s : String) : Float32 := Float32.ofBits (hexNat s).toUInt32
def showC : M Color → String
  | .ok c => s!"{c.r} {c.g} {c.b} {c.a}"
  | .error _ => "OOS"

def main (args : List String) : IO UInt32 := do
  let lines ← IO.FS.lines args.head!
  let maxShow := (args.getD 1 "20").toNat!
  let mut n := 0
  let mut fails := 0
  let mut oos := 0
  let mut shadowPos := 0
  let mut shadowPosNonTrivial := 0
  for line in lines do
    unless line.startsWith "I " do continue
    let parts := (line.splitOn " | ").toArray
    let ws := ((parts[0]!.splitOn " ").filter (· ≠ "")).toArray
    let ia := (ws[2]!.toInt?.getD 0).toInt32
    let shim := f32h ws[3]!
    let shadow := f32h ws[4]!
    let col : Color := ⟨ws[5]!.toNat!.toUInt8, ws[6]!.toNat!.toUInt8, ws[7]!.toNat!.toUInt8, ws[8]!.toNat!.toUInt8⟩
    let p : Player := { (default : Player) with immuneAlpha := ia, shimmerTransparency := shim }
    let a := immuneAlpha p col shadow
    let pu := immuneAlphaPure p col shadow
    n := n + 1
    if a matches .error _ then oos := oos + 1
    if pu matches .error _ then oos := oos + 1
    if shadow > 0 then
      shadowPos := shadowPos + 1
      if parts[2]! != "0 0 0 0" then shadowPosNonTrivial := shadowPosNonTrivial + 1
    if showC a != parts[1]! || showC pu != parts[2]! then
      fails := fails + 1
      if fails ≤ maxShow then
        IO.println s!"FAIL {parts[0]!}: alpha lean {showC a} native {parts[1]!}; pure lean {showC pu} native {parts[2]!}"
  IO.println s!"cases {n}, shadow>0 {shadowPos} (pure result non-zero {shadowPosNonTrivial}), out-of-scope results {oos}"
  IO.println s!"TOTAL failures {fails}"
  return if fails == 0 && oos == 0 then 0 else 1
