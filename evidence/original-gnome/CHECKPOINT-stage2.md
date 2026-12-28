# OriginalGnome stage 2 (AI) — checkpoint 2026-11-20 22:23 (NOT started in Lean)

Stage 1 is released under leafkit/1 (RELEASE.json, verify ACCEPT-WITH-NOTES). Stage 2 was not ported in this session (context
budget). Do NOT edit Probe.cs / Patch.cs / Replay.lean / leaf.json / negatives.json in place without re-releasing: they are bound.

## Ready
- IL: `stage2/il/il-Terraria.NPC.AI_003_Fighters.txt` (624 literals at IL_004d, IL_3ea2, IL_489b, IL_4925, IL_4f10, IL_7ab6, IL_da9c),
  `il-Terraria.NPC.FindFrame.txt`, `il-Terraria.NPC.AI_003_Gnomes_ShouldTurnToStone.txt`.
- Branch facts and the probe pitfalls: COORDINATION.md (top-speed 2.5, no ambient Next(1000), no leap, -8 jump + turn rule,
  height-30 skips the >=32 branch, world-height/gravity pitfalls, frames on the dedicated-server frame height).
- Legacy per-tick probe (.NET 8, not leafkit): GnomeAiProbe.cs + capture_ai.py; smoke scenarios ai-smoke*.json and their
  native.json in ai-*/ (host copies deleted; rerun capture_ai.py to rebuild).

## Plan (one session, Opus)
1. Probe.cs: add kind "ai" (port GnomeAiProbe: declared Tile[,] world rows, player, NewNPC(624) at Bottom, N x UpdateNPC(slot),
   per-tick NPC fields + `RandAfter`/table). The TownNPCProfiles cctor fix in `Ready()` is needed for NewNPC on Mono.
   Patch.cs stays (it only hooks SpawnAnNPC). Add capture {"name": "ai", "cases": "cases-ai.ndjson"}.
2. Lean: `Lean4Terria/OriginalGnome/Ai.lean` (namespace OriginalGnome.Ai): adapt `OriginalAngryBones.update` helpers
   (countStuck, seek, accelerate cap 2.5, stepUp, jumpOver with the 624 -8/turn rule, move, animate) on
   `OriginalGreenSlime.World/Slime`; Callees for the world. Then FindFrame (generic fighter branch), then the stone case.
3. Replay: kind "ai" in Replay.lean; leaf.json `formal` += `Lean4Terria.OriginalGnome.Ai`; replay entries ai-arm64/x86_64.
4. negatives n2 (>=15, float >=2 across Ai.lean), release, verify, lk gc, DATA-ASSESSMENT update.
