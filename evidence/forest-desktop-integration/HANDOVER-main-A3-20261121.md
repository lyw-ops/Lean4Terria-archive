# Main A3 handover (Claude, 2026-11-21 ~00:5x)

Done: G02 coverage 2 (negatives 11/13, 2 declared equivalent; g02-release/RELEASE.md "Coverage 2"),
TownNpcSpawn + WiringSwitches wiring (a3-wiring/NOTES.md), dev 84/85 + full test + tests-player pass,
S07 B-ZONEs accessory-move-begin / accessory-move-finish opened (OriginalSession updatePlayer; SOCKET-REQUESTS S07).
Data: a3-wiring/DATA-ASSESSMENT.md. No commit.

Open for A (successor):
1. Root request (2026-11-21): held potion after the last drink. Vanilla PlayerDrawLayers.DrawPlayer_27_HeldItem does
   not read Item.stack, so the bottle stays drawn until the drink animation ends; the session empties the slot at once
   (B3 EntryPotionReplay: 1147 / 12362 frames). Fix = keep a count-0 stack in the slot until the vanilla clear point and
   audit every session reader that assumes count > 0 (inventory, equipped, selected, draw, pickup merge, export).
2. Make the per-tick town spawn exact: needs an owner of WorldGen.UpdateWorld's `UpdateWorldGen` stream (random tile
   updates), or for replays a recorded+declared UpdateWorldGen stream (candlelib STREAMS lacks it). Boundaries are
   named meanwhile (State.worldGenBoundaries).
3. Lever/switch: no session capture presses one (leaf corpus only); native Mech (type 28) voice + mechPlaying backend
   query missing (Desktop reports the refusal); ordinary-block reframing after actuation has no owner (named).
4. Earlier A items still open: revolverCritChanceBonus -= 2 on a 0 roll; downedBoss1/EoCKilledToday not saved;
   bossChats not shown; jellyfishCageMode owner (B S01 note).
5. g02-runtime/captures-2.txt still names the ~/Documents alias; use a3-wiring/captures-3.txt (repo paths).
