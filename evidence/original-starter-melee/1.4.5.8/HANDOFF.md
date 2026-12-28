# Starter melee: Copper Shortsword (3507) and Wooden Sword (24), Terraria 1.4.5.8 Classic: handoff

## New repo files (no shared source touched)
* `Lean4Terria/OriginalStarterMelee.lean`: weapons, the `ItemCheck` frame, the held item, the swing hitbox, the stab
  projectile, and NPC hits (crit, `DamageVar`, defense, knockback, cooldown/immunity, `Main.rand` draws).
* `Lean4Terria/OriginalStarterMelee/LineOfSight.lean`: vanilla `Collision.CanHit`, `Collision.CanHitLine`,
  `Player.CanHit`, `Projectile.CanHitWithMeleeWeapon` (details and its own 8199-case differential:
  `line-of-sight/HANDOFF.md`).

Both compile against the current `.lake/build` through the symlink farm `build/` (`replay.sh`). `.lake/build` is not
written. To integrate, add both modules to the library roots / `Lean4Terria.lean` (the user does this).

## Verification (all vanilla 1.4.5.8 `TerrariaServer.exe` code, private Mono host, isolated save dir)
| what | result |
|---|---|
| `replay.sh`: Lean replay of 57 native traces (28 input traces without NPCs + 29 slime-fixture traces, 16 573 frames) | **255 589 / 255 589 checks agree**: 907 uses, 192 NPC hits, 7 crits, 2 kills |
| `line-of-sight/replay.sh` | **8 199 / 8 199** |
| `replay.sh --mutants` (17 single-detail mutants of the module) | **17 / 17 caught** (`mutant-results.txt`) |
| two full native runs (`native/run.sh` ×2) | 60 output files byte-identical (`native/work/determinism.txt`) |
| real save dir `~/Library/Application Support/Terraria` | no file newer than the runs (`native/work/real-saves-check.txt`) |

Compared every frame (bit-exact for floats): direction, itemAnimation/Max, itemTime/Max, releaseUseItem, attackCD,
itemRotation, itemLocation, composite front arm (enabled/stretch/rotation), the melee hitbox, meleeNPCHitCooldown. For the
stab after spawn and after every projectile stage: active, position, velocity, size, timeLeft, ai[0], rotation, alpha,
direction, spriteDirection, damage, knockBack. For the NPC after every hit: life, velocity, immune[player]. Also
the `UpdatePlayers` and `UpdateProjectiles` streams: the module's generator after each stage must equal vanilla's
end-of-stage state (kill frames: equal after the extra `checkDead`/loot draws). The Lean state is carried
across frames (never reset from the trace); per frame the harness supplies only the inputs (see `lean/MeleeReplay.lean` doc).

### Native scenarios (`native/melee_capture.py`, `native/melee_npc.py`)
Both weapons: tap right/left, hold 60 (no auto-reuse: one use), release and press again during/after the use, aim
up/down/diagonals, mouse exactly on the player's center and 1 px either side, mouse 2000-3000 px away, turning with the
movement keys mid-use, walking while attacking, jumping while attacking, and hold with `Main.SettingsEnabled_AutoReuseAllItems`
= true (the client option; default false everywhere else).
Slime fixture (Blue Slime, life 25 / def 2 / kbResist 1, vanilla AI): close taps/hold, behind the player, reach edges
(sword: center offset 58 px hits, 66 and 74 miss; stab: 40/48/56 hit, 64/72 miss, aimed up hits), wall of stone between
(stab blocked by line of sight), kills, immovable (kbResist 0) multi-hit runs, and 4000-frame auto-reuse runs with contact
damage 0 for the 4 % crits. In two 2000-frame runs with contact damage the slime kills the player; the replay stops at that
frame (player death cancels the use and is not part of this module).

