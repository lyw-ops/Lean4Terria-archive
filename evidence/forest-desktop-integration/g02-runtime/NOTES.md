# Package 5 (G02 start) — underground spawner L4, Angry Bones door sounds (Claude main A, 2026-11-20)

**STATUS: DEV — not frozen.** No commit, nothing deleted; superseded captures kept on disk.

## Changes (live workspace)

- `OriginalForestSpawn`: the released `OriginalUndergroundSpawn` (L4, Root ACCEPT-WITH-NOTES) at its three sites —
  `spiderScan` in place of the `SetSpawnFlagsForChosenTile IL_0319` stop (`TileFlags.spawnSpider`), `spiderBranch`
  in place of the `SpawnAnNPC IL_1091` stop, `underground` at IL_45d5 for every tile below the surface, day or night
  (replaces the night `IL_462b` boundary and the day dirt-layer code). `cavernMonsterTypes` transcribes
  `NPC.SetWorldSpecificMonstersByWorldID` (il/). `spawnOne`'s pinky roll now covers `FromNetId == 1` for 1 and
  −3 … −10 (L4 caller fact). Births via `bornAll` (`Spawner.SpawnNPC` per birth; fairy = boundary). New inputs:
  `World.worldID`, `World.savedStylist`, `Player.offensiveToTim` (`none` = boundary where read); Main.halloween comes
  from the session's season (unknown = boundary — the old day code silently assumed it false).
- `OriginalForest`: passes `worldID` (header id as Int32), `savedStylist`, `offensiveToTim`.
- `OriginalSession`: `offensiveToTim` from `OriginalPlayerEquipment.effectiveArmor` slots 1 / 0 (robe 4256, 1282‥1287;
  Wizard Hat 238); an undecided shared armor piece → `none`.
- `OriginalCombat`: `doorSoundHook` — the Angry Bones door knock (Dig, `KillTile_PlaySounds`) and `OpenDoor`
  (DoorOpen) legacy sounds, when audible, draw from the NPC stream (Dig `Next(3)`, `Next(-10,11)`; DoorOpen
  `Next(-20,21)`), resolved after the AI call (they are its last draws).
- Replay driver: NPC-phase sound comparison includes types 0 (Dig, with variation) and 8 (DoorOpen).

## Native results (dev replay `replay-dev-2`)

| capture | before | now |
|---|---|---|
| luck_contact_bones_long | MISMATCH 264 (UpdateNPCs cursor) | **PASS 400**, 5 NPC-phase sounds compared incl. Dig + DoorOpen |
| night_surface_spawn | stop 49 (IL_462b) | 100 complete updates; 101: stream and birth [189] equal, then no actor (zombie variant) |
| time_dusk | stop 49 | same as night_surface_spawn |
| night_zombie_contact (recaptured with date: run-…-v8w3w43p) | stop 38 (IL_0319) | 37 complete; 38: stream and birth [483] equal, then no actor (Granite Elemental) |
| luck_cave_scan (recaptured with date: run-…-j9all3nd) | pass (relied on halloween assumed false) | PASS |

Dev regression `dev-all-1.log` (86 listed): 83 pass; not passing: death_lava_coins (declared boundary), the two
undated superseded captures (`luck_cave_scan-7jap6uto`, `night_zombie_contact-5uufioe9`: Main.halloween unknown).
`captures-2.txt` lists the dated replacements.

## Next

Actors (Root dispatched): zombie variants (189 first), Granite Elemental 483, cavern enemies, rain NPCs, Gnome 624.
Then freeze + negatives for this package. Sockets S03 / S04 (Combat) follow S05.
