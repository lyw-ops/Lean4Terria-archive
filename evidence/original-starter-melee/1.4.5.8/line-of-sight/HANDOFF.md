# Line of sight (starter melee) — handoff

Module: `Lean4Terria/OriginalStarterMelee/LineOfSight.lean`, namespace
`Lean4Terria.OriginalStarterMelee.LineOfSight` (imports only `Lean4Terria.OriginalCollision`).
Not yet imported by any other module (add `import Lean4Terria.OriginalStarterMelee.LineOfSight` where needed).

## API
```lean
structure Box where position : OriginalCollision.Vector; width : Int; height : Int   -- Entity position/width/height
def Box.center (b : Box) : Vector                                        -- Entity.Center (float32)
def canHitPoints (grid : Grid) (x1 y1 w1 h1 x2 y2 w2 h2 : Int) : Bool    -- Collision.CanHit(Point,int,int,Point,int,int)  MD 209
def toPoint (v : Vector) : Int × Int                                     -- Utils.ToPoint ((int) truncation)
def canHit (grid : Grid) (a b : Box) : Bool                              -- Collision.CanHit(Vector2,...) MD 208 / CanHit(Entity,Entity)
def canHitLine (grid : Grid) (p1 : Vector) (w1 h1 : Int) (p2 : Vector) (w2 h2 : Int) : Bool   -- Collision.CanHitLine MD 213
def playerCanHit (grid : Grid) (player : Box) (direction : Int) (gravDir : Float32) (target : Box) : Bool   -- Player.CanHit(Entity) MD 3179
def distance (a b : Vector) : Float32                                    -- FNA Vector2.Distance
def projectileCanHitWithMeleeWeapon (grid : Grid) (projectile : Box) (ownerHitCheckDistance : Float32)
    (owner : Box) (ownerDirection : Int) (ownerGravDir : Float32) (target : Box) : Bool   -- Projectile.CanHitWithMeleeWeapon MD 3479
```
`grid.width/height` = `Main.maxTilesX/maxTilesY`; `grid.rules id` must be `Main.tileSolid/tileSolidTop` at call time.
Tile: active = `id.isSome`, inActive = `actuated`, slope = `slopeId shape`, halfBrick = `shape = .halfBlock`.

## Behaviour notes (from the IL, all confirmed by the differential)
* Tile indices clamp to `[1, maxTilesX-1]` × `[1, maxTilesY-40]` (C# int division; the clamp makes truncation vs floor irrelevant).
* `Main.tile` is 8401×2401; cells outside the loaded world are null (x = 4200 dumped as null). A null cell or an index
  exception returns false (both methods have `catch { return false; }`). Model: any index outside the grid → false.
  Reachable in practice only through the `x+1` neighbour at `x = maxTilesX-1`.
* CanHit: steps along the dominant axis; a step is blocked when BOTH side neighbours are full blocks
  (active, !inActive, solid, !solidTop, slope 0, not half brick); the reached tile blocks if solid & !solidTop
  (slope/half ignored). Start == end → true without looking at tiles.
* CanHitLine: float32 `(pos + (float)(size/2)) / 16f`, truncated; stair-step walk with float32 accumulators; per step the
  current tile and its two neighbours across the step block if ANY is solid & !solidTop (slopes/half bricks block).
* Player.CanHit: CanHit, else 3 CanHitLine rays (front `direction*width/2`, eye `gravDir*(float)(-height)/3f`,
  target `±(height/3)` int division). Projectile.CanHitWithMeleeWeapon: false iff `Distance(projCenter, targetCenter) >
  ownerHitCheckDistance` (NaN continues), then the owner's Player.CanHit. Distance is float32 `dx*dx+dy*dy` then sqrt
  (Mono float32 mode confirmed: a double-precision variant fails 80 precision cases).

## Verification
Vanilla 1.4.5.8 TerrariaServer.exe in the private host `native/host` (built with `tools/setup_melee_host.sh .`; op 84 LOS
added at the end of `native/tools/build_host.py`, which calls `Collision.CanHit/CanHitLine` directly and
`Main.player[1].CanHit(Main.npc[0])` / `Main.projectile[0].CanHitWithMeleeWeapon(Main.npc[0])` after writing their fields).
World: `native/work/los_world.wld` (copy of seed42_small). Per layout the region is reset, tiles written (op 2), and the
region dumped back (op 56) — the harness builds its grid from the dump, tileSolid/tileSolidTop are dumped from the game.

| batch | cases | content |
|---|---|---|
| hand | 3936 | open air, single blocks (full/half/slopes 1-4/inActive), full-height walls of stone/platform/torch/door/open door/dirt × modifiers, floor slabs, tunnels, shafts, sub-pixel tile-boundary positions, ownerHitCheckDistance at the exact float distance ±1 ulp |
| random1-6 | 6 × 480 | 72 random layouts (density 4-40 %, mixed types/half/slope/inActive), random float positions (tile edges, ±0.001, fractions), mixed sizes, all 5 entry points, distance edges |
| edge | 1215 | world edges/corners: negative positions, beyond maxTilesX / maxTilesY, the null column x = 4200, y clamp at 1160 |
| precision | 168 | float32 vs double in CanHitLine tile conversion and in Vector2.Distance |

**8199 / 8199 match.** Mutation check (scratch only): 15 of 16 deliberate bugs are caught (null-as-air, pair test ignoring
slope/half, AND vs OR in CanHitLine, missing centre tile check, `≥` distance, gravDir ignored, wrong third ray, y clamp −41,
x clamp 0, double tile conversion, double distance, platforms block, actuated blocks, lastStep for any n); the survivor
(floor vs truncating division in CanHit) is equivalent because of the clamp.

Rerun: `./replay.sh` (compiles into `build/`, a symlink farm over `.lake/build`, then `lean --run LosReplay.lean results/*.json`).
Recapture: `cd native && python3 los_capture.py [hand edge precision random1 ...]` → `results/<batch>.json`.

## Gaps
* No null tiles inside the world are modelled (vanilla never has them after load).
* Inputs are assumed to be in `int` range (no 32-bit overflow wrap of `x + w/2`, `direction*width`).
* Float→int conversion of NaN/huge floats follows Lean `Float32.toInt32` (saturating), not x64 `cvttss2si`
  (0x80000000); unreachable for in-world positions.
* A tile with both halfBrick and slope set cannot be represented by `OriginalWorld.Tile`; none were generated (the harness rejects them).
