# Player.Hurt at run time — sound, blood, signed life, fall block, NPC hit audio

**STATUS: RELEASED for review, stage 1a.** All runs finished. One comparator blind spot of mine was found by
Root after the first run of the caller negatives and is corrected below ("Correction"); the first run's record
(37 of 38, one survivor) is kept unchanged.

Claude session, 2026-11-19. Package 1 of `../claude-next-packages.txt`, with Root's three additions made while
it was in progress (strict `fallStart`, NPC audio in the NPC phase, `../root-review/hurt-caller-coverage.txt`).
No commit, nothing deleted, every failed attempt and superseded capture kept. This is a stage delivery, not
"the game is complete": the open items are listed at the end and stay mine.

## Sources

New: `OriginalPlayerHurt.lean` `7256e127…`, `OriginalPlayerFall.lean` `ee94e086…`.
Changed: `OriginalPlayerHurtText` `6b7fe450…` (the scoped raw-life field), `OriginalAngryBones` `cbc110f3…`,
`OriginalDarkCaster`, `OriginalDungeonSlime`, `OriginalCursedSkull`, `OriginalDungeonSpikeBall` (one forwarded
parameter each), `OriginalPlayerLiquidHealth` `21167fcb…`, `OriginalTownCombat` `b3831190…`,
`OriginalDungeonMechanic` `c8ecf873…`, `OriginalCombat` `34999257…`, `OriginalSession` `9b56c386…`,
`OriginalDesktop` `540cd74b…`, `native/desktop.c` `a0377d4d…`.
Unchanged inputs: `OriginalPlayerHurtEffects` `dafd3cd1…`, `OriginalBloodDust` `9751af86…`,
`OriginalNightEnemies` `c5c893a6…` (now imported by `OriginalCombat` for its sound channel).
Full hashes, each with the hash as received: `source-sha256.json`; the files as received: `before/`.

Frozen application build of exactly these sources: `../pickup-dust-client/hurt-frozen-build-r4/`
(235 linked modules, 1,178 frozen files, no source drift, post-freeze verification clean;
receipt `e77f2b976f2f3576…`, executable `94fab1909323aeb5…`). Earlier builds `hurt-frozen-build`, `-r2`, `-r3`
are the intermediate states and are kept. Driver `HurtReplay.lean` `43e408c0…` (the equipment driver plus the
comparisons below), built by `build-replay.sh` from the frozen closure only: `replay/` (executable `f0f79975…`,
frozen files verified before elaboration and after link, no workspace drift).

## What the session does now

- **One Hurt order for every owner** (`OriginalPlayerHurt.finish`, IL of `Player.Hurt` in `il/`):
  text → `statLife -= damage` signed → immunity or cooldown → knockback unless `noKnockback` → PlayHurtSound →
  blink → life > 0: blood loop; else life = 0 and the death owner. Owners: NPC contact
  (`OriginalAngryBones.contactNpc`, used by every enemy), lava (`Health.liquidChecksWith`), fall (below).
- **Signed life.** `OriginalPlayerHurtText.Prefix.rawLifeAfter` is the value IL_077e writes; the callers continue
  from it. `lifeAfter` (clamped) stays for old users and is documented as the value after the death branch.
- **Sound.** The released `OriginalPlayerHurtEffects.play`, called once at IL_0dde with the saved voice
  (`Archive.voice`, clamped 1..4), the sound gates of the update and the client-wide slots. Its result is in
  `State.hurts`; the window submits `played` unchanged (`playTileHitSound`). The fixed GUI hit sound is gone.
  Headless callers model no sound call (legacy contract).
- **Blood.** Born once by the existing `OriginalPlayerHurtText.blood` in the shared pool; type 5 goes through
  `OriginalBloodDust.advanceParticles` / `drawParticles` in the session's and the window's dust dispatch.
  The lava hit of a window client now allocates its blood too (it only skipped the prefix draws before).
- **Lava damage is integral** (IL_03da..03eb): text, life, cooldown test and blood count use the truncated
  amount. With odd defense the old code looped once too often (native: 79, `hurt_lava_helmet`).
- **`noKnockback`** (Cobalt Shield) is consumed by the hit; it left the list of unconsumed flags.
- **Fall block** (`OriginalPlayerFall`, `Player.Update` IL_188d..1c06, called after dropItemCheck and the
  selection update, before UpdateImmunity / ResetEffects): `fallStart` on every landing, during a jump, in
  liquid and in thin air; cloud tiles (`Sets.Clouds` = 189, 196, 460, 717, 718, 719; 666; platform style 49);
  fall damage `(distance − 25 − extraFall) * 10` as a real Hurt with `immune` cleared first; `noFallDmg`.
  `extraFall` and `noFallDmg` left the list of unconsumed flags.
