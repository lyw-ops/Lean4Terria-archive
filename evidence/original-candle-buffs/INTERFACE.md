# Candle caller interface

Production file: `Lean4Terria/OriginalCandleBuffs.lean`. No state is loaded from
native output. The caller supplies ordinary world tiles, selected item, and the
existing Buff arrays. `OriginalPlayerBuffBar.priorityBuffs` also includes the
checked WaterCandle, PeaceCandle, ShadowCandle language keys and flags.

1. In the **existing** 169×124 SceneMetrics zone scan, accumulate
   `counts := counts.addTile tile.active tile.type tile.frameX`, starting with
   `({} : OriginalCandleBuffs.Counts)`. Skip null tiles, or pass `active=false`.
   Counts are reset for each scene scan; a switched-off tile must not retain its
   previous count. The native box is x offsets [-84,84], y [-62,61], clamped to
   the world by the existing scene geometry.
2. Finish that scan with `zones := counts.zones.withHeld selectedItemType`.
   This reproduces CalculateZones followed by SceneMetrics.AddPlayerEffects.
   Keep these final three flags in the same scene snapshot used for player
   biome zones and spawning. The held item is the selected inventory item at
   scan time, not an arbitrary carried item.
   **Do this only when the scene cache is actually scanned.** The Root's current
   abstraction scans at step end, so use that step-end selected item there and
   reuse the stored zones at the following player update. Do not OR the current
   hotkey selection into cached flags immediately before Buff refresh.
3. At the local player's UpdateBiomes phase, copy the same flags to the Player
   ZoneWaterCandle/PeaceCandle/ShadowCandle bits used by the Spawner. Native
   Player.Update does this at IL_0b07, before the dead/ghost early return.
4. For a living player, **after ResetEffects and before normal UpdateBuffs**:

   ```lean
   let slots ← OriginalCandleBuffs.refresh
     { types := health.buffType, times := health.buffTime }
     { zones := zones, localPlayer := true, immune := previousBuffImmune }
   -- Replace only the caller's Buff type/time arrays with slots.types/slots.times.
   ```

   Adapt the two Health field names to the caller. The input immunity array is
   optional when the caller has no immunities; out-of-range entries mean false.
   It represents the prior effects' immunities: native clears buffImmune **after
   this refresh**, before UpdateBuffs establishes the new effects' immunities.
   Refresh does not decrement timers or evaluate other Buff effects and has no
   RNG argument or RNG operation. It inserts 86, then 157, then 350 with time2,
   or keeps an existing longer timer. Full slots use native non-debuff eviction.
5. Run the caller's normal Buff effects/timer phase exactly once. Normal candle
   timers are now1. Keep the existing expired-slot cleanup if it is already
   native-equivalent. Otherwise `OriginalCandleBuffs.clearExpired slots` supplies
   Player.Update IL_23c5..2406 cleanup; do not run both cleanups. `Slots.remove`
   reproduces the unusual native compaction that leaves slot43 in place.
6. Pass the resulting arrays to the existing BuffBar. All three candles have
   `debuff=true`, `noTime=false`; time1/2 omit the timer via the ordinary `>2`
   draw condition. Their icons are not right-click cancelable. Do not replace
   `noTime` with true: a declared long timer must still be drawn.

Dead players do not reach candle refresh: native Update IL_0b47 calls UpdateDead
and returns before ResetEffects/refresh/normal UpdateBuffs. This module does not
replace the caller's UpdateDead behavior or make candle Buffs persistent.

## Original scene cache clock

`Player.get_SceneMetrics` returns `Main.PlayerSceneMetrics`, whose getter simply
returns `_playerSceneMetrics`; neither getter scans. Normal `Main.UpdateSceneMetrics`
passes the local player as `PerspectivePlayer`, so its Scan runs AddPlayerEffects.
The same-name `Player.UpdateSceneMetrics` supplies no PerspectivePlayer; it is
used for separate-camera and black-fade movement handling and does not apply held
items itself. The original Scan early returns when both GameUpdateCount and center
match its last scan, before AddPlayerEffects can run. Actual cache tests confirm
same-tick hand changes retain old flags, and null PerspectivePlayer excludes held
items on a new scan.

Normal client scene scans are called through Lighting: LightingEngine.ProcessArea
calls Main.UpdateSceneMetrics only in its state1 pass; state0/2/3 do not. Legacy
lighting and black-fade have their own call sites. The Root currently uses one
step-end scan; this abstraction does not reproduce the full native Lighting scan
clock. That limitation must remain explicit for switching held items and moving
across candle boundaries. This task supplies the pure scan substeps and cache
evidence, not a replacement Lighting state machine.

## Spawner substeps

* At GetSpawnRate IL_0892..08e3 call `spawnFactors zones {rate, maximum}`. Then
  apply `waterSkyFactor zones player.position.y worldSurface result.rate` at
  IL_08e4..091e. Keep the original later effects and final clamps in their order.
  Water and Peace together skip the first multipliers, while the water/sky test
  still applies regardless of Peace. Rates use Double; maximum uses Single.
* In SetSpawnFlags, first derive noWorms from house walls, noGroundWorms from AFK,
  and townNPCs from the Player. Then `shadowSpawnFlags zones flags` at its final
  IL_03c2..03de clears all three. Do not OR AFK back in after this reset.
* At SetSpawnFlagsForChosenTile IL_0000..0016, `flags.forChosenTile skyMob` sets
  noWorms when `!skyMob && flags.noGroundWorms`; it uses the stored flag after
  Shadow's reset. Other GetSpawnRate branches may independently set noWorms;
  preserve those branches rather than treating this helper as the full Spawner.

The module does not perform a second world scan, process all other environmental
Buffs (campfire87, star bottle158, etc.), implement non-candle Buff effects, or
implement multiplayer messages. The root owns scene/player/session integration
and the independent full Session/GUI acceptance.

Later Peace reads in GetSpawnRate IL_0c8b/0d37/0de1 require Graveyard and town
counts1/2/≥3; their conditions/numbers are documented in REPORT.md. Root's current
ForestSpawn.offFlags explicitly rejects Graveyard, so this is a declared support
boundary. No additional Peace RNG is needed on the supported non-Graveyard path.

The scene selectedItemType must be inventory[Player.get_selectedItem()].type.
It must not unconditionally prefer Main.mouseItem: SelectedItemState can defer a
selection while UsingOrReusingItem or ItemTime is active. The separate selected
item state-machine subtask owns that upstream input; these candle tests declare
the effective selected inventory item at scan time.
