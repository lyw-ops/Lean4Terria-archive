# OriginalWorldGrassGrowth — interface

`Lean4Terria/OriginalWorldGrassGrowth.lean` (imports only UnifiedRandom).

```lean
structure Cell  -- active type liquid lava paint fullBright invisible wall
structure World -- width height cells(x*height+y) worldSurface(double) growGrassUnderground
structure Tables -- read-only data from the installed image: solid clearable conversionGrass isTree tile/wall Spreads{Crimson,Corruption,Hallow}, halloween
structure State  -- world rng(UnifiedRandom = Main.rand = WorldGen.genRand) requests grassSpread error
inductive Request -- setType x y old new | frame x y reset around(3x3 snapshot) | placeTile x y type mute forced plr style
spreadGrass      : Tables → State → i j dirt grass repeat color → State      -- WorldGen.SpreadGrass
grassGrowth      : Tables → PlaceAdapter → State → i j minI maxI minJ maxJ underground → State   -- UpdateWorld_GrassGrowth
spreadGrassWalls : Tables → State → range x y → State                        -- SpreadGrassWalls
```
Requests are returned **in the order the original performs them**. `frame` is `SquareTileFrame(x,y,reset)`: the caller (the framing owner)
must apply it in that order and thread the SAME random stream through it — `TileFrame` draws from `Main.rand`. `placeTile` is `PlaceTile`:
the default adapter `noPlace` places nothing; a caller with a real placer must run it at that position in the stream (it also draws).
After a request-emitting call the original re-reads tiles, so the caller must apply the edits and frames before the next call.

Verified facts: (i,j) must be `InWorld(.,.,10)`; surface type-2 growth rolls `Next(12)` on the row `minJ` only when that tile is inactive and dry; the scan runs
`SpreadGrass` twice per dirt neighbour, with a frame request after each when the tile is grass (so an exposed dirt gives setType + 3 frames);
`SpreadGrass` itself emits setType then frame(x,y,true) then applies the colour cache; recursion happens only for `repeat` and is bounded by `grassSpread < 1000`;
`tile(i,minJ)` outside the array throws in the original (Lean sets `error`). `CanBeClearedDuringGeneration` is the table lookup while playing.
Boundaries (set `error`, no further change): infectious grass (23/661/199/662/109/492), `Conversion.Grass[dirt]`, tree/palm above other than a forest tree on plain grass,
other surface/underground branches of UpdateWorld_GrassGrowth (23, 32, 109, 199, 352, 477, 492, 661, 662, 70, 60, 226, 633, Halloween), and `Convert` inside SpreadGrassWalls
(both native and Lean stop there; state after it is not compared).

Evidence: `RELEASE.json`, `formal-replay.log` (386 native scenarios; grid and full RNG table compared after every call), `controls/` (26/27 compiled mutants detected; the survivor
`scan-includes-centre` is unreachable: the centre tile is a grass block (type 2), never dirt), earlier control rounds kept as `controls-round1..3`.
Native stubs (identical on the Lean side): SquareTileFrame and PlaceTile only record. Not covered: netMode 1/2 packets, real TileFrame/PlaceTile, multiplayer.
