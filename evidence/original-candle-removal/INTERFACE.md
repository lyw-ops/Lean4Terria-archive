# Candle dust29 integration contract — RELEASED

Production `OriginalHeldItemLight` keeps every former signature/structure. It now
fully owns ordinary29 motion/light/GetAlpha as well as its previous242 branch.
No new module is required. Parent owns spawning and common-pool/runtime wiring.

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

## Update and draw caller

For each live owned particle, call `OriginalHeldItemLight.advance p view ambient`
at the common Dust.UpdateDust phase. Use its returned particle and active flag;
remove inactive owners and free their shared pool slots. Submit its optional
DustLight even if active becomes false on this tick. The light uses the updated
position's tile and the scale before common shrink.29 emits blue
`v=min(1,oldScale*1.4);(0.1v,0.4v,v)`;242 uses actual torch15. This branch consumes
no RNG. `handlesDust 29=true`, so29 must not fall through generic gravity+0.1.
No separate dummy draws or new private capacity should be added.

Use `OriginalHeldItemLight.dustAlpha p tileLightRGBA` for draw colour.29 is not
an alpha25 flame. RGB opacity=(1−alpha/255+3)/4 in the actual sequence
`((255−alpha)/255+3)/4`; each resulting RGB channel is truncated then clamped.
Output alpha is clamp(tileLight.A−alpha).242 keeps tile RGB and alpha25.
Colours use canonicalRGBA words; native FNA Color.PackedValue isABGR, so
comparisons need the byte-order conversion in LifecycleReplay.

Native Main.DrawDust ordinary29/242 path:

* Intersect integer particle rectangle(x,y,4,4) with screen rectangle
  `(int(screen.x)−1000,int(screen.y)−1050,screenWidth+2000,screenHeight+2100)`.
  The method assigns this larger rectangle over an earlier smaller one.
  A nonintersection deactivates the particle and skips its sprite.
* Tile light sample is `(int)((double)position.X+4)/16` and similarlyY,
  C# truncation and integer division.29/242 receive this light, with no forced-white
  override. Only6/15/59..64 receive that ordinary white override.
* Draw atlas frame at `position−screenPosition`, origin(4,4), scale=p.scale,
  rotation=p.rotation, SpriteEffects.None, depth0, premultiplied AlphaBlend.
  Actual GetVisualScale/Rotation return these ordinary29/242 fields and were
  checked for every live native observation. There is no+4 position offset.
* Default creation color=0 skips the secondary GetColor overlay. Shader/custom
  colour overlays are outside this contract. If final GetAlpha colour equals
  FNA Color.Black (RGBA0x000000ff), original DrawDust deactivates after drawing.

Actual DrawDust execution, propagated lighting and GUI acceptance were not run
here. Parent should preserve or record these culling/black-deactivation limits
until its own draw path is compared. The current patch supplies field/method
semantics; it does not silently add renderer state or signatures.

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

## Evidence

`removal-exmr8_4v/native.json`:24 independent160-tick trajectories,156 births,
3840 native UpdateDust,4283 live observations,4439 light calls and196 GetAlpha
matrix cases. Seven colours per live particle; complete RNG state each tick.
`lifecycle-replay.log` passes. `mutation29-results.json`:nine compiled/linked
runtime detections. `held-regression.log`:all44587 former held-light calls pass.
`creation-current.log`:all312 former creation calls pass with the patched source.
The earlier audit and its limits remain in INTERFACE.audit-baseline.md.

RELEASE: OriginalHeldItemLight.lean and this private evidence directory are stable
for parent integration. No Session/Desktop/Bank/Chest source was modified here.