- **Equipment before the first update.** `withCharacter` no longer computes effects: the original's fields are
  defaults until the first `UpdateEquips`, and the fall block of update 1 reads them (native counterexample:
  a Lucky Horseshoe does not protect in update 1, `hurt_fall_horseshoe`). This corrects my equipment release.
- **NPC struck by an NPC** (`OriginalTownCombat.hurt` / `die`, used by the bound Mechanic, the rescued
  Mechanic and the Guide): with a client, NPCHit1 after HitEffect (StrikeNPC_Inner IL_0947) and NPCDeath1 in
  checkDead before NPCLoot (IL_05d0) are resolved by the released `OriginalNightEnemies.playAudio`; an audible
  one draws its pitch from UpdateNPCs. The window plays the resolved instances.
- **`SoundStyle._random`.** Every `PlaySound(LegacySoundStyle, …)` takes one sample in `GetRandomPitch`
  before any gate. The session keeps the stream in `State.hurtSound.pitchRandom` (the window seeds it from its
  own monotonic milliseconds, as `Environment.TickCount` does), draws from it for the default hurt voice and
  advances it once per NPC-phase NPCHit1 / NPCDeath1.

## Whole updates against the original

Harness `.lake/original-player-hurt-client/` (copy of the equipment client harness: desktop `Terraria.exe`
`d52c7ea7…03e0`, private copy under the write jail, installed files hashed before and after every run).
Added to the recorder: the local player's life, immunity, velocity and lava cooldown at every sound request;
`SoundStyle._random` (56 entries and cursor) at every request, return and snapshot; a process-unique id for
every sound instance and an event for each create / play / stop / dispose.

Replay run `client-replay-20261119-152444-30135/` (log `replays-r4-all.log`), 41 captures:

| captures | result |
|---|---|
| contact, Angry Bones only: male on/off, female, default on/off, silent (voice 4), Cobalt Shield, prefilled slots — 45 updates each | pass |
| two hits in one run: male, default on, default off — 72 updates each (a natural Angry Bones spawn is crossed) | pass |
| the original two-NPC fixture, audio on: male, default — 45 updates, Mechanic struck at update 1 | pass |
| lava: on, off, Wood Helmet — 30 updates each | pass |
| fall: at rest in the air (on, off), 24 tiles, real landing 32 tiles, landing 25 tiles (none), 26 tiles (10) — 45 each | pass |
| the 14 equipment captures (audio off, old recorder) | pass |
| lethal contact (life 5), lethal lava (life 30) | pass **to the sound point only** — life −17 and −50 at the request, then stop |
| `hurt2_contact_twice`, 72 updates | **incomplete**: stops at update 46, natural spawn "marble or granite nearby" |
| `hurt_fall_horseshoe`, `hurt_fall_landing_horseshoe` | **incomplete**: correct through update 42 (30 damage at update 1, no damage at the landing); update 43 `SpawnNPC cursor: Lean 49, original 54` — the Lucky Horseshoe's luck in the spawner's rolls |

22 hurt captures pass completely (1,026 updates), plus 865 updates of the equipment captures.
Compared in every update, beyond the equipment driver's checks: `fallStart` (strict, every update);
lavaWet / lavaTime / breath / wet; per Hurt the canonical request with the life at the request, the instance
(asset, volume, pan, pitch bits), `Main.rand` (56 + cursor) at the engine entry and at its return from the
production record of that call, `SoundStyle._random` (56 + cursor) at entry and return, the ordered device
operations by instance identity under one injective map for the whole run (stop of the slot's old instance,
create, play; no stop for the default voice), the slot after the call; `SoundStyle._random` after every
update; the NPC-phase NPCHit / NPCDeath instances.

Regression on this build: the nine earlier native cases with Root's unchanged driver — 9 of 9 pass (`regression-nine-cases-r4.log`);
`lake exe lean4terria_test` — exit 0 on the final sources, 412 jobs (`full-regression-r4.log`; finished after I had stopped).

## Correction after Root's review (16:00)

In `HurtReplay.lean` `43e408c0…` I had nested the `fallStart` assertion inside `if has p "lavaTime"`. The
equipment captures record `fallStart` but not `lavaTime`, so for those 14 captures `fallStart` was **not**
compared, although I had written that it was (strict, every update, "runs and jumps included"). That statement
was wrong for the equipment captures; it was true for the hurt captures, which record both.
Root's fix (`../root-review/strict-fall/`: an independent `if has p "fallStart"`) is adopted byte for byte:
`HurtReplay.lean` is now `baef7090…`; the earlier driver is kept as `HurtReplay-r4-driver-43e408c0.lean`.
Built from the same frozen closure into `replay-strict/` (executable `805b1042…`, 1,179 frozen inputs verified
before elaboration and after link). Baseline of the strict driver, all 41 captures
(`client-replay-20261119-160245-47716/`, `replays-strict-all.log`): the same 38 pass and the same 3 are
incomplete at the same places; `fallStart` is now compared in every update of every capture that records it,
the equipment runs and jumps included. No production source changed for this.

