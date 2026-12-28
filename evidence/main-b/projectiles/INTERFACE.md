# OriginalProjectiles (+ bow dispatch in OriginalPlayerActions) — interface for Session (main B, not yet called)

Files (main B): `Lean4Terria/OriginalProjectiles.lean`; `useBow` / `actionOf 39` in `Lean4Terria/OriginalPlayerActions.lean`.
Released leaves used: `OriginalPlayerArrows` 81105bb4…, `OriginalBowUse` a8cad825… (Root ACCEPT-WITH-NOTES both).

## API
| call | native |
|---|---|
| `Pool κ` (`slots` 1001, `generations`) | `Main.projectile[0..1000]`, `Projectile.slotGenerations` |
| `Pool.newProjectile p myPlayer make` | `NewProjectileSetup` (first inactive, else `FindOldestProjectile`; 1000 when all netImportant) + `ProjectileKey(myPlayer, slot, ++gen)` |
| `Pool.launchArrow p myPlayer launch` | `NewProjectile` type 1 from a bow's typed launch (no RNG) |
| `Pool.newUnowned p myPlayer type timeLeft` | `NewProjectile` of a type nobody owns yet: slot + generation exact, update = boundary |
| `Pool.update p ctx world σ random dust` | `Main.UpdateProjectiles` slots 0..999 ascending; RNG / dust pool / CombatText state threaded; each hit applied to `σ` before the next slot |
| `OriginalPlayerActions.useBow bow frame state random pool myPlayer` | `Player.ItemCheck` with a bow, then the same frame's `NewProjectile` |

`Entry κ` = `woodenArrow` | `other info value` (kinds owned by other modules, e.g. Combat's stab / Guide arrow / gravestone,
updated through `World.updateOther`) | `unowned info type` (e.g. Flaming Arrow 2). `Event.unowned` = a boundary the caller must stop at.

## Evidence (`.lake/main-b/projectiles/`)
* BowUse leaf corpora through `useBow` + pool (`PoolBowReplay`, build-p3): arm64 + x86_64 **PASS 27 cases, 2674 frames, 78 shots,
  144 end-to-end ticks, 58,654 field checks** (leaf 55,826 + pool slot/key checks; generations carried across cases as natively).
* PlayerArrows leaf corpora through the pool (`PoolArrowsReplay`, arrows-link): arm64 + x86_64 **PASS 39 cases, 1648 ticks,
  14 hits, 115,045 field checks** (pool allocation incl. full pool / oldest tie / all-netImportant → 1000).
* NEW native multi-arrow corpus (`harness/MultiArrowProbe.cs` = leaf probe + `RunMulti`; real `NewProjectile` ×3–4 in one
  player phase, real `UpdateWorld_Projectiles`): arm64 + x86_64 byte-identical; `MultiPoolReplay` **PASS 3 cases, 10 arrows,
  60 pool ticks, 6 hits (two on one slime in one tick, kill + loot), 16,827 field checks**.
* Negatives (`negatives/results.txt`, `results-multi.txt`): detected — unowned spawn not allocated (bow corpus: generation
  off by one after a Flaming Arrow), generation not stored, update order descending (multi corpus). Invalid: `key-from-raw-counter`
  (+0, a no-op mutant written by mistake). Survivors: `text-not-threaded` (no CombatText channel in any corpus; the legacy
  path holds no pool state), `arrow-counts-net-important` (only observable with a full pool containing live arrows).
* The first bow run failed on purpose-worthy grounds and is kept: build-p1-strict-assert (Flaming Arrow spawn) and build-p2
  (generation skipped before `unowned` existed).

## Limits
Only wooden arrows (type 1) are owned; other bow ammo spawns `unowned`. Liquids, slopes, accessories, MP as in the leaves.
Combat's existing stab / Guide arrow / gravestone projectiles are still in `OriginalCombat` until A migrates them.
