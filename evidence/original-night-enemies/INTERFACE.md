# OriginalNightEnemies — scoped Classic base-enemy interface

Read `RELEASE.json` first. This is a staged module delivery for base Zombie **3**
and Demon Eye **2**, with the exact source hash in that marker. It is not a
whole-family, whole-game, GUI, audio-device or save round-trip release.

## Integration ownership

Only `Lean4Terria/OriginalNightEnemies.lean` is new production source. Root owns
Actor, ForestSpawn, Session, Desktop, slots, frame ordering, global effect pools,
assets, native rendering/audio and gameplay acceptance. Existing production
files, the shared build, Git, installed Terraria and real saves were not edited.
The private replay links frozen dependencies; a root-source rebuild and joint
runtime trace are still required before enabling the caller.

Namespace: `Lean4Terria.OriginalNightEnemies`. Existing exact original helpers
provide common collision, target selection, dust, strike/contact and item
spawning. No generic campaign/GameState enemy logic is used by this module.

## Birth and per-slot update

`spawn (grid : OriginalCollision.Grid) (netId x y : Int) : Option Enemy`

- Accepts only net IDs 3 and 2. `x,y` are the pixel anchor of native NewNPC;
  this function does not allocate a slot or maintain spawn-slot protection.
- Grid is mandatory: native NewNPC initializes wet/honey/shimmer at birth.
- Zombie: 18×40, HP45, damage14, defense6, resistance .5, value60.
  Eye: 30×32, HP60, damage18, defense2, resistance .8, value75.
  Both are born with scale/slots1, timeLeft937 and noGravity=false; the eye AI
  sets noGravity=true on its first update.
- `Enemy.body` reuses `OriginalGreenSlime.Slime` as a common NPC-field record.
  `frameY` is **pixels**: Zombie 0/48/96, Eye 0/24. Frame counter is Float64;
  position, velocity, AI, scale and other physical scalars are Float32.

`update world players rng enemy pool playSound graveyard eclipse : Except String Step`

- `world`/`players` are `OriginalGreenSlime.World`/`Player`. `pool` is the real
  shared `OriginalForestGuideArrow.DustPool`; `rng` is `OriginalGreenSlime.Rng`.
  Defaults permit an empty pool, disabled audio, no graveyard/eclipse.
- Carry returned enemy, RNG, dust occupancy and effects into the next slot.
  Do not replace them from reference JSON. Apply shared dust/gore updates at
  the caller's actual frame phases, not inside this NPC-only update.
- `Step.nearby` is the CheckActive result for the caller's player range state.
  `effect` identifies AI blood/groan sites; `dust` contains actual new particles.
- Audio callback runs **inside the original AI/water/door site**, before later
  random draws and before the next NPC. Identity means audio disabled.
  `Step.sounds` is an event record, not a second instruction to resolve sound.
  Replaying its RNG after update would double-consume or reorder the stream.
- Native CheckActive uses 1920×1200 (`get_sWidth/get_sHeight`) even when this
  test's real dust viewport is 1120×704. Supply these contexts independently.
- `graveyard` is the currently targeted player's flag at the original site;
  it is not an unconditional scene-wide flag. Daylight discouragement is tested.

Ordinary non-Blood-Moon wooden-door knocks wait 60 grounded updates, reset ai1
before adding five, recoil by .5 and leave the door closed. Airborne and clear
forward steps reset door timers. Failed-hit Dig requests preserve their order.
The native sample also runs its real tile-framing/map queue; this API projects
unchanged door tiles, NPC/dust/audio/RNG, not the minimap invalidation queue.
Root must supply that UI bookkeeping if its map is active.

## Sound state and backend

`updateWithAudio world players rng enemy pool context audio graveyard eclipse`
returns `Except String (Step × AudioState × Array PlayedSound)`.

`playAudio context audio request rng : Except String AudioResult`

- Covered real legacy requests: Dig0/style1, Zombie14/style1, Splash19/style0,
  NPCHit3/style1 and NPCDeath4/style1 or2. Other requests return an explicit error.
- `AudioContext` supplies actual device support, dedicated/server/generation
  gates, volume, camera center, MaxWorldViewSize.X (1920) and attenuation (2500).
  Metadata-only sound assets were ready in the reference device.
- `AudioState.splashBusy` must reflect the physical Splash_0 instance; clear it
  when playback stops. `npcHitUsed` and the three `digUsed` aliases distinguish
  whether the original stops an earlier instance before replacing it.
