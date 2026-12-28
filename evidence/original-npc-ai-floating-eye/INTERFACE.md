# OriginalNpcAiFloatingEye — interface

Module: [`Lean4Terria/OriginalNpcAiFloatingEye.lean`](../../Lean4Terria/OriginalNpcAiFloatingEye.lean), namespace
`OriginalNpcAiFloatingEye`. It is the Terraria 1.4.5.8 `NPC.AI_002_FloatingEye()` for the Demon Eye family, with the two
private helpers it calls (`DespawnEncouragement_AIStyle2_FloatingEye_IsDiscouraged`, `EncourageDespawn`).

## Entry point

```lean
OriginalNpcAiFloatingEye.step {m : Type → Type} [Monad m]
  (c : Callees m) (rng : Lean4Terria.UnifiedRandom) (s : State) :
  m (Option (State × Lean4Terria.UnifiedRandom))
```

One call = one invocation of the original `AI_002_FloatingEye` for one NPC. The caller invokes it where the original
`NPC.AI()` dispatches `aiStyle = 2` (inside `NPC.UpdateNPC`, after `IdleSounds` and before the post-AI tile collision).
The result is `some (s', rng')`, or `none` — with nothing changed — when `s.type` is 116, 133, 170, 171 or 180: those take
other branches of the same original method and are **not** part of this module.

Covered: every other `type`, i.e. Demon Eye 2, 190, 191, 192, 193, 194, 317, 318 and the netIDs −43…−38 (which have
`type = 2` and differ only in `scale`, size and stats set by `SetDefaultsFromNetId`).

## `State`

The NPC fields the Demon Eye path reads or writes; the caller copies them from / back to its NPC record:

| field | original | read | written |
| --- | --- | --- | --- |
| `type` | `NPC.type` (not `netID`) | yes | – |
| `posX posY` | `position` | yes | only through `netOffset` round trip |
| `velX velY` | `velocity` | yes | yes |
| `oldVelX oldVelY` | `oldVelocity` (set by `UpdateNPC` before the collision) | yes | – |
| `netOffsetX netOffsetY` | `NPC.netOffset` (zero on a server / single player) | yes | – |
| `direction directionY` | `direction`, `directionY` | yes | yes |
| `target` | `NPC.target` | yes | via `targetClosest` |
| `timeLeft`, `despawnEncouraged` | | yes | yes (`EncourageDespawn(10)`) |
| `noGravity` | | – | set true |
| `noTileCollide`, `collideX`, `collideY` | flags of the previous collision | yes | – |
| `wet` | `Entity.wet` | yes | – |
| `netUpdate` | | – | via `targetClosest` |
| `scale width height` | from `SetDefaults` | yes | – |

All other NPC fields (`ai[]`, `localAI[]`, `life`, `alpha`, `rotation`, `frame…`) are **not touched** on this path; the
corpus records them before and after every call and the replay requires that none changed (`touched = []`).

## `Callees m`

| field | original | what to supply |
| --- | --- | --- |
| `targetClosest : Bool → State → m State` | `NPC.TargetClosest(faceTarget)` | the verified port; return the NPC with `target`, `direction`, `directionY`, `netUpdate` as it leaves them (`faceTarget` is always `true` here) |
| `isItDay : m Bool` | `Main.IsItDay()` | `!remixWorld && dayTime` |
| `worldSurface : m Float` | `Main.worldSurface` | the double, in pixels/16 units (tiles) |
| `zoneGraveyard : Int32 → m Bool` | `Main.player[target].ZoneGraveyard` | the target player's graveyard zone flag |
| `newDust : DustRequest → m Unit` | `Dust.NewDust(position, w, h, 5, velocity.X, 2, 0, default, 1)` | spawn the blood-dust puff (or record it). The original then halves the particle's own `velocity.X` and scales `velocity.Y` by 0.1; that touches only the dust particle |

`targetClosest` is the only callee that may change NPC fields; it runs at most twice per call (once before the steering, once
after swimming).

## Preconditions and randomness

- Thread the `Main.rand` generator: `step` takes it and returns it. The only draw is `Next(40)` in the tail
  (types 2, 190–194), exactly once per call, before the dust request. Nothing else in the call draws.
- `UpdateNPC` runs the original code that makes the position change (tile collision, `position += velocity`) after the AI;
  this module is only the AI step.
- Blood dust: the replay answers `newDust` by recording the request; a client wires it to the real dust pool.
  The client pool's own random draws are outside this leaf.
