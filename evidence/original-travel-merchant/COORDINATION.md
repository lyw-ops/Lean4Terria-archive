# original-travel-merchant — handoff (RELEASED 2026-11-20)
Module `Lean4Terria/OriginalTravelMerchant.lean` (+Model, Tables, TileTables). Evidence: RELEASE.json (status RELEASED), INTERFACE.md, replay-5.log, controls/results.json (49/50 detected, 1 equivalent explained).
Callees of OriginalForestClock `.spawnTravelNPC` / `.unspawnTravelNPC`: `spawnTravelNPC world npcs rooms players tiles rng` returns the stream after the callee (NewNPC draws included) and the birth request; `unspawnTravelNPC` has no RNG.
Open for Main: place the NPC in the first free slot (NPC.spawnSlotProtected is not modelled); NewNPC name text and the chat broadcast are typed boundaries; tiles/NPCs/players/rooms come from the session via the `TileMap`, `Npc`, `PlayerBox`, `Rooms` inputs.