- `PlayedSound` already contains selected asset, Float32 volume/pan/pitch and
  `stopPrevious`. The backend plays these parameters without another RNG roll.
  Groan/death voices overlap; hit and selected Dig aliases replace their prior
  instance. Do not infer physical playback duration from the recording fixture.
- Native audio is actual SoundEngine/LegacySoundPlayer into a recording-only
  FNA device. PCM decoding, audible sound, device failure and real timing are
  caller acceptance, not covered by this receipt.

## Strike, contact and death sequence

- `Enemy.toCombatNpc (playerSlot := 0)` exposes common strike fields and that
  slot's immunity. Use the root's real shared CombatText channel when striking;
  the compatibility `OriginalStarterMelee.strikeNpc` assumes a free text slot.
- `Enemy.applyHit hit (playerSlot := 0) (credited := true)` writes damage state,
  immunity, player credit and lastInteraction. Preserve active status through
  HitEffect, even when life is negative. PlayerInteraction here is an aggregate
  Boolean; multiplayer per-player kill-credit arrays belong to root.
- `hitEffects grid dustPool goreOccupied enemy direction dealt random
  (goreBlocked := false) : HitEffects` takes **Float64 dealt** and emits real
  dust/gore plus shared random state. `goreOccupied` has 600 native slots; carry
  occupancy and live particles globally. Paused/generation/server blocks apply
  to gore; DustPool's own gates remain the caller's responsibility.
- Native order is **strike/text → HitEffect → HitSound → checkDead's DeathSound
  → NPCLoot**. Use `enemy.hitSound` (3/1) and `enemy.deathSound` (Zombie4/2,
  Eye4/1), resolving at those points on the same stream. Clear active after the
  death path. Full native strikes, including lethal checkDead/loot and audio,
  are exercised by CombatReplay.
- `dropLoot context enemy random (eyeDefeatedNoAltars := false)` returns the
  actual `OriginalCombat.Loot.Result` of stacks/position/velocity/prefix/RNG.
  Standard forest assumptions: Classic, zero player luck, pre-Hardmode,
  nonseasonal, no events. Zombie rules run 216/50, 1304/250, 5332/1500 in order;
  Eye uses mutually exclusive Black Lens236/100 then Lens38/3. Money/heals follow.
  The optional true Eye-progression condition has not been positively sampled
  in this stage. Shackle and Zombie Arm use native non-craftable prefix pools.
- `enemy.bannerInfo` is `(3,1617)` or `(2,1616)`. Root owns original BannerSystem,
  Bestiary/achievement bookkeeping and global death consequences. These API
  metadata checks do not certify a complete BannerSystem implementation.
- `contactSource` supplies damage/name. Compatibility `contact enemy body health
  defense pool random` reuses the exact original ordinary contact helper; its
  samples use a living unequipped player, free text pool, no debuffs. Root must
  route shared CombatText exhaustion, lethal player contact and equipment effects
  through its full common contact/death pipeline rather than this shortcut.

## Concrete root adapters (read-only caller inspection)

The following are integration locations, not edits made by this delivery. They
were inspected in `OriginalCombat.lean`, `OriginalForestSpawn.lean`,
`OriginalSession.lean` and `OriginalDesktop.lean`; Claude/root owns their changes.

