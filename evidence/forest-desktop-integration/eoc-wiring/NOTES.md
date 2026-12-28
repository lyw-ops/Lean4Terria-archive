# Eye of Cthulhu wiring (main A, 2026-11-20)

Leaf: `Lean4Terria/OriginalEyeOfCthulhu.lean` (unchanged), contract `.lake/original-eye-of-cthulhu/INTERFACE.md`,
root review ACCEPT-WITH-NOTES. This wiring touches only A files: `OriginalTimeCaller.lean`, `OriginalCombat.lean`,
`OriginalSession.lean` (outside B-ZONEs), `OriginalDesktop.lean`. No git operations.

## Changes (file:line at the time of writing)

### OriginalTimeCaller.lean
- `:84` new `abbrev BossCallee σ := (player npcType : Nat) → UnifiedRandom → σ → Except String (σ × UnifiedRandom)`.
- `:212` `step` takes `(bossCallee : Option (BossCallee σ) := none)`; `:282-293` in the resume loop a
  `.spawnOnPlayer p t` suspension is answered by `bossCallee` with the phase's own `after.world.random`; the RNG it
  returns is written back into the phase state, the phase resumes with `Receipt.unit`. Without a handler the old
  path (`callee`) is kept.

### OriginalCombat.lean
- `:1-2` imports `OriginalEyeOfCthulhu`, `OriginalHousingTables`.
- `:66` `Actor.eyeOfCthulhu (a : OriginalEyeOfCthulhu.Actor)` (type 4 and 5); `Actor.active` `:87`, `Actor.typeId`
  `:107` (the leaf actor's 4 / 5); accessor `Actor.eyeOfCthulhu?` `:394`.
- `:160` `structure EyeWorld` (crimson, loaded downedBoss1, quietGlobals, remixWorld, heldItem, scope : Option Bool).
- State fields `:213-221`: `eyeWorld : Option EyeWorld`, `eyeDefeated`, `eocKilledToday`,
  `bossChats : Array OriginalEyeOfCthulhu.Chat` (per update; reset in `updateProtectedSpawnSlots` `:540`).
- `toNpc` `:442` (noGravity / noTileCollide, immune[0]), `applyHit` `:476` (life, velocity, immune, justHit,
  `interacted` on a player hit), `contactSource` `:604` ("Eye of Cthulhu" / "Servant of Cthulhu", body damage;
  the generic `contactNpc` path).
- Helpers `:707-840`: `eyePlayer`, `State.eyeSlots` / `eyeSlotsFull`, `eyeSpawnTiles` (nactive && tileSolid,
  wallHouse, lava on the collision grid), `State.eyeEnv`, `State.placeEye`, `State.spawnEyeOnPlayer`,
  `State.eyeDeathEnv`, `eyeItemDrop` (leaf `Item.Center` → session drop position = center − 8, the inverse of the
  leaf's `fromLoot`; wet via `spawnWet`), `State.landEyeDeath`, `eyePlaySound`, `eyeSoundBoundary`.
- `onKill` `:872`: `checkDead` on the strike's stream (DeathSound already played by `onStrikeSound`, so the
  leaf's `playSound` is identity); its items become world drops in order.
- `lootBoundary` `:959`: the Eye's rules are luck-aware (leaf `rollLuck`).
- `recordNpcStrike` `:1070` (reached by melee/stab `withHits`, the Guide's arrow and B's wooden arrow): every
  strike on 4 / 5 records the HitEffect boundary; a kill lands `landEyeDeath` (downedBoss1 → `eyeDefeated`,
  `eocKilledToday`, defeat chat into `bossChats` + one MenuTick sample in `strikeStyleCalls`).
- `advanceNpcs`: `spawnsDuringUpdate` includes an active Eye (servants may be born into slots ≥ actors.size);
  arm `:1567-1608`: `eyeEnv` (dayTime from `world.dayTime`, slots from the live actors/protection), Effects from
  `npcRandom` (converted like the Dark Caster), the shared dust pool (`enabled := view.isSome`) and the real gore
  occupancy; writes the actor, RNG, nearby slots, `noSpawnCycle` (deactivated), dust particles into `guideDust`;
  servant births go into their slot at once (`setActor`, protected = 2) so later slots see them.

### OriginalSession.lean (outside B-ZONEs)
- `:919` `State.downedEye` (header || `combat.eyeDefeated`); used by the phase progress (`:2872`), the town world
  (`:3184`) and `lootContext.eyeDefeatedNoAltars` (`:1844`).
- `:925` `State.eyeFacts selected` → `OriginalCombat.EyeWorld` (quiet globals = !hardMode && !slime rain && season
  known and neither Halloween nor Christmas; scope accessory 1300/1858/4005 in armor[3..9] → scope unknown).
- `:943` **`def State.placeEyeOfCthulhu (state : State) (spawn : OriginalEyeOfCthulhu.SpawnResult) (clearsSpawnEye : Bool := false) : State`**
  — A's slot owner for B's item 43 (S08). Puts the Eye in its slot (protected = 2), appends the "has awoken" chat to
  `combat.bossChats`, adds one pending SoundStyle sample per chat (Main.NewText MenuTick, item phase), and with
  `clearsSpawnEye` sets the time phase's `spawnEye := false`. The caller writes `spawn.random` back to the stream it
  passed, plays the roar at its call site and applies item time. B can build the leaf `Env` with
  `OriginalCombat.State.eyeEnv grid dayTime body dead itemAnimation`.
- `:3158` and `:3177` `combat.eyeWorld` set at the start of the update and refreshed after the player update (held
  item as `SelectedItemState` left it).
- `:2984-2995` `bossCallee` for `UpdateTime`: `SpawnOnPlayer(p, 4)` → `combat.spawnEyeOnPlayer` (other types:
  "not ported" error → `forest.stopped`, as before); `:3035` the time phase's announcements take one MenuTick
  sample each (with the achievements' samples).

### OriginalDesktop.lean
- `:2096` `drawEyeOfCthulhu` (NPC_4 110×166 frames, NPC_5 20×32 frames; leaf `frameY` and `rotation`, lit at
  the centre; generic DrawNPCDirect placement with NPCAddHeight / drawOffsetY taken as 0 — not native-verified);
  called after `drawNightEnemies` (`:2171`). Textures load by name through the existing `posedSprite`; no native
  change. Boss bar, boss music and the Eye's afterimages: not done.

## Boundaries declared (combat.npcBoundary unless noted)
1. Every strike on type 4 / 5: `NPC.HitEffect` of 4 / 5 is not transcribed (leaf or combat). Consequently the
   death landing below is wired but sits behind this boundary.
2. Eye death: missing `EyeWorld`, leaf errors (non-quiet globals, badger hat), and the first clear
   (`SetEventFlagCleared` → `OnGameEventClearedForTheFirstTime(13)`: lantern night / achievements not landed).
3. Eye / Servant update: missing `EyeWorld`, remix world, unknown `Player.scope`, every NPC slot in use
   (the leaf's `CanBeReplacedByOtherNPCs` pass; the session supplies `replaceable := false` only when that pass
   cannot be reached), leaf `Except.error` (Expert-only phase-two state).
4. Gores 6/7/8 of the transformation: placed in their exact slots, but `Gore.Update` / `DrawGore` for these types
   are not ported → boundary.
5. Client audio: an audible NPCHit1 of the servant birth advances the NPC stream exactly through the night-enemy
   channel, but `Env.playSound` cannot hand the played instance back → boundary; legacy 15 (roar) and 36 → boundary
   on a client (headless: no draw, as every NPC sound without a client).
6. Natural spawn (`forest.stopped`): missing `EyeWorld`, scope unknown, remix, every slot from 1 in use.

## Notes / open items
- `Main.EverLastingTicker` is passed as 0: only stored in `targetSetFrame`, which nothing reads.
- `downedBoss1` / `EoCKilledToday` are not written to the world save (`OriginalWorld.SaveProgress` has no field; not
  an A file). Bestiary kill credit has no session owner (as for every NPC).
- `bossChats` is a typed per-update record; the desktop does not render chat lines yet.
- B's `useSuspiciousEyeItem` still stops at night ("slot owner has not landed"): B should now call
  `State.placeEyeOfCthulhu`.
- Players' `aggro` is 0 (as in the other NPC arms).

## Results
- Build (lock): `lake build Lean4Terria.OriginalSession Lean4Terria.OriginalDesktop` OK — `build-3.log`
  (build-1/2 were my own compile errors, fixed).
- Dev regression: `dev-all-1.log` — **dev: pass 84 of 85**, only `death_lava_coins` (tick 15 gravestone-liquid
  boundary) = baseline. Exe built by dev-replay.sh and copied to `eoc-wiring/replay` before the run.
- Full test: `test-build-1.log` (build rc=0), `test-run-1.log` (lean4terria_test rc=0, "Passed … the original
  campaign"), `tests-player-1.log` (tests-player: 12 checks passed, rc=0).
- Headless sanity (not evidence): `/tmp/scratchpad/EyeSanity.lean`,
  output `sanity-1.log`: world of run-death_contact, night time 4855, `spawnEye` true, residents cleared (the town
  hook's unspawnHomelessNPC callee is not ported). At time 4861 (> 4860) the phase suspends, the Eye lands in slot 1
  (life 2800, timeLeft 18740 = 937 × 20), `spawnEye` false, chat `hasAwoken 4`; the next updates run the NPC-phase
  arm (ai2 1, 2, …, position drifting toward the hover point) with no boundary.