### Host patches (`native/tools/patch_drawhitbox.py`, applied to a private copy in `native/host/`)
The dedicated-server assembly skips the client's held-item code. Four small changes make it run the desktop path:
1. `Item.GetDrawHitbox` returns `IngameOptions._GUIHover`, set to the texture frame (32 × 32 for both, read from
   `Item_24.xnb` / `Item_3507.xnb` by `native/tools/xnb_size.py`), instead of `Rectangle.Empty`.
2. `ItemCheck_ApplyUseStyle`: the `if (Main.dedServ) return;` is removed (the server never sets itemLocation/itemRotation).
3. `ItemCheck_GetMeleeHitbox`: client branch (the frame size; also 32 × 32 here).
4. `CombatText.NewText`: `MeasureString` (no fonts on the server) → `Vector2.Zero`. Only the floating text's screen
   position depends on it; its three `Main.rand` draws stay.
New host ops (end of `native/tools/build_host.py`): 81 REG2SF, 82 REGVAL (exact float bits), 83 MELEEBOX
(`ItemCheck_GetMeleeHitbox` by reflection after the frame).

## Vanilla behaviour in short (sources in the module doc)
* Start: `controlUseItem && releaseUseItem && itemAnimation == 0`; `itemAnimation = itemAnimationMax = (int)(useAnimation
  × meleeSpeed)` (20 / 13), then decremented in the same frame (press frame shows 19/20, 12/13). Neither weapon auto-reuses:
  holding gives one use. The auto-reuse-all option (or a glove) sets `releaseUseItem` every frame.
* Wooden Sword (useStyle 1): three phases by `itemAnimation` vs `0.333/0.666 × max` (double compares). The phase sets
  `itemLocation` (frame-size table) and `itemRotation = (anim/max − 0.5)·(−dir)·3.5 − dir·0.3`. The hitbox is the 32 × 32
  frame at itemLocation, widened/raised per phase (first phase reaches behind the player). The sword hits each NPC once
  per swing (`meleeNPCHitCooldown = itemAnimation` at the hit, `attackCD = (int)(max·0.33) = 6`), and `itemTime` stays 0.
  A swing does not turn the player toward the cursor (only the movement keys turn, when `itemAnimation == 0`).
* Copper Shortsword (useStyle 13, noMelee, noUseGraphic): the stab is shot on the press frame (`itemTime = 13`), facing
  the cursor (`ChangeDir`, which mirrors itemLocation/itemRotation/arms). Velocity is `2.1 × (mouse − center)/|…|`, or
  `(dir·2.1, 0)` when the mouse is exactly on the center (which faces left). `itemRotation = atan2(vy·dir, vx·dir)`, and
  the composite front arm stretch follows `1 − (anim % max)/max`. Projectile 938: 18 × 18, two updates per frame,
  `ai[0]++`, re-centred on the owner at `center + v·(ai[0] − 1)` then moved by `v`, killed at `ai[0] = 16` (8 frames),
  `alpha` from `GetLerpValue(0,7)·GetLerpValue(16,12)`. Collides via the hitbox or the line `center → center + 6v`
  (width 10, `CheckAABBvLineCollision`, ported exactly) when `CanHitWithMeleeWeapon` passes. On a hit,
  `npc.immune[owner] = 10` (counted down by the NPC update), so each stab hits a given NPC at most once.
* Hit: `Next(1,101) ≤ meleeCrit (4)` → crit; `DamageVar` = `round_half_even(dmg·(1 + Next(−15,16)·0.01f))`; the stab
  adds `NextVector2FromRectangle` (2 draws); `StrikeNPC`: `max(1, dmg − def/2)`, ×2 when crit; `CombatText` 2 draws (3
  when crit); knockback `kb·kbResist` (soft caps, ×1.4 crit). The normal branch sets `vy = −0.75k·r` and `vx = k·dir·r`.
  When `damage·10 > lifeMax` the knockback is added and capped instead. Hit direction: the player's (sword) or the
  stab's velocity sign (`AutomaticallyChangesDirection`).

