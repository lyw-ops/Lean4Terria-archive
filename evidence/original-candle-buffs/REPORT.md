# Environmental candle Buffs — desktop 1.4.5.8

The reproduced full-Session failure was native slot0 Buff86/time1 with an empty
Lean array at player3246,566 in
`.lake/forest-desktop-integration/mechanic-hurt/session-3246-566-hly2__j6`.
The independent implementation and comparisons below address the candle path.
Root integration and full-Session/GUI acceptance remain the root's responsibility.

## Confirmed original behavior

Metadata was read by executing installed `Lang.GetBuffName/GetBuffDescription`,
the BuffID constants, Main flag arrays, and BuffID.Sets arrays. The original
desktop Terraria.exe SHA256 is
`d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`.

| ID / key | en-US name | en-US description |
|---|---|---|
| 86 / WaterCandle | Water Candle | Increased monster spawn rate |
| 157 / PeaceCandle | Peace Candle | Decreased monster spawn rate |
| 350 / ShadowCandle | Shadow Candle | Dispels the peace of towns |

All three have Main.debuff=true, buffNoTimeDisplay=false, buffNoSave=false,
persistentBuff=false, TimeLeftDoesNotDecrease=false, additive-time cap0, and
neither difficulty nor potion-station duration extension. Their installed icons
are32×32. Item148/3117/5322 have buffType0, buffTime0, holdStyle1 and createTile
49/372/646; holding them takes the SceneMetrics route rather than an Item buff.

Original source is dumped next to the final capture:
`candles-2ffytyu2/SceneMetrics.ScanTiles-100663649.il`,
`SceneMetrics.CalculateZones-100663652.il`,
`SceneMetrics.AddPlayerEffects-100663654.il`,
`Player.Update-100665742.il`, `Player.UpdateBuffs-100665555.il`, and all
`Player.AddBuff*` / `Player.DelBuff` methods.

* ScanTiles uses the169×124 world-clamped zone box. Only active tiles count;
  IDs49/372/646 and frameX<18 increment their respective counts. Actuation,
  halfBrick, slope, wall, liquid and frameY do not enter the condition.
* CalculateZones IL_03a4..03cc independently sets each flag to count>0. The flags
  and Buff icons do not suppress one another.
* Scan calls AddPlayerEffects after CalculateZones. The selected item types
  148/3117/5322 set the corresponding flag true. This does not change tile counts.
* The local Player.Update calls UpdateBiomes at IL_0b07; UpdateBiomes
  IL_0120..014b copies these flags to the Player zone bits. The dead guard at
  IL_0b47 returns through UpdateDead, before the living player's candle phase.
* After ResetEffects IL_2006, Update IL_2155..21ad calls AddBuff(86,2,false),
  AddBuff(157,2,false), AddBuff(350,2,false), in that source order, local-player
  only. Prior buffImmune entries still apply here. Update IL_225a then clears
  buffImmune, followed by UpdateBuffs IL_2281. Its ordinary timer decrement makes
  refreshed candles time1; Update IL_23c5..2406 removes expired slots. A usual
  time1 candle disappears in the same update after leaving its zone; an existing
  longer timer is not shortened and instead decays normally.
* AddBuff first extends an existing same-ID timer to max(old,2). Otherwise it
  finds the first non-debuff slot; if no empty slot follows it, it removes that
  ordinary Buff and retries. All-debuff full arrays reject a new candle. The
  native DelBuff compacts only slots0..42 and leaves slot43 in place.

## Spawn route, separate from Buffs

`Spawner.SetSpawnFlags-100679335.il` IL_0159..0178 reads the Player zone getters,
not the Buff arrays. This means a correct86 icon alone does not establish correct
spawning; the same final scene flags must reach Player.UpdateBiomes / its caller.
SetSpawnFlags establishes noWorms from house walls at IL_0241 and
noGroundWorms from AFK at IL_0246..0257. Shadow IL_03c2..03df then clears both
and sets the spawner's townNPCs0. Later SetSpawnFlagsForChosenTile IL_0000..0016
sets noWorms when !skyMob && the stored noGroundWorms; it does not re-read AFK.
Thus Shadow clears the AFK-derived restriction too; OR-ing the raw AFK counter
back in after Shadow would be incorrect.

`Spawner.GetSpawnRate-100679338.il` IL_0892..08e3 applies water-without-peace:
rate×0.75 (double then int), maxSpawns×1.5 (float then int); peace-without-water:
rate×1.3, maxSpawns×0.7. Both flags being true suppresses these particular
multipliers, while both icons remain. The following water/sky and later peace
branches still read their flags. A previously matching sampled spawn trajectory
does not prove those flags are equivalent; the caller must inspect the phase's
actual Player bits and spawn inputs. No native outputs are fed into production.

### Later Peace and town branches

