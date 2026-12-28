# worldgen-pass:DunesOceanSand — report

Passes 001 "Dunes" (`<AddPasses>b__285_1`) and 002 "Ocean Sand" (`<AddPasses>b__285_2`) of Terraria 1.4.5.8, transcribed from IL together
with everything pass 001 calls (DunesBiome.Place/PlaceSingle/PlaceHill/PlaceCurvedLine, DunesDescription.CreateFromPlacement,
SurfaceMap.FromArea, StructureMap.AddStructure, WorldGenRange, RandomWorldPoint, Tile.ClearEverything/ResetToType). Tier float
(the formal source uses Float: both arm64 and x86_64 corpora replay, 21 negatives).

## Evidence
* 60 native worlds per arch: 4200x1200 ordinary seeds (42, 123456, -777, 2024, 90210, 5), drunk (9, 25, 28), surfaceIsDesert (11, 21-24, 26, 27, 100-139),
  noSurface (13), dualDungeons (17), skyblock (19), and one 6400x1800 medium world (31337). One record = the REAL passes Terrain -> Dunes -> Ocean Sand
  run in the shipped Mono (WorldGenerator.RunPass semantics, WorldGenConfiguration from the embedded JSON), with three whole-map snapshots
  (per-column RLE of all nine Tile fields): pass 001 runs on the native Terrain snapshot, pass 002 on the native Dunes snapshot.
* Compared per pass: whole map (tile, wall, liquid and all header/frame bits), `numPyr/PyrX/PyrY`, the structure rectangles, two draws after the pass.
  Replay: `PASS cases 60 lerp 24000` on arm64 and x86_64. Also 400 `Vector2D.Lerp` samples per record (a + (b - a) * t, bit exact).
* 21 negatives (10 categories incl. float constant/arith/NaN): 18 DETECTED, 2 declared equivalent (dead values of Ocean Sand iteration 1 and the unused
  first V2), 1 declared hole (SurfaceMap margin and the Clouds branch never reached).

## Native quirks found
* Dunes picks `RandomWorldPoint(0, 500, 0, 500)`, whose **Y is `Next(0, maxTilesY)`**: dune rectangles can sit anywhere in the height, even at y < 0
  (seed -777: structure at y = -3); only the surface scan (`SurfaceMap`, rows 50 .. maxTilesY/2 + 50) decides what is drawn.
* `PlaceCurvedLine`'s sand depth is `surface + (int)(Math.Sqrt(W/2 - |x - cx|) * 3)`; at the columns outside the rectangle the sqrt argument is negative, so
  the value is `(int)NaN`: arm64 0, x86_64 `int.MinValue` (no sand at all). The two corpora therefore differ in the outermost columns of every dune.
* Ocean Sand pass `i == 1` (the middle pass) draws its random numbers and then does nothing (`beq` skip); `PyrX/PyrY` markers are written with `y` there, with `y + 20` in Dunes.
* `SetupDungeonGenVarVariables` draws from `WorldGen.genRand` even through a nested call: the draw count must be measured on `Main.rand` itself (an
  external generator under-counts: 3 instead of 4; first replay failed on exactly this).

## Limits
Large worlds, remix/getGood/notTheBees seeds and the TileID.Sets.Clouds branch are not covered. See leaf.json `limits`.