## Session / Desktop integration (for the user; shared files untouched)
State to add next to `itemUse`: `melee : OriginalStarterMelee.Use`, the live stabs (`Array Stab`), and a second
generator for the `UpdateProjectiles` stream (vanilla `Main.SwapRandom("UpdateProjectiles")`, seeded like the others
with the world seed).
Per frame, in `State.step` order:
1. Movement: when `horizontalMovement` turns the player (Left xor Right, `canTurn = melee.itemAnimation == 0`), call
   `melee.changeDir owner newDir` with the pre-move position (vanilla `HorizontalMovement → ChangeDir`).
2. After `finishMove` (ItemCheck sees the final position): `melee := melee.beginFrame`, then when the selected stack is
   3507 or 24 (`weaponOf?`), replace the generic `itemUse.advance` with
   `useFrame weapon owner melee controlUseItem mouseWorld npcs (some grid) itemRandom`. `owner` comes from the player
   body; `mouseWorld` is the cursor pixel (`Main.MouseWorld`, not the tile target); `npcs` can be `#[]` until NPCs exist.
   `controlUseItem` is the held mouse button (no tile target is needed for weapons). Keep `itemUse.itemAnimation/itemTime`
   in sync with `melee` if other code reads them (GrabItems uses `itemAnimation > 0`).
3. Push `frame.stab` into the live stabs. Take `frame.random`, `frame.use` and `frame.npcs`.
4. After the NPC update (none yet): `stab.updateFrame owner melee.direction owner.meleeCrit npcs (some grid)
   projectileRandom` for each live stab, and drop inactive ones.
5. Desktop drawing: for the Wooden Sword, draw `Item_24` at `melee.itemLocation` rotated by `melee.itemRotation` while
   `itemAnimation > 0` (vanilla `DrawPlayer_27_HeldItem`, origin at the handle corner, flipped with direction; not ported
   here). For the shortsword, draw `Projectile_938` (32 × 32 texture) at the stab with `rotation`, `alpha`,
   `spriteDirection`, and the player's front arm from `melee.frontArm`.
6. A kill (`Strike.died`) must run the NPC's `checkDead` / loot (not here). Its loot draws come after this module's draws
   in the same stream.

## Boundaries / not covered
* Only the two weapons without bonuses: no prefix, buffs or accessories (meleeSpeed/Damage/Scale and the kb multiplier are
  parameters, but only the default values are verified), `gravDir = 1`, not mounted, not sleeping/sitting, no
  `fullRotation`, Classic difficulty (the Expert knockback threshold `×15` is not modelled).
* Not ported: tile cutting (`ItemCheck_CutTiles`, `Projectile.CutTiles`: grass, pots and vines are not cut), swing
  dust/sounds, `PlayerFrame` (bodyFrame), the hold style drawing, the NPC side (AI, immune countdown, `checkDead`/loot,
  contact damage), PvP, the projectile `ProjLight`/wet code.
* RNG: the host is the dedicated server, so dust and audible-sound draws the desktop client makes (`LegacySoundPlayer`,
  on-screen dust such as slime blood in `HitEffect`) are absent from the traces. The replay positions the module's draws
  as the last draws of their stage, after the stage's other draws. Within this module the draws are exact.
* `AutomaticallyChangesDirection` for 938 and `ownerHitCheckDistance = 1000` are taken from the traces / SetDefaults
  (consistent with every hit direction and the wall case), not from separate IL reading.

## Files
* `native/`: capture workspace. `run.sh` (all captures + checks), `melee_capture.py`, `melee_npc.py`, `item_stats.py`,
  `strike_probe.py` (StrikeNPC draw counts), `export_replay.py` (stream positions), `meleelib.py`, `tools/` (host build,
  patch, xnb reader), `il/` (IL dumps used), `work/` (traces `melee_*.json`, `npc_*.json`, logs, sha256). Other Python
  files are shared helpers inherited from the earlier workspaces.
* `lean/MeleeReplay.lean` (replay), `lean/mutants.sh` + `lean/mutate.py` (negative controls).
* `replay.sh`, `replay-results.txt`, `mutant-results.txt`, `line-of-sight/`.
