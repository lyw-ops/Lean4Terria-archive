# OriginalWaterDust — caller interface

Formal file: `Lean4Terria/OriginalWaterDust.lean`, namespace `Lean4Terria.OriginalWaterDust`
(new file; no existing source was edited). Imports, read-only: `OriginalCombat.Dust`
(`DustPool`, `DustFrame`), `OriginalRainAtmosphere` (`SplashRequest`, `WetFlags`),
`OriginalForestChatLayout` (`Sprite`, `draw`). Evidence and limits: `REPORT.md`.

Types covered: the eleven `Dust.dustWater()` results 33, 98‥105, 123, 288
(`waterTypes`, `supports`). Desktop 1.4.5.8, SHA256 `d52c7ea7…3e0`.

## 1. State the caller keeps

```lean
structure State where
  pool : DustPool        -- THE shared table view (all cohorts)
  water : Array Owned    -- this cohort's slot records, ascending, one per slot
  sentinel : Particle    -- THE global Main.dust[6000]
```

* `pool`: `capacity` must be 6000; `occupied[i]` = `Main.dust[i].active` for EVERY cohort
  (missing tail = inactive); `density` = `Dust.dCount`; `drawBudget` = `Main.maxDustToDraw`.
  `viewport` and `enabled` are ignored here (gates and camera come from the contexts below).
  Thread the same pool through every cohort: each function returns the pool with only its
  own active slots written back.
* `Particle` = every `Terraria.Dust` field except `dustIndex`. `color` is native
  `Color.PackedValue` (R | G<<8 | B<<16 | A<<24). `{}` equals a fresh `new Dust()`.
* `water`: records stay after death (inactive, last fields kept). An inactive record never
  touches shared state, so another cohort may be born into that slot without telling this
  module; `State.release slot` optionally drops such a stale record.
