# OriginalNpcAiStyle64 — interface

Module: [`Lean4Terria/OriginalNpcAiStyle64.lean`](../../Lean4Terria/OriginalNpcAiStyle64.lean), namespace
`OriginalNpcAiStyle64`. It is the `aiStyle = 64` branch of Terraria 1.4.5.8 `NPC.AI()` — inline in `NPC.AI`
(IL_31fd6…IL_32c25, no separate `AI_064_*` method): the glowing critters **Firefly 355, Lightning Bug 358, Lavafly 654 and
Faeling 677**.

## Entry point

```lean
OriginalNpcAiStyle64.step {m : Type → Type} [Monad m]
  (c : Callees m) (rng : Lean4Terria.UnifiedRandom) (s : State) :
  m (State × Lean4Terria.UnifiedRandom)
```

One call = one invocation of the branch for one NPC. The caller invokes it where the original `NPC.AI()` dispatches
`aiStyle = 64` (inside `NPC.UpdateNPC`; the post-AI tile collision and `position += velocity` follow in the original and are
**not** part of this module). The module covers every NPC with `aiStyle = 64` (types 355, 358, 654, 677); type 677 additionally
runs the map-edge push and the avoidance scan, the other three run the glow timer instead.

## `State`

The NPC fields the branch reads or writes; the caller copies them from / back to its NPC record:

| field | original | read | written |
| --- | --- | --- | --- |
| `type` | `NPC.type` | yes | – |
| `posX posY` | `position` (also gives `Center`/`Hitbox` with `width`, `height`) | yes | – |
| `velX velY` | `velocity` | yes | yes (ease, bounce, avoidance, wall hit) |
| `ai0 ai1` | `ai[0]`, `ai[1]`: the drift target | yes | yes (every call) |
| `ai3` | `ai[3]`: the random scale (0.75…1.10), re-rolled while 0 | yes | when 0 |
| `localAI0 … localAI3` | wander timer, cooldown, glow timer, "has taken the first move" | yes | yes |
| `direction` | `Entity.direction` | via `targetClosest` | yes (sign of `velX`) |
| `directionY`, `target`, `netUpdate` | | yes | via `targetClosest`; `netUpdate` also set here |
| `scale` | `NPC.scale` | – | `scale := ai[3]` every call |
| `rotation` | | – | type 677 only: `velX * 0.3` |
| `collideX` | flag of the previous collision | yes | – |
| `width height` | from `SetDefaults` | yes | – |

All other NPC fields (`ai[2]`, `life`, `alpha`, `noGravity`, `timeLeft`, `oldVelocity`, `spriteDirection`, `frameCounter`, `damage`,
`friendly`, …) are **not touched** by the branch; the corpus records 30 of them before and after every call and the replay requires
that none changed (`touched = []`).

## `Callees m`

| field | original | what to supply |
| --- | --- | --- |
| `netMode : m Int32` | `Main.netMode` | 0 single player, 1 client (the wander block is skipped on a client), 2 server |
| `dayTime : m Bool` | `Main.dayTime` (the raw flag, not `IsItDay`) | |
| `worldSurface : m Float` | `Main.worldSurface` | the double, in tiles |
| `maxTiles : m (Int32 × Int32)` | `Main.maxTilesX`, `Main.maxTilesY` | |
| `maxNpcs : m Int32` | `Main.maxNPCs` | 200 |
| `tile : Int32 → Int32 → m TileView` | `Main.tile[x, y]` | only called for coordinates inside `WorldGen.InWorld(x, y, 2)`; `nactive` = active and not inactive, plus `type` and the liquid byte |
| `tileSolid : UInt16 → m Bool` | `Main.tileSolid[type]` | |
| `targetClosest : Bool → State → m State` | `NPC.TargetClosest(faceTarget)` | the verified port; return the NPC with `target`, `direction`, `directionY`, `netUpdate` as it leaves them (`faceTarget` is always `true` here) |
| `player : Int32 → m Body` | `Main.player[i]` | `active`, `position`, `width`, `height` (called for the target and, for 677, for slots 0…254) |
| `npc : Int32 → m NpcSlot` | `Main.npc[i]` | the body plus `damage` and `friendly` (677 only, slots 0…`maxNpcs`-1) |
| `addLight : Int32 → Int32 → Float32 → Float32 → Float32 → m Unit` | `Lighting.AddLight(i, j, r, g, b)` | record or perform the light request (types 355, 358, 654; tile coordinates `(int)Center / 16`) |

`targetClosest` is the only callee that may change NPC fields; it runs at most once per call (when the wander timer has run
out).

## Preconditions and randomness

- Thread the `Main.rand` generator: `step` takes it and returns it. Draws, in order: `Next(75, 111)` when `ai[3] = 0`;
  when the wander timer is out `Next(60, 180)` and then either the far-start draws (`Next(50,151)`, optionally
  `Next(150,201)`/`Next(100,151)`, `Next(100,251)`, `Next(-50,51)`, optionally `Next(100,251)`) or the near draws
  (`Next(5,151)`, `Next(-100,101)` twice); the glow timer re-arm `Next(30, 180)` and `Next(10, 30)`. Nothing else draws.
- The branch indexes `Main.player[target]` right after `TargetClosest`: the caller's `player` callee must answer for any
  `target` it can produce (255 is the "no player" slot of the original).
- `scale` is set from `ai[3]` **after** the wander block, so a call with `ai[3] = 0` already uses the new scale for its glow colour.
- Original quirk kept: at the top map edge the Faeling caps `velocity.Y` (not the drift target) at 3 (`num2 > 3` ⇒
  `velocity.Y = 3`); at the other three edges it caps the drift target.
- `TownNPCProfiles`/`FindFrame`/sprite code is outside this module (`FindFrame` is not part of `AI`).
