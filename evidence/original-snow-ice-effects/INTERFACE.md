# Snow Block 147 / Ice Block 161: KillTile sound and dust — caller contract

2026-11-19. Two new formal modules, nothing else in the tree was edited. Root owns the dispatch in
`OriginalTileHitRuntime`, the native audio backend, the mixed dust dispatcher and all acceptance.

- `Lean4Terria/OriginalSnowIceEffects.lean` — imports `OriginalTileHitEffects` and `OriginalSnowIceDust`.
- `Lean4Terria/OriginalSnowIceDust.lean` — imports `OriginalBasicDustDraw` only.

Neither is imported by an existing module, so there is no cycle. Exact hashes: `source-sha256.json`.

## `Lean4Terria.OriginalSnowIceEffects`

```lean
supports (tile : OriginalWorld.Tile) : Bool            -- id 147 or 161
dustType (tile : OriginalWorld.Tile) : Option Nat      -- 147 → 51, 161 → 80
playItem (request : SoundRequest) (context : Context) (random : UnifiedRandom)
  : Option PlayedSound × UnifiedRandom
emit (tile : OriginalWorld.Tile) (x y : Int) (fail : Bool) (context : Context)
  (pool : DustPool) (random : UnifiedRandom) : Result
```

`Context`, `SoundRequest`, `PlayedSound` and `Result` are the structures of `OriginalTileHitEffects`,
unchanged. `emit` has the same arguments and the same call point as `OriginalTileHitEffects.emit`:
after `KillTile`'s bounds, active and breakability guards, with the possibly forced `fail`, before
the drops. Dispatch: `if OriginalSnowIceEffects.supports tile then OriginalSnowIceEffects.emit …
else OriginalTileHitEffects.emit …`. Any other tile returns `unsupported := some …` with pool and
random untouched; an inactive tile returns the inputs with nothing.

Paint is accepted and changes nothing (native: paint 1 and 31 give the same sound and dust).
`fail` only changes the dust count (3 instead of 10).

### Sound

| tile | draw before the sound call | `soundRequest` | resolved asset |
|---|---|---|---|
| 147 | `Next(2)`: 0 → style 48, 1 → style 49 | `typeId 2, x*16, y*16, style 48 / 49, volumeScale 1, pitchOffset 0` | `SoundItem[48]` / `[49]` |
| 161 | none | `typeId 2, …, style 50` | `SoundItem[50]` |

The sound part runs unless `effectOnly`, `stopDrops`, `dedicatedServer`, `generating` or `gameMenu`.
The snow draw is made whenever the sound part runs, also when the sound is then inaudible
(audio unsupported, volume 0, `netMode 2`, out of attenuation range).

Playback dispatch stays **`PlayedSound.request.typeId`**; the new value is 2:

| typeId | asset family | `variation` | random numbers already consumed by `playItem` |
|---|---|---|---|
| 2 | `SoundItem` (Item_48, Item_49, Item_50) | the `SoundItem` index, equal to `request.style` | `Next(-6, 7)` for the pitch, only when audible |

Play `SoundItem[variation]` with the returned volume, pan and pitch and draw nothing more. The
original stops the previous instance of the same style before creating the new one (these three
styles are not in the keep-playing lists). `soundRequest = some`, `sound = none` remains valid.
Volume, pan, attenuation and the gates are the common head of `LegacySoundPlayer.PlaySound`, the
same as Dig; these styles have no volume factor.

Not part of `Main.rand` and not modelled: `SoundEngine.PlaySound(LegacySoundStyle, …)` calls
`SoundStyle.GetRandomPitch()`, which draws one `NextFloat` from the private static
`SoundStyle._random` (constructed without a seed) and multiplies it by `PitchVariance` 0. The
styles have `Variations = 1`, so `LegacySoundStyle.Random` is not drawn.

### Dust

10 requests (3 on `fail`) of `Dust.NewDust(position (x*16, y*16), 16, 16, type)`, each through
`OriginalSnowIceDust.newDust`, with the same gates as the ground module (`pool.enabled`, menu,
pause, generation, `netMode 2`; `enabled` is restored on return). No per-particle selector draw.

### After the prefix (caller, unchanged rule)

With `fail` the tile stays and `SquareTileFrame(x, y)` re-rolls the frame number of this not
frame-important tile with one `genRand.Next(0, 3)`. Native: every `fail` call of the continuous
chains ends one draw after the prefix, every successful call ends at the prefix state. The replay
drivers make that draw as the caller.

## `Lean4Terria.OriginalSnowIceDust`

```lean
supports (typeId : Nat) : Bool                       -- 51 or 80
newDust (pool) (request) (random) : DustPool × Option DustParticle × UnifiedRandom
advanceParticles (particles) (drawBudget : Nat) (view : Viewport) : Array DustParticle
drawParticles (particles) (drawBudget : Nat) (view : Viewport) (lightAt : Int → Int → UInt32)
  : OriginalBasicDustDraw.DrawOutput
```

Same shapes and the same caller rules as `OriginalForestGuideArrow.advanceParticles` and
`OriginalBasicDustDraw.drawParticles` (see `.lake/original-ground-dust-promotion/INTERFACE.md`),
restricted to types 51 and 80; every other type is returned unchanged and draws nothing here.

- `newDust`: ordinary creation; dust 80 is born with alpha 50 whatever the request says. The alpha
  lives in `particle.request.alpha`, as for every `DustParticle`.
- `advanceParticles`: one `UpdateDust`: ordinary movement, no light, no random number; a slot at or
  above `drawBudget` is removed. Rebuild occupancy with `withLiveParticles ALL_particles 0`.
- `drawParticles`: one `DrawDust` with the draw camera and `Lighting.GetColor` as 0xRRGGBBAA;
  persist `output.particles`. In a mixed pool call it per particle while walking the merged slot
  order, as for the basic types.

## Verified with these exact sources

See `REPORT.md`. Private builds only (`build_replay.py`, `LEAN_PATH` = the build's own `lib`);
`.lake/build` is neither read nor written.
