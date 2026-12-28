# Candle tile dust contract (private audit)

No production removal module was installed. The existing Claude root retains
BankMining/ChestMining/Session integration. This directory supplies an independent
native contract and a private reference for its later client effects work.

## Calls at the original phase

For active candles49/646 use dust29; for372 use dust242. In the ordinary classic
KillTile path, before item drops or clearing the tile, run3 MakeTileDust calls for
`fail=true`,10 for `fail=false`. Each request is:

```lean
{ position := ⟨single (x*16), single (y*16)⟩,
  width := 16, height := 16, typeId := dustType,
  speed := ⟨0,0⟩, alpha := 0, color := 0, scale := 1 }
```

Call the existing `OriginalHeldItemLight.newDust pool request random` once for
each request, threading its returned pool and random into the next call and
retaining only actual particles. This helper's creation branch was compared
against all312 native calls in the final contract. It includes the extra seventh
sample of29/242 after the six common creation samples and the atlas bank for242.

Do not draw seven dummy samples for a failed allocation. The first free slot,
pool pressure, viewport culling and the real NewDust early-return gates determine
whether any samples are drawn. Fully occupied/culled/menu/netMode2 calls consume0.
A pressure rejection consumes its one rejection sample; later full calls consume0.
Pool occupancy must include other particle owners and be updated after every
allocation, including allocations within the same3/10-call prefix.

All final cases explicitly use maxDustToDraw6000, child safety disabled, unpainted
frame(0,0) candles, no pause, scale1/alpha0, and the declared viewport/density.
`pool.enabled=false` models the recorded menu/netMode2 early exits. Other gates
and nondefault maxDustToDraw must be supplied consistently by the caller.

## Reusable expected values

`contract-summary.json` records all48 declared cases, exact allocated/returned
slots, sample counts, first particle bits, and final cursor. Sample counts were
independently found by matching all56 RNG table entries and cursor from the seed;
they are not inferred from cursor subtraction, which wraps at55.

* Fresh visible empty pool: fail3 produces slots0,1,2 and21 samples; break10
  produces slots0..9 and70 samples (final cursor15).
* Full pool, viewport outside, menu and netMode2: every call returns6000,0 samples.
* Mixed pool: all slots occupied except1,3,8,21. A break uses these four slots in
  order, then returns6000 for the remaining six calls,28 samples total.
* Last free5999: successes are throttled; results depend on seed. Seed705 with
  candle49/break produces5999 then nine sentinels in8 samples. Seed729 with
  candle372/fail rejects all three in3 samples. Preserve both behaviors.
* Pressure case starts at4300 with density0.5. See the recorded seed-specific
  sequence; its rejection samples must not be merged with allocation samples.

## Lifecycle and drawing are separate

The private replay also confirms one actual UpdateDust motion step for the39
freshly created particles. That does not establish a complete client lifecycle,
light propagation, DrawDust output or GUI acceptance.

Dust29 is not covered by the current Session dispatch:
`OriginalHeldItemLight.handlesDust 29=false`, so an inserted29 would reach the
generic `DustParticle.advance` with gravity+0.1. Actual29 uses+0.05. Calling
HeldItemLight.advance directly reproduces the compared motion, but its returned
light is wrong for29: original UpdateDust IL_169f..16f4 emits
`v=min(1,scale*1.4); RGB=(v*0.1,v*0.4,v)` at the updated position's tile.
The existing helper falls back to an orange cap0.6 light.

Similarly, do not use HeldItemLight.dustAlpha for29. For the break request's
alpha0, actual GetAlpha(white) is0xffffffff; that helper returns canonicalRGBA
0xffffff19. Actual242 is native-packed0x19ffffff, so its existing special alpha25
is appropriate. More colors/alphas and complete DrawDust remain unverified here.

## Removal/drop order (source audit)

For a normal single-cell ground support: AddDamage sample → support's KillTile
sound/dust → support NewItem → clear support → SquareTileFrame, column-major
(x−1,y−1..y+1), x column, then x+1. The candle's failed CheckOnTable1x1 then runs
its own KillTile dust → candle NewItem → clear → nested framing. A candle removed
by support framing does not have an extra AddDamage sample.

For a Work Bench/object, its child cell clears/framing occur before the object's
own multi-tile item drop; a candle on that cell can therefore drop first. The
current BankMining comments model that distinction. Do not move all candle checks
to a generic late adoptTerrain traversal. This audit did not rerun the complete
object-drop trajectory; reuse the existing headless timelines and the owning
Claude root's full-session checks for that claim.

No shared source, installation, real save, network setting, Git state or GUI
window was changed by this audit.