The only later Peace reads are GetSpawnRate IL_0c8b,0d37,0de1. They all require
ZoneGraveyard=true, and occur in the ordinary town cases1,2,≥3. A true Peace flag
first draws Next(3): zero follows the graveyard branch; nonzero follows the normal
town branch. Without Peace, graveyard always follows its graveyard branch. Water
does not cancel these later Peace effects.

| Town count | Graveyard branch | Normal town branch |
|---|---|---|
| 1 | rate=trunc(Double(Single(rate))×1.66); Next(9)==1 sets friendly and max×0.6 | Next(3)==1 sets friendly and max×0.6; otherwise rate=trunc(Single(rate)×2) |
| 2 | rate=trunc(Double(Single(rate))×2.33); Next(6)==1 sets friendly and max×0.6 | Next(3)!=0 sets friendly and max×0.6; otherwise rate=trunc(Single(rate)×3) |
| ≥3 | rate=trunc(Single(rate)×3); Next(3)==1 sets friendly and max×0.6 | Classic sets friendly and max×0.6; Expert draws Next(30), sets friendly on nonzero, and still applies max×0.6 |

Every max×0.6 here is trunc(Double(Single(max))×0.6). The town cases set noWorms
true first; town1 additionally skips its remaining logic when Skyblock.lowTiles.
The common guards skip all these town branches for invaders; nighttime
blood/pumpkin/snow moons; daytime eclipse; the evil-zone guard (with infected-seed
exception), Crimson, Meteor, or OldOneArmy. Player.Center.Y/16 beyond the underworld
layer outside the remix starting area takes separate underworld town branches,
which do not read Peace. Exact guards are IL_0aa0..0b3f in the dumped method.

Root confirmed ForestSpawn.offFlags explicitly rejects Graveyard. Therefore these
late Peace branches remain a declared boundary, not an omitted reachable normal
path, and this task does not expand the supported graveyard/town RNG logic.

### Held-item cache and Lighting clock

Player.get_SceneMetrics and Main.get_PlayerSceneMetrics only return the stored
_playerSceneMetrics; they do not scan. Main.UpdateSceneMetrics IL_009c..009f sets
PerspectivePlayer=localPlayer, enabling Scan's AddPlayerEffects. The different
Player.UpdateSceneMetrics method leaves PerspectivePlayer=null, and is used by
separate-camera and black-fade movement paths. It must not be substituted for the
normal held-item scan or used to justify an immediate held OR in every Update.

SceneMetrics.Scan early-returns when both LastScanTime==GameUpdateCount and the
center is unchanged, before calculating zones or applying held effects. The native
cache experiment below demonstrates stale held flags inside one tick and null
PerspectivePlayer semantics. LightingEngine.ProcessArea calls Main.UpdateSceneMetrics
only in its state1 pass, not state0/2/3; LegacyLighting.PreRenderPhase and
Main.BlackFadeCameraTeleport have their own call sites. Root currently scans once
at step end and refreshes Buffs from the stored zones next update. That placement
preserves this caller's phase separation, but it does not model the complete
native Lighting scan clock. Moving across candle boundaries or switching hotkeys
can therefore remain a timing difference until that clock is implemented.

## Independent native evidence

Final continuous capture: `candles-2ffytyu2/native.json`.

* **21 scenarios /376 continuous updates**, initialized once per scenario from
  declared Buff arrays, UnifiedRandom seed, zone schedule, selected item, local
  identity and immunity. No per-frame native state is used as the next Lean input.
* Compare all44 Buff types/timers and all56 RNG table entries plus cursor at entry,
  after refresh, after actual ResetEffects/UpdateBuffs, and after native expired
  cleanup. Cover each candle enter/leave, overlap switching, pulse, actual held
  AddPlayerEffects, placed+held overlap, remote refresh and remote existing timers,
  immunity, all-debuff/full ordinary/full-last-removable arrays, holes, zero and
  negative timers, last-slot expiration, and an existing360-tick candle timer.
* **80 actual SceneMetrics.Scan cases** execute unmodified scan/calculation/
  AddPlayerEffects methods on declared512×512 sparse in-memory worlds. Cover
  frameX−18/0/17/18/36, inactive vs active, actuated, halfBrick, slopes1..4,
  all four255-liquid types, wall230+frameY999, the inside/outside positions on
  all four scan edges, every held candle, mixed placed+held, and all three placed
  candles together. Compare production Counts.addTile/Counts.zones/withHeld, plus
  complete pre/post RNG against an independently seeded UnifiedRandom901.
* **688 original Spawner CIL fragment cases**:352 Water/Peace rate and maximum
  combinations (including Single-vs-Double precision boundaries),280 water/sky
  thresholds at worldSurface200 and200.000001,40 Shadow/town/worm flag combinations,
  and16 Shadow→chosen-tile ground-worm compositions. Compare production
  spawnFactors/waterSkyFactor/shadowSpawnFlags/SpawnFlags.forChosenTile and complete
  RNG against seed902. These are the specified actual method fragments, not a
  claim that the entire event/biome/town Spawner is reproduced by the helpers.
