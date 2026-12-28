# RELEASED to Root — 2026-11-19

Player equipment for desktop 1.4.5.8 Classic characters: character file records (release 326) and the
equipment part of `ResetEffects` / `UpdateEquips` / `UpdateArmorSets`.

| file | SHA256 |
|---|---|
| `Lean4Terria/OriginalPlayerEquipment.lean` (new) | `87c5de856606f590e0e549a8027f3bf14f7d4478d10bac18fa6030340261662d` |
| `Lean4Terria/OriginalPlayerEquipment/Model.lean` (new) | `f12712ba02baf4a5cdd4072536f5c3f9146892d0e13c2cf763722b734583dac9` |
| `Lean4Terria/OriginalPlayerEquipment/Tables.lean` (new, generated) | `484225e70261d949427ad1f53f14beeb86bc3b6a34fe75f4fcd5ada67a723cc6` |
| `Lean4Terria/OriginalPlayerFile.lean` (changed) | `40cc1431bfd952fb254d3c1c8681431fc70c57163a9412bb5cd731ea32d19891` |

The player file module as received is kept as `OriginalPlayerFile.before.lean`
(`6ecd9632f1d0e3dfa4fb308cf42f66f743a6ff506eae3633dd2fe3f1d1a07058`).

- Contract: `INTERFACE.md`. Evidence, failures kept and limits: `REPORT.md`. All hashes: `source-sha256.json`.
- File codec: 4 characters written and read back by the original, decoded identically by Lean; 4
  Lean-written characters loaded by the original with status Ok and the written state.
- Effects: 20 timelines, 2,998 real updates; 2,475 fully supported and equal in 103,950 field
  comparisons with no other field changed; 521 reported as unsupported with the same set lookup.
- Negative controls: 86 compiled and linked; 80 rejected at run time; 5 equivalent on the real data,
  1 undetected (a double-precision addition).
- Existing `Archive` call shapes compile unchanged (`CompatCheck.lean`).

Not done here and Root's: holding `Equipment` in the session, calling `apply` in the update at the
`UpdateEquips` position, passing `(equipment := …)` on export, consuming the flags, joint build,
regression, GUI and package acceptance. 629 equippable items and 45 set benefits are outside the
supported list and are reported through `Effects.unsupported`, never dropped silently.

Kept: every capture and all mutant executables (about 10 GB in this directory). No commit.
