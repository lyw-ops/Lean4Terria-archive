# Ordinary surface night spawn selection — report

2026-11-19, Claude session, Root assignment `forest-desktop-integration/claude-surface-night-next.txt`.
New formal file only: `Lean4Terria/OriginalSurfaceNightSpawn.lean` (imports only `Init`). No
existing source, shared Lake, install, save or memory was touched; nothing committed. The released
`OriginalForestSpawn` / `OriginalLuck` were not edited (the replay driver imports a frozen copy).
Interface: `INTERFACE.md`.

Source hashes: early interface `8f766723…` (given to Main), released `e84a84eb…`. The only change between the two:
`select` became `private` and its doc names its precondition (see the equivalent mutant below).

## Original source and gate order
Current desktop `d52c7ea7…3e0`, CIL dumped from a physical private copy. `SpawnAnNPC`, `GetZombieSettings`,
`GetGnomeChance`, `CheckToSpawnUndergroundFairy` and `CheckToSpawnUndergroundGnomes` come from
`../original-spawn-luck/dump-9vsft6_v/il`; `NPC.NewNPC` and the slot helpers from `dump-gncha3g8/il`.
Per-method hashes are in RELEASE.json.

How the order was established:
- `tools/night_reach.py` runs constant propagation over `SpawnAnNPC` with the night / forest statics fixed and everything else unknown. That leaves 3,258 reachable instructions, which were read in full.
- At night with a surface tile the chain is: IL_45d5 meteor / DD2, IL_4630 snow moon, IL_5de5 pumpkin moon, IL_7066 eclipse (day only), IL_747f fairy check, IL_74f1 night living-tree gnome, IL_75ac gnome check, then tile / wall / zone branches, then IL_96af surface. Graveyard, snow zone and hardmode come next; the outer-third flag and `AnyDanger` are only used by hardmode. IL_98c1 then jumps straight to IL_aa39, skipping the whole daytime surface block.

Facts the old zero-luck helper (`OriginalForestNightSpawn`) missed or got wrong:
- The two IL_b0a2/IL_b0ec draws are `RollOnlyBadLuck(300)`, not plain `Next(300)`.
- The fairy check spends `RollLuck(500)` when `fairyLog` is set.
- The night living-tree gnome rolls `RollLuck(30)`, then `CountNPCS(624)`, then `Next(3)`.
- Night gnomes still require wall 2, 63 or 196–199.
- Firefly order is: wind, grass, rain, `Next(fireFlyChance)`, then the surface test. Each firefly birth precedes the next multiple roll.
- Halloween 301 (`Next(12)`), pumpkin eyes `Next(317,319)`, Halloween zombies `Next(319,322)` and Christmas zombies `Next(331,333)` exist.
- Ice / snow tiles (or 162) give 161, or 431 when armed, expert and `Next(2)==0`.
- Rain zombies: on `Next(2)`, `Next(3)!=0` gives 223; otherwise `Next(2)` picks −54 or −55.
- Torch zombie: denominator from `playerHasStartingHealth = !(statLifeMax > 100)`; armed variant 591.
- Expert armed zombies 430/432‥436 apply to families other than 1.
- A small Demon Eye is a separate `SpawnNPC` before the base eye.
- `GetZombieSettings` has extra Skyblock `lowTiles` draws (boundary).

## Native evidence (real unmodified methods; inputs declared, outputs only compared)
- **`capture-d_knli12`**: 2,400 real `SpawnAnNPC` calls at night, each on a Spawner prepared by the real `SetSpawnFlags` + `SetSpawnFlagsForChosenTile`. The random state after those two calls is recorded as the declared entry state.
- **Ranges covered:**
  - luck: 0, ±0.05, ±0.5, ±1;
  - all 8 moon phases;
  - rain, wind (too windy or calm), Halloween, Christmas, expert, `fairyLog`;
  - starting life 100 / 140 and 1–8 active players;
  - tiles 0, 1, 2, 477, 109, 492, 147, 161, 162;
  - walls 0, 2, 5, 63, 196, 199;
  - living tree yes / no;
  - ground at y=150 and y=180 (the gnome depth band);
  - firefly chance and multiple equal or different.
- **Births**: 57 distinct netIDs, including fireflies 355/358, all eye variants and small+base pairs, every zombie family with small / big / armed / torch / rain / ice / holiday variants, 301, and gnome 624 (55).
- **Draws**: 1,790 cases with luck ≠ 0, 230 new-moon second eye rolls.
- **`GetZombieSettings`**: 60 direct calls covering life 99/100/101/140/400 × 1–9 players.

The independent replay `ReplayNight.lean` starts each case from the declared entry state, makes the single entry draw, and runs `surfaceNight` with Ops backed by the released stream and luck wrappers. It compares every birth (netID, call coordinates, ai2, slot order), "no Stop", and the final table plus cursor. Result: **7,380 checks, 0 mismatches**. So for all these types `NewNPC` drew nothing, and with these fixtures the only draw before IL_45d5 is `Next(7)`.

## Failure history (kept)
- `capture-first.log` / `-second` / `-third`: bare-host fixtures, none of them model failures:
  - `NewNPC` needs `Main.projectile` and `Main.player` entries populated.
  - The living-tree player tile was one row off.
- `capture-third`: after about 184 births no more spawns. `NPC.NewNPC` → `GetAvailableNPCSlot` skips slots with `NPC.spawnSlotProtected` > 0, and every birth sets that counter to 2; the counter is aged elsewhere each frame. The probe now resets the counters per case as a declared fixture. **Allocator fact for Main.**
- `replay-first.log`: 201 mismatches, all in my probe's recorded "bottom" (integer `width/2`; `set_Bottom` uses `width/2f`). The driver now compares the call coordinates recovered as `position + (width/2f, height)`.
- Negatives, first run (corpus `capture-lpqw407q`, source `8f766723…`): 35 compiled and linked mutants, 0 build failures. 32 detected, 3 survived:
  - `firefly-surface-before-draw`: `select` was public; it is now private, and the mutant is equivalent with proof.
  - `firefly-multiple-uses-chance`: no case had chance ≠ multiple with fireflies.
  - `gnome-wall-no-63`: no gnome case had wall 63 in the depth band.
- Negatives, final run (corpus `capture-d_knli12`, source `e84a84eb…`): **34 detected, 1 equivalent, 0 survived**. All attempts are in `negative-attempts.ndjson`.
- The earlier spawn-luck `nocturnal-plain-next` SURVIVED record is unchanged. The friendly nocturnal site IL_34e4 is outside this non-friendly leaf, and no new case here reaches it.

## Boundaries left to the caller / other work
- Day, below-surface tiles, friendly and dungeon spawns are not handled by this leaf.
- These are typed `Stop`s: hardmode, blood moon, snow / pumpkin moons, eclipse, remix, tenth-anniversary world, Skyblock lowTiles, graveyard, meteor, snow / jungle / temple zones, OOA and sandstorm zones, the corruption zone, mushroom / jungle / hive / temple / crimson / corruption tiles, and hive wall 86.
- The fairy spawn is a `Stop`; it cannot be reached on the surface.
- Main owns: the real `Spawner.SpawnNPC` / `NewNPC` allocator (including `spawnSlotProtected` ageing), the actors and AI of the born NPCs, `TargetClosest`, NPC counts, the luck producers, and the shared caller and scene acceptance. This leaf is not whole-game completion.