* **9 continuous real Scan cache phases**: same center, declared GameUpdateCount
  100..105, selected items0/148/3117/5322, and nullable PerspectivePlayer. Holding
  a new item within the same counter retains the previous flags; next-counter
  scans update them, and a null perspective excludes held effects. Compare zones,
  LastScanTime and full RNG against seed903. The probe resolves and validates the
  actual six-byte GameUpdateCount field getter, then changes only that in-memory
  counter; the real Scan cache predicate and method bodies execute unchanged.

Final native UI capture: `buffs-ec9iga0x/native.json`.

* **48 scenarios /229 continuous UI frames /39,640 SpriteBatch sprites /1,999
  font calls**, with16 sprite fields checked bit-for-bit. Cover all three candle
  hovers, timers0/1/2/3/59/60/61/119/120/3600, attempted right-click cancellation,
  mixed candles with396/current Health Buffs, full44-slot layouts at800/1120/1920
  widths and600/704/1080 heights, slot43 and hidden inventory pages.
* Both the ordinary resource-layer method and a CIL slice of original DrawInventory
  run with actual installed font metrics and icon dimensions. Recording wrappers
  forward text calls to the original glyph renderer; native SpriteBatch records
  the draw commands without a GPU. This is command/metadata equality, not a GUI
  screenshot or packaged-app claim.
* Production priorityBuffs is checked against original runtime metadata and the
  installed executable's actual en-US language resources. Metadata is not supplied
  by the trace to bypass the production Catalog.

`CandlePatch.cs` clones only the original Player.Update candle and cleanup slices
and the specified Spawner rate/sky/shadow/chosen-tile slices into callable probe
methods, preserving original branches/locals/parameters/callees. It does
not reimplement the expected behavior in C#. `CandleProbe.cs` calls original
ResetEffects, UpdateBuffs, AddBuff, DelBuff, AddPlayerEffects and SceneMetrics.Scan.
Fixtures run only in fresh private copies, with sandbox writes limited to that
run and reads of the real Terraria saves blocked. Original Terraria.exe,
TerrariaServer.exe and FNA.dll before/after SHA256 guards are equal in each final
capture's `input-integrity.json`. No GUI windows were opened by this task.

## Validation and negative controls

`final.log`: both production modules build, then both final replays pass.
`mutation-results.json` and `mutations/*/{compile,replay}.log`: **25 mutants all
compiled successfully and then failed the replay's runtime assertions**. The
harness explicitly rejects syntax/import failures as invalid negative controls.

Mutations cover wrong duration/order, remote refresh, ignored immunity, omitted
full-slot eviction, compacting slot43, shortening old timers, wrong held mapping,
not clearing time0, counting frame18 or inactive tiles, wrong tileID, requiring
two candles, wrong spawn factors/precision/cancellation/sky threshold, retaining
Shadow's house/AFK restrictions, applying ground restrictions to sky mobs,
cancelable/noTime/wrong-language-key metadata, and showing time1 countdown. Failures identify the first real state, count, metadata or sprite
mismatch; original source files remain unchanged by mutation builds.

Reproduce current final comparisons:

```sh
bash .lake/original-candle-buffs/replay.sh
python3 .lake/original-candle-buffs/mutations.py \
  .lake/original-candle-buffs/candles-2ffytyu2/native.json \
  .lake/original-candle-buffs/buffs-ec9iga0x/native.json
```

Fresh native captures: `python3 .lake/original-candle-buffs/capture.py` and
`python3 .lake/original-candle-buffs/capture_ui.py candles`; these print newly
created private paths. `prepare_assets.py` reads installed assets without modifying
them. See `asset-hashes.json`, `source-sha256.json`, and `INTERFACE.md`.

Scope limits: this module does not implement other environmental Buffs, arbitrary
Buff effects, multiplayer traffic, or the caller's scene cache/spectator/dual
dungeon special modes. The existing scene scanner owns geometry and world clamp.
This subtask makes no claim that the root's full Session or packaged GUI is
already complete. No commits, pushes, network settings or real-save writes.

Upstream selected-item boundary: SceneMetrics.AddPlayerEffects reads
inventory[Player.get_selectedItem()], and get_selectedItem returns
SelectedItemState.selected. HeldItem is the same inventory lookup. The candle
captures declare that effective item; they do not justify unconditionally using
Main.mouseItem in place of the selected state. In particular, SelectedItemState
Update defers selection while UsingOrReusingItem or ItemTime is active. This
requires the separately assigned selected-item state-machine implementation.
Additional original getter/state source: candles-qir8yk9m/*.il.
