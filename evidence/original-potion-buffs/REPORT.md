# OriginalPotionBuffs — report (G04 leaf, not integrated)

Formal source/hashes: `source-sha256.json`; evidence binding: `RELEASE.json`; API: `INTERFACE.md`; CIL notes:
`NOTES.md`.

## What was transcribed
`Lean4Terria/OriginalPotionBuffs.lean`: `Player.AddBuff` (immunity, `AddBuff_DetermineBuffTimeToAdd` with the
potion-station ×1.2f, then the released `OriginalHealingPotions.addBuffChain` = TryUpdatingExisting +
ActuallyTryToAdd), the `UpdateBuffs` timer and effect branches of 22 buffs (Obsidian Skin, Regeneration, Swiftness,
Gills, Ironskin, Mana Regeneration, Magic Power, Featherfall, Spelunker, Invisibility, Shine, Night Owl, Battle,
Thorns, Water Walking, Archery, Hunter, Gravitation, Cursed, On Fire!, Mining, Flipper) with the tail (luck sync,
lava opacity), the `ResetEffects` part for those fields incl. `ResizeHitbox`, the `Player.Update` buffImmune clear,
expiry loop (released `OriginalCandleBuffs.clearExpired`) and immunity loop, and the `ItemCheck` use state machine
for buff potions (start, animation, TurnToAir, release latch, use-frame AddBuff + ApplyItemTime, consumption).
Anything else is an explicit `OutOfScope`.

## Native comparison (shipped Mono 6.13, APFS-cloned private copies, sandbox, unpatched Terraria.exe)
`PotionBuffProbe.cs` calls the real `ResetEffects`, `UpdateBuffs(0)`, `DelBuff`, `ItemCheck`, `AddBuff`; Lighting
uses a recording `ILightingEngine` (real `Lighting.AddLight`). Families: `drink` (potion held, scripted
`controlUseItem`), `tick` (buff ticking/expiry, Cursed/On Fire!/Obsidian Skin), `addbuff` (direct real AddBuff on
random — often full — bars of any of the 400 buff types, immunity, quiet, potion station), `fulldrink` (one real
ItemCheck on a 40–44-slot bar). Main.rand reseeded per case. Install/save hashes unchanged in every run.

| corpus | arch | frames | AddBuff calls | full-bar drinks | failures |
|---|---|---|---|---|---|
| mono-arm64-ysjavfb4 (seed 20261120, 540 cases) | arm64 | 20335 | 603 | 60 | 0 |
| mono-x86_64-ynjds4ni (same) | x86_64 | 20335 | 603 | 60 | 0 |
| mono-arm64-540wvhk2 (seed 4242, 270 cases) | arm64 | 9747 | 284 | 30 | 0 |
| mono-x86_64-ffh_j99b (same) | x86_64 | 9747 | 284 | 30 | 0 |

x86_64 corpora are byte-identical to arm64. Each frame compares bit-for-bit: all `Stats` fields after UpdateBuffs
(floats by bits, full buffImmune list), the light requests, the 44 slots after UpdateBuffs / after the cleanup loops /
after ItemCheck, the use state and held item; plus the native tables (Main.debuff, BuffID.Sets entries, item
SetDefaults facts, environment) — 32 header facts. Coverage (seed 20261120): 290 drinks through ItemCheck,
inserts 357 / refreshes 437 / full-bar evictions 100, 631 expiry frames, 27 Obsidian-Skin deletions of On Fire!,
439 consumptions, 117 TurnToAir, 870 Cursed-blocked presses, 3893 Shine lights (436 paused frames), 154
potion-station extensions, 59 immune ignores, 114 quiet calls; every in-scope buff drunk and ticked. 0 native errors.

## Negative controls (`negatives.py`, `negatives.ndjson`, `negatives-run1/`)
40 compiled, linked single-edit mutants (effects, Shine light, timer, tail, reset, cleanup loops, AddBuff,
ItemCheck), replayed on both seed-20261120 corpora: **40 detected, 0 survived, 0 build failures.**

## Bug found during validation
ResetEffects' `ResizeHitbox` (non-42 heights shift Y before the Shine light) — missing in the first transcription.

## Builds
`build.py` (released-leaf recipe, `-L <toolchain>/lib`, pinned closure of 20 formal sources). Evidence build:
**build-r9**, built from the formal sources only (no fallback copies); its ReplayPotion executable is byte-identical
to build-r8 (14c146fd…), and its replays of all four corpora are byte-identical to build-r8's.
Storage incident (2026-11-20): iCloud "Optimize Storage" evicted repo files to `dataless` (reads block).
build-r1…r8 and build-base used build-r1/src copies of the two evicted pinned sources (OriginalPlayerHurtText,
OriginalPlayerHurtEffects), checked against their pins but byte-copied; after `brctl download` both formal files are
local again and equal the pins, and build-r9 shows the outputs did not change (all pinned units of build-base equal
build-r9's). Root's rule since then: fallback copies are `cp -c -p` clones with source and sha256 recorded
(build.py `mirroredDataless`; safeio `runtimeconfig-source.json`, also in `capture.json`). The four corpus run
directories carry a post-hoc `runtimeconfig-record.json`: the runtimeconfig copy csc used there has the shared
file's hash e901732d…. Mutants reuse build-base's pinned objects (hash-checked APFS clones). Failed builds r2–r7
and the feasibility runs are kept.

## Not in this leaf
Other buffs, multiplayer, expert scaling, mounts/grapple, equipment immunities, sound requests, dust and the
ItemCheck `Main.rand` draws, the buff bar UI, Main's session wiring.
