import Lean4Terria.OriginalWorldGenTerrain
/-! Seed selection only (the native capture recomputes everything): seeds where TerrainPass hits
(a) `rlLow < wsHigh + 20` with `|rlLow - wsHigh| < 21` (gap-20 rule), (b) noSurface with an integral
rock line (`Next(90, 110) == 100`). Uses the replay-verified module. -/
open Lean4Terria.OriginalWorldGenPlan (UnifiedRandom GenerationProgress)
open Lean4Terria.OriginalWorldGenTerrain
def env (noSurf : Bool) : GenEnv := GenEnv.mk false false false false false false false false noSurf false 16
def main : IO Unit := do
  let mut found := 0
  for s in [1:3000] do
    let seed := Int32.ofNat s
    -- (b) noSurface: draws ws Next(90,110), rl Next(90,110), noSurface Next(90,110)
    let r := UnifiedRandom.create seed
    match nextRange r 90 110 with
    | .ok (_, r) => match nextRange r 90 110 with
      | .ok (_, r) => match nextRange r 90 110 with
        | .ok (n, _) => if n == 100 then IO.println s!"nosurface-integral {s}"
        | _ => pure ()
      | _ => pure ()
    | _ => pure ()
  for s in [1:400] do
    let inp : TerrainIn := TerrainIn.mk 374 3853 5
    match terrainApplyPass (env false) inp (World.create 4200 1200 4200 1200) (UnifiedRandom.create (Int32.ofNat s)) GenerationProgress.create with
    | .ok (_, _, _, o) =>
      -- recover pre-adjust values: the module reports post-adjust low/high; the adjust happened iff they are 20+ apart symmetric
      if o.rockLayerLow - o.worldSurfaceHigh == 20 || (o.rockLayerLow - o.worldSurfaceHigh > 19.99 && o.rockLayerLow - o.worldSurfaceHigh < 21) then
        IO.println s!"gap {s} {o.rockLayerLow} {o.worldSurfaceHigh}"
        found := found + 1
    | .error _ => pure ()
    if found ≥ 3 then break
