import Lean4Terria.OriginalLightingRuntime.Statics
/-! Replay of `StaticsProbe.cs` (real `DoUpdate_AnimateTileGlows`, `SceneState.UpdateShimmer`) against `Statics`. -/
open Lean4Terria.OriginalLightingRuntime.Statics

def toks (s : String) : List String := (s.splitOn " ").filter (· ≠ "")
def u (s : String) : UInt32 := (s.toNat?.getD 0).toUInt32

def main (args : List String) : IO UInt32 := do
  let lines ← IO.FS.lines args.head!
  let mut g : TileGlows := {}
  let mut s : Shimmer := {}
  let mut n := 0
  let mut bad := 0
  for l in lines do
    match toks l with
    | ["I", t, d] =>
      n := n + 1
      unless (g.demonTorch.toBits, g.demonTorchDir.toInt) == (u t, d.toInt!) do bad := bad + 1; IO.println s!"cctor {l}"
    | ["G", i, t, d] =>
      g := g.update; n := n + 1
      unless (g.demonTorch.toBits, g.demonTorchDir.toInt) == (u t, d.toInt!) do
        bad := bad + 1; if bad < 5 then IO.println s!"G {i}: Lean {g.demonTorch.toBits} {g.demonTorchDir} native {t} {d}"
    | "S" :: i :: ms :: z :: sh :: sg :: ug :: skip :: "|" :: a :: dk :: dl :: _ =>
      let inp : ShimmerInputs := { shimmerMonolithState := Int32.ofInt ms.toInt!, zoneShimmer := z == "1",
        shimmerMonolithShader := sh == "1", shimmering := sg == "1", undergroundForShimmering := ug == "1" }
      s := ({ s with skipTransitions := skip == "1" } : Shimmer).update inp
      n := n + 1
      unless (s.shimmerAlpha.toBits, s.shimmerDarken.toBits, s.shimmerBrightenDelay.toBits) == (u a, u dk, u dl) do
        bad := bad + 1; if bad < 5 then IO.println s!"S {i}: Lean {s.shimmerAlpha.toBits} {s.shimmerDarken.toBits} {s.shimmerBrightenDelay.toBits} native {a} {dk} {dl}"
    | _ => pure ()
  -- timeForVisualEffects (IL-only, no native run): the wrap at 216000
  let t := (List.range 216001).foldl (fun t _ => stepTimeForVisualEffects t) 0
  IO.println s!"timeForVisualEffects after 216001 steps = {t} (IL: wraps to 0 when reaching 216000)"
  IO.println s!"{if bad == 0 then "PASS" else "FAIL"} {n} native records, {bad} mismatches"
  return if bad == 0 then 0 else 1
