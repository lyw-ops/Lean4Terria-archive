# Report — worldgen passes 014 Wavy Caves and 015 Generate Ice Biome (Terraria 1.4.5.8, Terraria.exe d52c7e…)

## Scope
`WorldGen/<>c.<AddPasses>b__285_14` (0x06004029) with `WorldGen.WavyCaverer` (0x060013b1) and `b__285_15` (0x0600402a), hand transcribed from the CIL.
Tier **float** (Wavy Caves uses `Math.Sin`, `Math.Ceiling`, doubles): arm64 and x86_64 (Rosetta) corpora, ≥15 negatives.

## Evidence
Each corpus record is one native world: the real passes 000…013 (`WgRunPass`, as `WorldGenerator.RunPass`, `isGeneratingOrLoadingWorld = true`) →
snapshot `w0` → real pass 014 → `w1` → real pass 015 → `w2`. Worlds: small (4200×1200), medium (6400×1800), plain / dontStarve / dontStarve+remix / remix /
drunk / dualDungeons / noSurface / skyblock seeds; 12 extra plain seeds for both `dungeonSide` branches of pass 015.
* **Pass 015**: whole map (per-column RLE of all nine tile fields), `snowTop`, `snowBottom`, whole `snowMinX/MaxX`, two draws after the pass — bit-exact in every world.
* **Pass 014**: native `WorldGen.KillTile` call inside `WavyCaverer` retargeted by a Cecil patch (`Patch.cs`, recording only) to `Probe.OnKill`, which
  records every call (x, y, run-length encoded) and the `genRand` samples it consumed (`UnifiedRandom.InternalSample` entry hook). A live dontStarve world issues
  ~260 000–600 000 calls. The replay runs the Lean pass with an oracle `killTile` that demands exactly the recorded call at every position, the recorded call count,
  and compares two generator draws after the pass. Non-dontStarve worlds: the world must be unchanged.

## Limits / hole (declared in leaf.json)
* **KillTile world effect is not ported.** For a live pass 014 the Lean module does not compute the tiles; the replay uses the native `w1` and only checks that every
  changed cell lies within Chebyshev distance 3 of a killed cell (measured maximum natively: 3, from `TileFrame` re-framing at distance 3) and that every killed active cell is inactive afterwards.
  The tile result of KillTile + TileFrame is therefore NOT verified bit for bit. Integration must supply a real `killTile`.
* KillTile consumed no `genRand` samples in any generated world (`killDraws` empty everywhere), so the sample-advance path is only structurally exercised (declared hole).
* Exceptions: the original wraps the `WavyCaverer` call in `try/catch` and swallows exceptions. The Lean model has no swallow path; a native exception would shorten the call
  sequence and show up as a call-sequence mismatch (none occurs).
* `(int)NaN` is CPU dependent (`nanToInt`); no NaN arises in generated worlds.
* The probe applies `Main.remixWorld = remix flag` before the earlier passes; `WorldGen.gen` does not exist in this build (only `isGeneratingOrLoadingWorld` is set).
* `PlaceTile` branch of `WavyCaverer` (type ≥ 0) is not transcribed: the pass always passes −1.

## Original quirks
* Wavy Caves only exists for the Don't Starve seed; for all other worlds pass 014 is a no-op (it still consumes no random numbers).
* Pass 014 reads `Main.remixWorld` (cave count / 3) while pass 015 reads `WorldGen.remixWorldGen`.
* Pass 015 rewrites `type` of inactive tiles too (it never tests `active`), and wall 2 → 40 over the whole snow rectangle.
* `snowMinX/snowMaxX[i]` are smoothed with the previous row's value (integer division).