| Existing root location | Adapter required |
|---|---|
| OriginalForestSpawn.Outcome.spawned consumer | For `(type,x,y)` with type3/2, call `spawn currentGrid type x y`; do not turn these into a generic Slime or a generic campaign enemy. This module does not choose natural spawn type/rate. |
| OriginalCombat.State.firstSpawnSlot / setActor / updateProtectedSpawnSlots | Keep actual slots0..199 and existing protection rules. A proposed Actor.nightEnemy stores the full Enemy in its allocated slot. NPC actor index, player target index and player immunity owner index are separate. NewNPC initialization consumes no extra sample for these covered births. |
| Actor.active / typeId / toNpc / applyHit / contactSource / accessors | Map active to enemy.body.active, type to enemy.npcType, strike view to enemy.toCombatNpc, result to enemy.applyHit, and ordinary contact to enemy.contactSource. Preserve frameY in pixels and all256 immunity cells. The existing generic active=`life>0` shortcut must not run before HitEffect. |
| State.advanceNpcs | Add a slot-order branch like the exact original enemy branches. Use world after earlier slot edits; feed state.npcRandom plus the shared dust/audio channel; publish returned Enemy, RNG, occupancy and particles immediately. Add nearbyAmount and set noSpawnCycle when this active actor deactivates. On Except.error report the existing npcBoundary, without falling back to generic movement. |
| State.onStrike / onKill / withHits / recordNpcStrike | HitEffects needs **both** shared dust and a real shared600-slot gore pool. The existing dust-only OnStrike pair is insufficient for its new live gore output. Preserve active through HitEffect, resolve HitSound and then DeathSound before dropLoot. Append returned drops once. Use bannerInfo to route the common banner bookkeeping. |
| State.contact / Actor.arrowTarget / hostileNeighbors | Extend dispatch to the new Actor and its common strike/contact view. Use root's shared CombatText channel and full player hurt/death path. A targeting accessor must not confuse the NPC slot with playerSlot0. Existing generic arrowTarget can reuse a correctly extended toNpc. |
| OriginalDesktop NPC/effect draw loops | Call npcSprite with current camera/real center light; add its real particles to the shared gore update/front draw phase and call goreSprite. Keep slot/draw order and loaded resource identities. Status tint/map/UI systems remain explicit caller scope. |
| Root sound backend | Resolve at the AI, water, door and combat sites on the same stream. Playing already-resolved PlayedSound later is fine; deferring the **random selection** to an existing post-loot sound queue is not equivalent. Publish voice stop/completion into AudioState. |

`immune[255]` must remain an actual array cell, not be confused with
`lastInteraction=255` or a nonexistent NPC slot255. The module decrements every
positive cell0..255 **once**, after AI and before common collision. The extended
fixture starts cells0/254/255 at2/1/5 and verifies the exact countdown. Do not
decrement them a second time in the Actor adapter. `toCombatNpc playerSlot` reads
that player-owner cell; `applyHit ... playerSlot credited` writes it. Local
weapon ownership is player0, not the NPC's actor index. An environmental/common
caller explicitly using owner255 must select255 and credited=false; lava strike
semantics themselves are outside this stage. Preserve untouched cells and
lastInteraction when applying such an uncredited hit.

RNG conversion is lossless: `OriginalGreenSlime.Rng` has `table/inext`;
`UnifiedRandom.state` is `(table,inext)`. Carry the updated pair between NPC,
text, HitEffect, sound and loot calls. Do not reseed from the actor slot. The
natural-spawn `Main.SwapRandom("SpawnNPC")` stream belongs to the existing spawn
caller and must retain that caller's own swap/restore boundary.

## Gore and rendering

- `newGore grid occupied typeId position velocity scale random blocked` allocates
  first, then draws Y/X; full pool/blocked calls draw nothing. Outside-world
  deactivation uses pixel truncation then arithmetic tile shift, including
  negative fractional pixels. Only active-particle projection is returned.
- `updateGore grid particle loaded multiplayerServer` implements the ordinary
  types1..5 lifecycle: 32-speed cap, gravity, collision, friction, lifetime/fade
  and deactivation. Loaded=true is continuously validated. The unloaded fallback
  is transcribed but not separately sampled. Grid cells are declared non-null.
- `npcSprite enemy screen light` returns an exact ordinary FNA sprite contract.
  The caller samples actual light at NPC center and preserves global draw order.
  NPC color overlays throw; buffs/status tint remain caller work.
- `goreSprite particle screen light` returns none when inactive. Light is sampled
  at the unscaled texture center, then `goreAlpha` is applied. Root places these
  in its ordinary front-gore phase; these five fragments have behindTiles=false.
- Dimensions/asset hashes are in `resource-manifest.json`. No image/audio asset
  is part of the module delivery. Real GPU drawing and visual gameplay QA remain.

## Explicit stage boundary

Do not invoke this phase as a substitute for variants/negative net IDs, Expert/
Master, multiplayer authority, special seeds/events, Blood Moon door breaking,
graveyard/unbreakable-wall door permission, tall gate388, NPC buffs/status AI,
honey/lava/shimmer, nonzero draw overlays, equipment contact, global death/UI
systems or root scene integration. Some flags are rejected explicitly; other
environmental assumptions are context preconditions and must be guarded by root.

The proof obligation established here is scoped executable differential
agreement against the installed original snapshot, not a Lean theorem proving
global semantic equivalence or whole-game completeness.
