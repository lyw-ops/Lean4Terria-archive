# OriginalTravelMerchant — WIP (not released)

Done and equal to native 1.4.5.8 (replay-1.log, 8000 declared cases, flags x luck x expert x hardMode, stream hash compared):
 Chest.SetupTravelShop with GetItem / GetPainting (programs generated from IL by parse_shop.py + gen_tables.py), AdjustSlotRarities (aliased rarity array),
 AddToShop (8 deterministic bundles from a native survey; item 3637 draws Main.rand.Next(6) for its pair — found by the replay), CanAddItemToShop,
 GetPlayerWithHighestLuck, Luck.RollLuck. Found by the replay: getGoodWorld implies expertMode.
Lean: Lean4Terria/OriginalTravelMerchant.lean (+ OriginalTravelMerchant/Model.lean, Tables.lean generated).
NOT done: WorldGen.UnspawnTravelNPC (IL read, no RNG), WorldGen.SpawnTravelNPC (IL read): needs a tile model (WorldGen.SolidTile(i,j,bool), Collision.SolidTiles(4 ints),
 tileSolid/tileSolidTop tables, liquid), NPC.sWidth/sHeight/safeRange, TownManager.HasRoom candidates, rand draws Next(count) and up to 30 Next(a,b),
 NPC.NewNPC(368) incl. SetDefaults/name RNG, homeless/home/direction fields; then the forced-first-hit differential, negative controls, RELEASE/INTERFACE.
 Host note: concurrent `cp -c` of ../original-forest-sky/runtime/Probe.runtimeconfig.json hung; capture.py now plain-copies small files and takes the
 runtimeconfig from ../original-merchant-shop/survey-txhbmeh2.
