# Spawn / luck — caller interface (stable)

Changed formal source: `Lean4Terria/OriginalForestSpawn.lean` (baseline sha `6ed5a7ba…` kept in
`before/`). New formal source: `Lean4Terria/OriginalLuck.lean`. No other file was edited.
Evidence and limits: `REPORT.md`. Desktop 1.4.5.8 `d52c7ea7…3e0`.

## What changed in `OriginalForestSpawn`

1. **Marble / granite.** `TileFlags.near` is replaced by `nearMarble` and `nearGranite`, set exactly
   as `SetSpawnFlagsForChosenTile` IL_006f‥02d1 sets the two Spawner fields (same draws as before).
   The top-of-`SpawnAnNPC` stop "marble or granite nearby" is removed: the only reads of these flags
   (IL_c568, IL_c605) are reachable only with `spawnFriendly`, `ZoneDungeon`, `surfaceSpawn` and
   `underGround` all false (CFG proof: `tools/required_edges.py`), i.e. inside the cavern branch,
   which still stops at `IL_b8a6: cavern enemy branch`. Dungeon, friendly and surface spawns near
   marble/granite now proceed in original order (the two-NPC capture's update 46 spawns Dark Caster 32).
   **No caller change.**

2. **Luck.** `Player.luck` (already a field, default 0) is now honoured for every value:
   - `rollLuck`, `rollBadLuck`, `rollBadLuckExtreme`, `rollOnlyBadLuck`, `rollOnlyBadLuckExtreme`
     transcribe `Terraria.GameContent.Luck` exactly (`NextFloat` = `(float)Sample()` drawn first
     when the sign matches; nested `Next(Next(a,b))` order; `RollOnlyBadLuckExtreme` returns −1
     without a further draw). Draws are logged (`NextFloat()` with the Single bits as result).
   - `GetSpawnRate` IL_0e56‥0e7f: when not friendly, `RollOnlyBadLuckExtreme(50) == 0` gives
     spawnRate·0.85f and maxSpawns·1.15f (Single, truncated). Previously `luck < 0` stopped.
   - IL_34e4 (friendly nocturnal critter roll) now uses `rollBadLuckExtreme`.
   - `run` no longer stops on `luck ≠ 0`.

## What the caller MUST provide: `Player.luck`

`Spawner.SetSpawnFlags` IL_002c copies `Main.player[i].luck`, the value `Player.UpdateLuck`
(`Player.Update` IL_24cb) computed in the SAME update, after `ResetEffects` (IL_2006) and
`UpdateEquips` (IL_248f). Use `OriginalLuck`:

```lean
OriginalLuck.equipmentBonus (isLocal : Bool) (a : Accessories) : Float32
  -- UpdateEquips IL_04f2‥05a3: +0.03 clover, −0.1 wilted clover, −0.1 raven feather,
  -- +0.05 horseshoe, +0.05 lucky coin; local player only; from 0 (ResetEffects IL_0f33)
OriginalLuck.ladyBugLuck (timeLeft goodTime badTime : Int) : Float32   -- 43200 / −10800
OriginalLuck.coinLuckBonus (coinLuck : Float32) : Float32
OriginalLuck.recalculate (f : Factors) : Float32                        -- RecalculateLuck
```

`Factors` = ladyBugLuck, torchLuck, luckPotion, kiteLuckLevel, usedGalaxyPearl, lanternsUp,
hasGardenGnomeNearby, stinky, equipmentBasedLuckBonus, coinLuck, brokenMirrorBadLuck.
The existing `OriginalPlayerEquipment.Effects.equipmentBasedLuckBonus` (horseshoe only today)
can feed `equipmentBasedLuckBonus`; Lucky Coin (855) also sets its flag natively and must add
0.05 (equipment model gap). Main owns the other factors (player/world state): torch luck
(`TryRecalculatingTorchLuck` → `UpdateTorchLuck_ConsumeCountersAndCalculate` on the surface,
fed by the `nearbyTorch` scan), the ladybug timer, coin luck decay, potion/kite/pearl, lantern
night, garden gnome, stinky, broken mirror. Do not default them silently; they are 0 for the
hurt captures' state (forest surface, none present), which is what the private preview used.

Minimal wiring proven privately (mirror only, see REPORT): `OriginalForest.State.spawn` gets
`(luck : Float32 := 0)` and puts it in `Player.luck`; `OriginalSession` passes
`OriginalLuck.recalculate { equipmentBasedLuckBonus := e.equipmentBasedLuckBonus }` from this
update's `equipmentEffects`.
