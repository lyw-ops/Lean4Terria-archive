# Root review: weather-runtime (G01 rain/wind) frozen candidate — ACCEPT-WITH-NOTES

## 1. Hashes
- receipt.json = 442c825f...; app exe lean4terria-tested = b35dc165... (match receipt/binding).
- Replay driver Replay.lean 5e81a719..., Replay.o b73d8b25..., client-replay 500f8859...: all match binding.json.
- All 1263 frozenFiles present: 1039 match directly; 224 differ only because they are *.setup.json rewritten for the frozen root, and all 253 rewritten hashes match disk. 0 missing.
- 252 module sources (and all 258 bound source copies) match receipt; binding.json bindings == receipt bindings. postFreezeVerification 1263/1263, 0 mismatches.
- Drift vs working tree: only lakefile.lean differs among the 258 bound files (frozen copies of the .lean sources untouched; drift is informational).
## 2. Frozen replay rerun (own runner, output only here: rerun-20261120-020521-86439/)
- 85 captures, 80 pass; pass-line tails byte-identical to the recorded run.
- The 5 non-passes equal the declared ones, same first-divergence text: death_lava_coins (tick 15 boundary, gravestone leaving a liquid); night_zombie_contact (tick 38, spawn tile below rock layer); night_surface_spawn and time_dusk (tick 49, SpawnAnNPC IL_462b tile below the surface); luck_contact_bones_long (MISMATCH tick 264 UpdateNPCs cursor Lean 52 / original 55; Angry Bones door sound draws).
- Note: 3 capture inputs (equip_regen_bare native.json etc.) were iCloud dataless and stalled the run until brctl/read materialized them.
## 3. Negatives
- All 9 mutant executables and mutant sources match results.json hashes; 8 detected, 1 survivor.
- Reran survivor (rain-made-without-wind): exit 0, PASS as claimed. Reran splash-post-block-skipped: exit 1, MISMATCH tick 22 water dust slot 0.
- Equivalence: OriginalRainWeatherFrame.rainContext (line 79, frozen source be9e0cda) overwrites windCurrent with s.weather.weather.windCurrent before makeRain (line 110); RainAtmosphere reads windCurrent only in MakeRain (lines 180/191), not Update. Argument holds for the frame path. Caveat: the mutated field in OriginalForest.State.rainContext is also fed to the Session DrawRain/Update context (Session 2252), where it is unread; it is a dead/redundant source, not a covered one. Not tested for any future caller that invokes makeRain directly.
## 4. RELEASE.md claims
- Numbers (80/85, 8/9, 9/9, full test exit 0, drift none) match logs. No overclaim of "full weather": explicitly scoped to rain/outer frame, with a Not covered list.
- Declared boundaries: thunder Sound43; lightning LightTiles; wind reset without GUID hash; snowing with surface snow; sandstorm dust; graveyard; ambient waterfall/lavafall loops; unknown Main.waterStyle; rain gem critters below rock layer; actorless births (Flying Fish 224, Umbrella Slime 225, rain critters, Gnome 624) stop "no opening update"; desktop rain light is depth approximation; desktop window run with rain not done; sprite colours not recorded.
- Notes: (a) night_surface_spawn/time_dusk are described as caused by L4 OriginalUndergroundSpawn now released, i.e. unintegrated, not a weather boundary; (b) full test ran on a workspace equal to bindings but tests are not themselves frozen (not in the receipt); I did not rerun it; (c) "four declared boundaries" counts the two tick-49 cases as one-or-two ambiguously.