* `sentinel`: start with `{}` per process/world load, then keep the ONE value. Every
  `NewDust` refusal returns 6000 and the caller's post-block writes this object (Rain does).
  If other cohorts' callers also post-modify `Main.dust[6000]`, they must write this same
  value (today's basic/blood helpers do not model the sentinel).

## 2. Birth

```lean
birth  : State → BirthContext → Request → UnifiedRandom → Except String BirthResult
splash : State → BirthContext → OriginalRainAtmosphere.SplashRequest → UnifiedRandom → Except String BirthResult
-- BirthResult = { state, returnedSlot : Nat, outcome : Outcome, random }
```

`BirthContext`: live `gameMenu`, `gamePaused`, `generatingOrLoading`
(`WorldGen.isGeneratingOrLoadingWorld`), `netMode`, CREATION-time `screenPosition`,
`screenWidth`, `screenHeight`, `childSafetyDisabled` (no effect: none of the eleven types is
`DangerousDust`). `Request` = the nine `NewDust` arguments (`width`/`height` Int, `alpha`
Int, `color` packed, `scale`).

Outcomes: `born`, `menu`, `paused`, `generating`, `server` (netMode 2), `offscreen`
(10×10 box outside the camera widened by `(int)(400*(1-dCount))`), `full` (all 6000 slots
active; no draw), `pressure` (first free slot above 50/60/70/80/90 % of `maxDustToDraw`
lost its Next(5)/Next(4)/Next(2)/Next(3)/Next(4); exactly one draw consumed). Every refusal
returns slot 6000 and changes no object. A birth below 50 % sets `dCount` to 0. Slots at or
above `maxDustToDraw` can be born into (they die in the next UpdateDust and are not drawn).

**Rain contract.** When `OriginalRainAtmosphere.updateDrop` (or `drawFrom`) returns a
`pendingSplash`, the drop is already inactive, Next(100) is consumed and your
`UnifiedRandom` is the NewDust entry state. Call `splash` ONCE with that request. It runs
one complete NewDust and then the `Rain.Update IL_012a‥01ed` post-block on the returned
object, including the sentinel: position (-2,+2), alpha 38,
`velocity*.1 + (-rainVelocity)*.025`, then `velocity.Y -= 2`, scale .6, noGravity true;
nothing else, not `active`. Persist `state` and `random`, then `resumeDraw`. Never call it
twice, never re-run Rain.Update for that drop.

Other `dustWater()` callers (Player/NPC/WorldItem/Projectile/fishing/teleport splashes —
see `capture-*/il/census.txt`) call `birth` and then apply THEIR OWN post-block to
`state.dustAt? returnedSlot` (also the sentinel). Those post-blocks are not in this module.

## 3. Lifecycle (`Dust.UpdateDust`)

```lean
update : State → Grid → UpdateContext → WetFlags → Except String UpdateResult
-- UpdateContext = { netMode, screenPosition, screenHeight }   (update-time camera)
-- UpdateResult  = { state, wetFlags, lastWetSlot : Option Nat }
```

Call once per real `UpdateDust` (the caller's client gate decides whether it runs). Pass
the pool as it was BEFORE any cohort's part of this pass: the running `dCount` adds 1 for
every active slot below `maxDustToDraw` in slot order, whichever cohort owns it (cohorts
that spawn dust during the pass would have to supply the as-visited occupancy instead).
`netMode == 2` returns everything unchanged. Every water slot at/above `maxDustToDraw` is
deactivated without other change. The returned pool has `density` = the method's closing
write (0 for any non-negative `maxDustToDraw`); other cohorts must agree on that value.

`Grid` (`OriginalCollision.Grid`): width = `Main.maxTilesX`, height = `Main.maxTilesY`,
non-null tiles, rules with `solid` = `Main.tileSolid`, `solidTop` = `Main.tileSolidTop`.
Used by `SolidCollision(position,2,2)` (vx == 0 only) and `WetCollision(position,4,4)`
(every active particle). `wetFlags` is `Collision.honey/shimmer` after this cohort's LAST
WetCollision call (`lastWetSlot`); WetCollision clears both flags on every call, so the
global value after the whole pass is that of the highest-slot caller of any cohort.

No random draws. Water dust emits no light (`Lighting.AddLight` was never called natively).

## 4. Colours and drawing (`Main.DrawDust`)

```lean
draw     : State → DrawContext → (Int → Int → UInt32) → Except String DrawResult
-- DrawContext = { screenPosition, screenWidth, screenHeight }   (draw-time camera)
-- DrawResult  = { state, sprites : Array (Nat × OriginalForestChatLayout.Sprite) }
getAlpha : Particle → UInt32 → UInt32      -- Dust.GetAlpha, packed colours
getColor : Particle → UInt32 → UInt32      -- Dust.GetColor, packed colours
drawOne  : DrawContext → lightAt → Particle → Except String (Particle × Array Sprite)
```

`lightAt x y` must be the real `Lighting.GetColor(x, y)` in PACKED order (the rain module
uses the same order; the basic-dust helpers use 0xRRGGBBAA — convert with
`rgba = (p&255)<<24 | ((p>>8)&255)<<16 | ((p>>16)&255)<<8 | p>>24`).
Sprites are FNA `SpriteInfo` records (source rect / destination / origin / rotation sin-cos /
colour / effects / depth) for `Images/Dust` 1000×120, tagged with their slot: merge them
with other cohorts' sprites in ascending slot order (base before overlay within a slot).
Slots at/above `maxDustToDraw` are untouched. Deactivations: outside the camera rectangle
grown by 1000/1050 (no sprite), or lit colour opaque black (after its sprites). Draw runs
any number of times per update (0, 1, 2 checked). `drawBudget > 6000` is refused (the
original would index past the 6001-entry table).

## 5. Refusals (`Except` errors) and unchecked preconditions

Errors: `capacity ≠ 6000`, occupancy longer than 6000, a non-water type, `drawBudget > 6000`
in draw, a visible particle with a non-null `ArmorShaderData` (never set for these types).
Not checked: positions/velocities finite and inside the Int32 range of `conv.i4`
(the CLR result outside it is platform-specific), non-null `Main.rand` and tiles.

## 6. Exported helpers

`dustWater waterStyle`, `splashPost particle rainVelocity`, `advance`, `closingDensity`,
`solidCollision`, `wetCollision`, `State.dustAt?`, `State.find?`, `State.release`,
`physicalSlots`, `sentinelSlot`.
