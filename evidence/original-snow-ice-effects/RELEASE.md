# RELEASED to Root — 2026-11-19

Snow Block 147 / Ice Block 161 `KillTile` sound and dust prefix, and dust 51 / 80 lifecycle and drawing.

| file | SHA256 |
|---|---|
| `Lean4Terria/OriginalSnowIceEffects.lean` | `c9f42dd8916b516c661fd27d59753d541c6337bd122a72722f6e4b259484355a` |
| `Lean4Terria/OriginalSnowIceDust.lean` | `cb41e5e7344d442689b94f8bc4d6d43ebcf10dc177145cbd12d559b01c8464d6` |

- Contract: `INTERFACE.md`. Evidence, failures kept and limits: `REPORT.md`. All hashes: `source-sha256.json`.
- Native, zero tolerance: 104 + 16 complete `KillTile` prefixes (607 births, 68 resolved `SoundItem`
  instances); 32 continuous dust scenarios (4,170 updates, 4,104 draws, 46,911 sprites, 58 real
  `KillTile` calls inside the timelines).
- Negative controls: 44 compiled and linked, 43 rejected at run time, 1 equivalent.
- Nothing outside these two new files and this directory was written; `.lake/build` was not used;
  no commit. The old candle / hammer / toggle work was not resumed.

Root's part: dispatch in `OriginalTileHitRuntime` (`supports` → this `emit`), native playback of
`typeId 2` (`SoundItem[variation]`, no further random draw), the mixed dust dispatcher
(`advanceParticles` / `drawParticles` for 51 and 80), joint build, regression and acceptance.
No further change to the two modules is planned by this session.
