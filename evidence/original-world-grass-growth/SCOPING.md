# OriginalWorldGrassGrowth — scoping only (nothing implemented, nothing released)

IL sizes (installed 1.4.5.8): UpdateWorld_GrassGrowth 1938 lines, SpreadGrass 406, SpreadGrassWalls 359.
UpdateWorld_GrassGrowth(i, j, minI, maxI, minJ, maxJ(?), bool …) first picks per-tile-type parameters (types 23/60/70/199/226/633/661/662 set
dirt type, grass type, plant tile, 1/N chance), then: plant placement (Next(N) gate, PlaceTile/PlaceJunglePlant/TooManyJunglePlantsNearby,
CopyPaintAndCoating), then the SpreadGrass scan loop over a rectangle (18 SpreadGrass calls, BlockColorAndCoating, SquareTileFrame x12),
tree growth (TryGrowingTreeByType/TreeGrowFXCheck/PlayerLOS), pumpkin / cattail placement.
SpreadGrass: Convert x3, TryConvertingOrKillingTreesAboveIfTheyWouldBecomeInvalid, CanBeClearedDuringGeneration, lava check, UseBlockColors,
SpecialSeedFeatures.RainbowSandAndBlackSandWalls, one recursive SpreadGrass, SquareTileFrame. SpreadGrassWalls: Next(int,int) x6, Convert x3.
NetMessage.SendTileSquare calls are netMode-gated (netMode 0 here: none).

Suggested approach for whoever continues: private .NET host (same pipeline as ../original-healing-potions: PotionPatch/PotionProbe/capture.py/build_replay.py/run_controls.py),
a real Main.tile from the declared fixture, Cecil hooks recording WorldGen.PlaceTile / SquareTileFrame / TileFrame / Convert entries in order,
snapshot of the edited neighbourhood + full UnifiedRandom table after every call. Lean side: OriginalWorld.Terrain/Tile + OriginalFraming
as the read-only adapters. Ordinary-grass scope = tile type 2 (dirt type 0) exposed / covered / already grass / world edge (InWorld margin 10).