## Caller negatives

`negatives.py` on `hurt-frozen-build-r4`: one edit of one frozen source, that module elaborated with its
frozen setup, compiled, linked into the frozen replay, run. A case counts only if it built, linked and failed
at run time with a MISMATCH that differs from what the unedited build prints for that capture.
**First run (driver `43e408c0…`): 38 cases, all built and linked; 37 rejected at run time, 1 SURVIVED** (`caller-negatives/results.json`,
`negatives-run-1.log`; the run finished after I had stopped). Rejected, by group: life clamped before the sound
(caller and prefix, life 0 against −17; lava, 0 against −50); the sound draw dropped, not called, called twice;
knockback with a shield, without one, flag not passed; voice variant, pitch, silent voice; sound state not
committed, style stream reset every update (audio on and off), slots reset every update, instance references
restarted, NPC style sample not counted; blood after a lethal hit, blood lifecycle; lava sound, blood
allocation, direction, truncation; fall block not run, horseshoe ignored, horseshoe protecting before the first
update, limit one tile short / long, immunity not aged, fall knockback, landing keeping the old `fallStart`;
NPC hit sound draw dropped, wrong type, gates not passed to the NPC phase.
**SURVIVED in the first run: `jump-does-not-move-fallstart`** (the `jump > 0` branch of the fall block removed):
that executable passes all 72 updates of `equip_jump_bare`. Cause: the comparator blind spot above, found and
verified by Root — not an unreachable branch and not inlining, as I had left open.
**Second runtime attempt with the strict driver** (`relink-negatives-strict.py`, `caller-negatives-strict-driver/`,
`negatives-strict-run.log`): nothing recompiled; each case's same mutant object (hash checked before and after)
is linked with `replay-strict/Replay.o` and run on the strict baseline's captures. 38 of 38 are rejected; the
former survivor at update 6 (`fallStart: Lean 563, original 562`), the other 37 with the same first difference
class as before. This is an additional result: the first run's executable did not catch that fault.

## Backend (separate from the model)

The replays do not execute `native/desktop.c`. Its wrapper is checked on its own in `backend/`:
`wrapper_test.c` includes the real `native/desktop.c` (`a0377d4d…`), opens the window and audio device with
master volume 0, loads the sounds from the installed Content and calls `terria_original_tile_hit_sound` as the
window does, tracing LoadSoundAlias / PlaySound / StopSound / UnloadSoundAlias by alias identity. 30 checks
pass (`backend/run.log`): the nine assets decode; male: empty slot → new instance played, same variation again
→ old one stopped and released then a new one, another variation and the female slots untouched; default
voice twice → two instances, no stop; NPCHit1 replaces, NPCDeath1 overlaps; unknown sounds are an error.
My first version compared buffer addresses and failed for that reason (`run-attempt1-pointer-identity.log`).
GUI, by Root on the frozen r4 candidate (`root-gui/observation.json` and screenshots, executable
`94fab190…`): life 500 → 473, the red 27, knockback and blood particles seen; inputs unchanged, the game
closed. Not done by anyone: listening to the sound, F5 / export, the lethal continuation.

## Open, and still mine

1. **Lethal hits end at the sound point here.** KillMe's own dust, sound order, drops, gravestone and respawn
   in a visible pool are package 1b. The lethal captures already hold the complete original updates
   (`SetLanguage(1)` in the fixture; Root asked for the real language initialisation in 1b).
   A lethal fall goes through the existing generic death (`.died .fall`), unverified.
2. **Natural spawner boundaries**: `hurt2_contact_twice` (update 46) and the superseded runs in
   `superseded-spawner-boundary*/` (updates 38, 46). Not shortened, not counted as passed.
3. **Equipment luck in `SpawnNPC`** (the two horseshoe captures, update 43).
4. **Sounds from strikes by the player** (NPCHit / NPCDeath of each enemy after a melee hit) still draw no pitch
   with audio on and do not advance `SoundStyle._random`; the same holds for item use sounds and any other
   `PlaySound(LegacySoundStyle, …)` site. Only the NPC-struck-by-NPC path is done. No native melee capture
   with audio on exists yet.
5. An NPC that walks into lava: the lava's strike on the NPC is unported (`superseded-npc-in-lava/`).
6. Expert / master damage factors in the contact, frost / bone / mount / werewolf hurt variants, stoned:
   boundaries or unreachable, not exercised.
7. `Record.blinked` has no consumer (the eye is not drawn).
8. (closed) The `jump > 0` branch of the fall block is now distinguished by the strict driver.

Findings written while working: `FINDING-npc-strike-audio.md` (fixed for NPC-on-NPC here),
`FINDING-fallstart-on-landing.md` (fixed here).
