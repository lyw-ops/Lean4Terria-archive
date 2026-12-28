# Main A handover checkpoint (Claude, 2026-11-20)

State: PAUSED by the user (via Root). Disk full (ENOSPC) since the negatives archiving; cleanup is owned by the
user and Root. Do not rerun .lake/disk-archive/archive_negatives.py: it is counterproductive for APFS-cloned files.

## Done
- G01 package 4 (rain/wind): FROZEN, Root ACCEPT-WITH-NOTES — weather-runtime/RELEASE.md, receipt
  pickup-dust-client/weather-frozen-build/receipt.json (442c825f…).
- Sockets S00–S05 DONE (.lake/root-brain/SOCKET-REQUESTS.md; socket-runtime/NOTES.md, dev-s0N.log, full-test-s0N.log).
- Angry Bones door sounds fixed (luck_contact_bones_long PASS 400); G02 start: L4 underground spawner wired
  (g02-runtime/NOTES.md). Last dev regression g02-runtime/captures-2.txt: 84/85 (only death_lava_coins).
- Code merged by Root into main (lyw-ops/Lean4Terria#3, d59dc8c). Source sha256 at pause: see the last
  entry of .lake/original-world-time-weather/COORDINATION.md.

## Open
- Freeze + caller negatives + RELEASE for the G02-start + S00–S05 package (not started).
- Wire Root-accepted: OriginalTownNpcSpawn, OriginalEyeOfCthulhu, OriginalWiringSwitches, OriginalTravelMerchant,
  OriginalBestiaryProgress (census). HomelessNpc on hold.
- Actors when delivered: zombie variants (189 first), Granite Elemental 483, cavern enemies, rain NPCs 223–225, Gnome 624.
- B leaf follow-ups: BowUse sound split point, PlayerArrows hit sounds; Item_5 voice in native/desktop.c.
- Disk archive: no full report (run crashed). Archived cases = dirs with build-products.manifest.json; one partial
  build-products.tar.zst without manifest (Root handles). Reports: .lake/disk-archive/report-*.json.
- Uncommitted at pause: .gitignore and HANDOFF.md (Root's edits). The user asked me to commit and push; that is on hold because of the disk.

## Practices
lockf -k .lake/root-brain/build.lock for shared builds; harness runs `python3 timeline.py NAME --audio` (no -I);
dev loop: death-runtime/dev-replay.sh + run-dev.sh; regression runner g02-runtime/dev-all.sh (EXE=…).
