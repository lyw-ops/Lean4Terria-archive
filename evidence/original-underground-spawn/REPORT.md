# Ordinary underground spawn selection — report

2026-11-20, Claude leaf session, Main A request L4 (`forest-desktop-integration/claude-next-packages.txt`,
"MAIN → ROOT LEAF REQUESTS"). New formal file only: `Lean4Terria/OriginalUndergroundSpawn.lean`
(imports only the released `OriginalSurfaceNightSpawn`). No shared source, shared Lake, install, save or
memory was touched; nothing committed. Released dependencies are used through frozen `cp -c -p` copies
in `frozen-deps/` (OriginalForestSpawn 55676f1a, OriginalCandleBuffs, OriginalSurfaceNightSpawn e84a84eb,
OriginalWorld eddd402b). Interface: `INTERFACE.md`.

## Original source and how the order was established

Desktop `d52c7ea7…3e0`. CIL: `../original-spawn-luck/dump-9vsft6_v/il` (SpawnAnNPC and the Spawner helpers)
and `../original-surface-night-spawn/dump-gncha3g8/il/Spawner.SetSpawnFlagsForChosenTile-100679343.il`
(same hash 96622e48… as the release-bound copy, which is iCloud-evicted on this machine). Hashes in RELEASE.json.

- `tools/night_reach.py` (copied from the surface-night leaf, extended with `ARGn=` for `ldarg`) runs constant
  propagation over `SpawnAnNPC` with the pre-hardmode / no-zone statics in `reach-statics.txt`, `surfaceSpawn`
  false, by day and by night, for 50 tile types. Outputs: `reach-*.txt`, `pre-reach.txt` (IL_0000‥IL_45d5).
- Below the surface, IL_462b / IL_5de0 / IL_706d all jump to IL_747c, by day and night. The day/night
  reachable sets differ only in the living-tree gnome wall test (IL_7506) and the eclipse test.
- Tiles whose path differs from dirt (first divergence): 60 (IL_7e81), 225 (IL_82bf), crimson 199/200/203/234/662,
  corruption 23/25/112/163/661, ice 147/161/162 (own cavern branches, transcribed), hallow / 164 / 200 / 22 / 204 /
  226 / 232 only behind hardmode or a zone, 70 only on the surface or in hardmode → ordinary here.
- Read in full: IL_747c … IL_d046, `CheckToSpawnUndergroundFairy`, `CheckToSpawnUndergroundGnomes`,
  `GetGnomeChance`, `GetBasicSlimeToSpawn`, `CheckToSpawnRockGolem` (false before hardmode, no draw),
  `CheckToSpawnSpider`, `Spawner.SpawnNPC`, `SetSpawnFlags` (offensiveToTim, ZoneShadowCandle, noWorms),
  `SetSpawnFlagsForChosenTile` (all of it).

## SetSpawnFlagsForChosenTile IL_0319 (Main A's night_zombie_contact stop)

IL_0312: for `rockLayer < y < UnderworldLayer` (dontStarve off) and neither `ZoneDungeon` nor `invaders`:
`Next(3) == 0` → `r = Next(5, 15)`; if `x - r ≥ 0 && x + r < maxTilesX`, cells `x-r ≤ i < x+r`,
`y-r ≤ j < y+r` with wall 62 set `spawnSpider` (no y bound check, no early exit); otherwise (`Next(3) != 0`)
only the player's tile wall is tested. Nothing else in the method draws for such a tile (the desert scan needs
`y < rockLayer`). `spawnSpider` (or wall 62 at the tile) is read only at SpawnAnNPC IL_1094 → spider branch
(IL_107e…IL_11c9: Stylist 354 / Wall Creeper 164), before IL_45d5. Both are entries of the module
(`spiderScan`, `spiderBranch`).

## Facts worth knowing

- The cavern layer: `Next(60)` → 217; giant worm `Next(100)`; `Next(10)` → mother slime 16 / black -6 (ice: 184);
  `Next(4)` → black -6 (ice: 184); then `Next(2)`: either bats (49, ice tiles 150) or the rare chain:
  skeleton merchant (Next(35), once), Nymph 195 (Next(80)), Tim 45 (deep half; Next(200) or offensiveToTim
  Next(50)), marble 481, granite 483 / 482, Halloween ghost 316, undead miner 44, ice 185 / 167,
  `NPC.cavernMonsterType[Next(2), Next(3)]`, Halloween 322‥324, expert armed skeletons, the four skeleton
  families (21 / 201 / 202 / 203 with their small / big forms).
- **Original quirk:** IL_ca32 tests `Next(4) != 0` three times on one value: 450 and 451 are unreachable.
- **Caller fact:** native `NPCID.FromNetId` is 1 for −10…−3 and 1, so `Spawner.SpawnNPC`'s pinky
  `RollLuck(180)` also applies to Black Slime −6 (3,957 births in the corpus, stream exact).
  `OriginalForestSpawn.spawnOne` misses −6 / −5 / −4.
- `NewNPC(453)` (Skeleton Merchant) runs `GiveTownUniqueDataToNPCsThatNeedIt`; it needs `TownNPCProfiles`
  constructed (the bare host built it once with `dedServ` set: fixture, `capture-second.log` shows the crash
  before that); it drew nothing from the stream in 154 births.
- `Main.UnderworldLayer == maxTilesY − 200` (checked in every case).

## Native evidence (real unmodified methods; inputs declared, outputs only compared)

