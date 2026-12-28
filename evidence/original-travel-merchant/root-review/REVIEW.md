# Root review: original-travel-merchant (Lean4Terria.OriginalTravelMerchant)

Verdict: ACCEPT-WITH-NOTES. Reviewer: Root independent acceptance reviewer, 2026-11-20. No source edits, no builds.

## 1. Hashes
- RELEASE.json sourceHashes (4 files: OriginalTravelMerchant.lean, Model, Tables, TileTables): repo files equal released hashes (ab8e5534, f67898e9, 3be3b3a2, 8d599ccf).
- source-sha256.json: 84 entries (4 sources, 55 capture files, 24 tools incl. TravelReplay.lean and the IL dumps, replay binary build-replay/travelreplay d4f1fbb5...): 84/84 OK. desktopTerrariaExeSha256 = d52c7ea7... as claimed.
- build-replay/build-receipt.json module hashes equal the repo sources.
- Not pinned anywhere: RELEASE.json, INTERFACE.md, replay-5.log, controls/results.json themselves (hashes recorded here: RELEASE 4e867598, results 37fe726c).

## 2. Replay rerun
`python3 -B run_replay.py build-replay/travelreplay <5 capture dirs>`: shop 8001, spawn 8281, spawn2 5612, unspawn 3858, canadd 1838 comparisons, all equal, exit 0; identical to replay-5.log (root-review/replay-rerun.log). The replay stops at the first difference, so "all equal" = 0 mismatches. Note "comparisons" counts `check` calls, not scenarios (scenario counts 8000/1800/935/800/1238+600 as claimed).

## 3. Negatives
- results.json: 50 controls, all built. For all 50 the mutant source sha and mutant binary sha match the files in controls/<name>/.
- I reran every one of the 50 mutant binaries against the final captures (including the final 935-case spawn2, which the 48 older runs had only seen as the 915-case subset): 49 detected (exit 1 with a FIRST DIFFERENCE), 1 not detected. Includes search-top-clamp (needed the 20 extra wide cases) detected at spawn2 case 916, i.e. only by the added cases.
- Survivor `shop-painting-not-last`: TRULY EQUIVALENT (relabel not needed). The mutant stops carrying the previous attempt's painting into GetPainting (`ref int`). That value is only observable when no statement of GetPainting fires; it is then returned unchanged, but it was already rejected by CanAddItemToShop on the previous attempt, and the shop does not change between failed attempts, so canAdd is false for both it and the mutant's 0 (canAdd 0 = false). RNG draws do not depend on the item. Outcome identical.
- Note: the 14 first-run survivors history in RELEASE.json is consistent with the extended corpus (915 terrain cases + direct canAdd/adjust captures); no residual hole found.

## 4. Fidelity scan
- No sorry/axiom/opaque/unsafe/partial/native_decide/implemented_by in any of the 4 files.
- Float32 used for luck, positions, centers (C# float); `Float` only for Main.worldSurface (C# double; IL `conv.r8`/`ble.un` handled). NextFloat compared as Float32 (IL `Utils.NextFloat`, `bge.un`), matches IL for Luck.RollLuck (spot-read: luck > 0 / < 0 branches, fall-through draw order).
- Spot-checked tricky branch against il-Terraria.WorldGen.SpawnTravelNPC.txt: new-home loop (30 draws Next(left, right+1); first 20 need |n - bestX| > 1 [IL_0449..0461], last 10 need n != bestX), ring search from 20 with sides (+2*ring, -2*ring), `ble` bounds 10 / maxTilesX-10, top clamp 10 / bottom clamp worldSurface, 3 liquid rows, SolidTiles rect (x-1..x+1, y-3..y-1), player screen test. Lean matches line for line.
- Providers: none are defaults posing as behaviour; players/NPCs/rooms/tiles are explicit inputs. `Npc` derives Inhabited only.
- Scope matches claim; typed boundaries are explicit in RELEASE.json (NewNPC internals, SendTravelShop no-op, sWidth/sHeight/safeRange host constants).

## Notes
1. NewNPC(368) is not transcribed: 2 draws (3 in getGoodWorld) are asserted from native measurement (newnpc-bbcg4qg8 capture) and the `Birth` is a request record; a `newNpcDrawsOverride` knob exists on the public API. Value/name content is not modelled; callers needing the name must supply it. Control newnpc-* detect both counts.
2. Unspawn replay compares only the `active` flag per NPC (life = 0 and broadcast are not compared natively). Spawn replay checks `homeless`/`netUpdate` only against native truth, not model output (model Birth has no such fields, they are constants in the contract).
3. RNG state is compared by a 64-bit FNV hash of the table+index, not the full table. Acceptable but weaker than the underground leaf.
4. Tile model limits (null-tile reads not modelled, TownManager.HasRoom as last SetRoom, townNPC candidate flag as input) are declared in RELEASE.json.
5. RELEASE.json date says 2026-11-21 (system date is 2026-11-20) and there is no explicit "status" key; cosmetic. The leaf folder contains stray Dbg.lean, TravelReplay.lean.bak, debug json (not released artifacts).
