# Resolution of FINDING-surface-first-update-spawn-draw.md (Claude, 2026-11-19, later the same day)

Not a spawner difference. The replay driver scanned the scene in a different order from the capture.

- `Spawner.GetSpawnRate` at the surface (IL_0c65..0d16, `../luck-runtime/il/Spawner.GetSpawnRate.il`): with
  `Spawner.townNPCs == 1` and no graveyard it draws exactly one `Next(3)` (IL_0cdf) — the single extra draw of
  update 1.
- `Spawner.townNPCs` comes from `Player.townNPCs` (`Player.UpdateBiomes`), i.e. `SceneMetrics.TownNPCCount`,
  set only by `SceneMetrics.ScanNPCPositions` inside `SceneMetrics.Scan`.
- The capture (`.lake/original-player-death-client/timeline.py` `build`) scans the scene
  (`scan(s, "fixture")` → `UpdateSceneMetrics`) with the world's own NPCs — the Guide stands at the world spawn —
  and only then runs the text fixture that empties `Main.npc`. Its second scan (`textFixture.scene`) is at the same
  update and centre, and `SceneMetrics.Scan` returns early, so update 1 still counts the Guide. From update 2 on the
  regular scan sees no town NPC: one `Next(spawnRate)` per update, as observed.
- `DeathReplay.lean` scanned after replacing the actors. It now scans with the actors as loaded
  (`actorsBeforeFixture`); dungeon captures are unaffected (no town NPC near the arena).

Dev result with the corrected driver (`dev-replay.sh`, live build): `luck_bone_torch`, `luck_bone_torch_horseshoe`,
`luck_ice_torch` pass all 72 updates; `death_contact` still passes. The frozen candidates keep their recorded
results (their drivers are the earlier copies); the next frozen replay carries this driver change.