`UndergroundProbe.cs` on a physical private copy (sandboxed, installed binaries hashed before / after):
`SetSpawnFlags(player)`, then the stream state "pre", `SetSpawnFlagsForChosenTile`, the state "entry", then
`SpawnAnNPC(x, y, tileType, wallType, false, 0)` in a 400×1200 world (surface 300, rock 420).

Final corpus `capture-pqyjnmem/native.json`: **47,000 calls** — 6,000 mixed cases (all layers incl.
underworld rows, boundary tiles / walls, spider walls, marble / granite tiles, pre-placed 453 / 480 / 483 /
354 / 624, robes / wizard hat, Shadow Candle, house wall, living-tree wall), 24,000 fairy / gnome depth-band
cases (fairyLog on), 12,000 ordinary cavern cases, 5,000 spider-scan edge cases. Cavern monster tables come
from the real `NPC.SetWorldSpecificMonstersByWorldID` under declared world ids.
Coverage: dirt day 11,022 / night 11,073, cavern day 11,940 / night 12,051, luck ≠ 0 in 30,827; 62 distinct
birth net IDs including fairies 583/584/585 (39), gnome 624 (837), Stylist 354, Wall Creeper 164, Tim 45,
Nymph 195, skeleton merchant 453, marble 481, granite 482/483, 449/452, Halloween 316/322‥324, all skeleton
forms, cavern monsters 494‥506; 914 boundary cases of 6 kinds.

`ReplayUnderground.lean` starts each case at the declared entry state, makes the `Next(7)` entry draw,
`spiderBranch` or `underground`, with `Ops` from the frozen released stream / luck wrappers and the native
FromNetId table. It compares births (netID, Bottom bits, ai2, target, slot order) and the final table + cursor;
for marble-free scans below the rock layer it runs `spiderScan` from "pre" and compares `spawnSpider` and
the entry state; for boundary cases it checks the boundary's condition on the declared inputs and that the
model's draws are a prefix of the original's. **Result: 343,364 checks, 0 mismatches** (`replay-fourth.log`).

## Main A's natural cases (the close criterion)

`Update49.lean` rebuilds the attempt from the run's world file (+ the scenario's tile fixture, checked against
the native start dump cell by cell), the player row, the NPCs of the previous update, the previous update's
SpawnNPC stream, and the original's static tables (read by the probe). The FROZEN released ForestSpawn runs
the attempt to its stop; the new module continues; compared with the original's new slot and its SpawnNPC
stream at the end of the update:

- **night_surface_spawn, update 49** (`update49-second.log`): frozen stop `IL_4635: night` after 59 draws,
  tile (1895, 343) dirt layer; the leaf draws fairy RollLuck(500), gnome RollLuck(10), Next(8), Next(13),
  Next(13), worm Next(50), slime Next(5), Next(2), pinky RollLuck(180) → **netID 1 born; stream table and
  cursor 24 equal**.
- **night_zombie_contact, update 38** (`update38-zombie-first.log`): frozen stop `SetSpawnFlagsForChosenTile
  IL_0319` after 118 draws, tile (3239, 518) cavern; `spiderScan` (Next(3) = 2 → player tile), the pre-IL_45d5
  bridge (Next(7), Old Shaking Chest RollLuck(20)), then the cavern chain to granite → **netID 483 born; stream
  table and cursor 7 equal**. The bridge (Next(7) … RollLuck(20)) is driver code in the frozen spawnAnNPC's
  order, not part of the module.

## Negative controls

`negatives.py`: 50 compiled mutants of the real source, each a full private build linked into
`ReplayUnderground`. First run (`controls/first`, 6,000-case corpus): 46 detected, 4 survived —
`fairy-band-rock`, `nymph-next70` (too few rare rolls), `spider-scan-inclusive` (no wall 62 on the scan edge),
`gnome-no-daywall` (equivalent, below). The corpus was then extended with the three focus batches.
Final run on the 47,000-case corpus (`controls/final`, `negatives-final.log`): **49 detected, 1 equivalent,
0 survived** (the three coverage survivors are now detected). All 100 attempts: `negative-attempts.ndjson`.

Equivalent: `gnome-no-daywall` — IL_00a6 rejects wall ≤ 0 by day after every draw; `Tile.wall` is unsigned, so
that is wall 0, which the following wall-set test (2, 63, 196‥199) also rejects.

## Failure history (kept)

- `capture-first.log`: `Main.worldID` is a property over the world file data (probe fixed).
- `capture-second.log` (`capture-28k9dgn_`): 11 cases crashed in `NewNPC(453)` (TownNPCProfiles assets) —
  fixture fixed in `capture-third`.
- `capture-fourth.log`: `FromNetId` throws for some ids (probe catches them now).
- `replay-first … fourth`: 0 mismatches each (6,000 / 6,000 / 42,000 / 47,000 cases).

## Boundaries left to the caller / other work

Typed stops: hardmode, remix, tenth-anniversary, blood moon, eclipse, Skyblock, every biome zone, OOA,
sandstorm, spawnFriendly, jungle tile 60, hive tile 225, hive wall 86, crimson / corruption tiles, the underworld
rows. Water below the surface stops in the caller before IL_45d5 (IL_1cd1 / IL_1f3d). The caller owns the
allocator (`NewNPC`, `spawnSlotProtected`), the actors and AI of every born NPC (many are new: worms, bats,
skeletons, Tim, marble / granite, fairies, gnomes, spiders …), `TargetClosest`, `NPC.cavernMonsterType` per world,
offensiveToTim, and the shared caller. This leaf is not whole-game completion.
