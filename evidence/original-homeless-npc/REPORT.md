# OriginalHomelessNpc — REPORT (leafkit/1, tier float)

Original: Terraria 1.4.5.8 desktop, `WorldGen.SpawnHomelessNPC` (gates, spot search, `NPC.NewNPC` draw counts, `QuickFindHome`
through `OriginalHousing`, arrival announcement, progression event 8, `SpawnTownNPC` result 0/1 boundary) and
`WorldGen.UnspawnHomelessNPC`. Formal source: `Lean4Terria/OriginalHomelessNpc.lean`. Caller contract: `INTERFACE.md`.

## What changed in this release (2026-11-21)
The leaf was first released before leafkit (captures on a .NET 8 host with a DispatchProxy asset stub, legacy adapter; kept in
`legacy-release/`). It is now a real leafkit/1 leaf. Every row was recaptured on the leafkit host (Steam Mono 6.13, sandbox, APFS clone of
the vanilla Terraria.exe).
- `Probe.cs` was ported from `HomelessProbe.cs` (modes hspawn/hunspawn, same world construction). `cases.ndjson` has 3843 worlds
  (`gen_cases.py`, from the six legacy scenario files).
- `Patch.cs` (Cecil) replaces only drawing/UI side effects:
  1. In the 3 town-NPC profile constructors (`LegacyNPCProfile`, `TransformableNPCProfile`, `VariantNPCProfile`), the 6
     `Main.Assets.Request<Texture2D>(name, mode)` calls become `pop; pop; pop; ldnull`. The arguments are still evaluated, the result
     is null, and the rest of each constructor runs. This is the same effect as the legacy host's null proxy. IL is in
     `il-Terraria.GameContent.Profiles+*.txt`.
     - The first conversion attempt skipped the whole constructors (`Patch.v1-skipbody.cs.bak`). That left
       `VariantNPCProfile._variants` null, so `RollVariation` threw for 58 town-pet births (637/638/656) where the legacy rows had none.
       The first full arm64 corpus (`captures/main-arm64-20261120-221705`, no capture.json) showed this and was discarded.
  2. `RemadeChatMonitor.NewTextMultiline` is skipped: the chat window measures text with a font that headless runs do not have.
  3. Two entry hooks only observe, and the bodies still run. They record the `NetworkText` key passed to
     `ChatHelper.BroadcastChatMessage` and every `AchievementsHelper.NotifyProgressionEvent(id)`. They are new in this release (fields
     `announce`, `events`), and they turn the two legacy "no observable" survivors (`announcement-range`, `housed-event-ignored`) into
     detections.
- The formal module gained `announcementKey` / `unspawnAnnouncementKey` (the keys at IL_0806..0854 of SpawnHomelessNPC and
  IL_0175..01a2 of UnspawnHomelessNPC). `Replay.lean` compares them, and the event list, on every record, including refusals,
  which must have broadcast nothing.

## Results
- Captures: `captures/main-arm64-20261120-232103` and `captures/main-x86_64-20261120-232106`, 3843 records each. The two corpora
  are **byte-identical** (same plaintext sha256 `6cb4c1f1…`).
- Cross-check against the legacy .NET 8 rows (`compare_legacy.py`): spawn 1500/1500, spawn2 615/615, spawn3 138/138,
  spawn4 644/644, spawn5 46/46, unspawn 900/900 equal on every legacy field.
- Replay (`builds/b1`, both arches): `PASS spawn cases 1500 … births 568; spawn2 615 … births 576, bothRefuse 39; spawn3 138 … births 33;
  spawn4 644 … births 480, homed 115, arrivals 80; spawn5 46 … births 46, homed 18; unspawn 900 … removed 235, cleared 277`.
- Negatives `n1`: 70 mutants (66 legacy controls, 2 float, 2 for the announcement keys) in 9 categories (float 3). Results: 68 DETECTED, 2 SURVIVED,
  both declared as holes (`leaf.json` `holes`):
  - `housed-new-npc-category-zero`: the newcomer's own housing category matters only if another housed NPC's home equals
    `bestX/bestY`. ScoreRoom caps every spot within 3 columns of a shared occupant at score 1, so that spot wins only in a room whose
    every valid spot lies within 3 columns of the occupant. No capture builds such a room.
  - `housed-new-npc-not-homeless`: QuickFindHome writes `homeless` on every path past its entry guard. The input value survives only
    when the guard fails (the home tile is within 10 tiles of the left, top or right edge, or at or below maxTilesY), and no capture
    puts the home tile there. This was declared "equivalent" in the legacy release. That was not exact, so it is a hole here.
- Not equivalent, no undeclared survivors, no build failures.

## Limits
See `leaf.json` `limits`: Truffle (160) excluded, prioritized types 37 and 142 not exercised; the announcement is compared by key, not by
localized text; native room-check NullReferenceExceptions are replayed as Lean refusals.
