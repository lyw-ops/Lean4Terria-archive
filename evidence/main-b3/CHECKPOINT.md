# main-b3 checkpoint (interim, 2026-11-20)
- Session/Desktop build OK under lock (build-session-1, build-desktop-1/2 logs here).
- B3 edit (B-ZONE projectiles-bow, OriginalSession.lean useSuspiciousEyeItem): night branch wired to A's
  State.placeEyeOfCthulhu via combat.eyeEnv + eyeSpawnTiles + useSuspiciousEye; boundaries: audible roar
  PlaySound(15) (no checked backend), every NPC slot from 1 in use. Desktop rebuilt OK (build-desktop-2.log).
- Entry drivers (typecheck OK) in .lake/main-b3/entry/: EntryPotionReplay, EntryBossReplay, EntryBowReplay;
  link with `lockf -k .lake/root-brain/build.lock bash .lake/main-b3/entry/link.sh DRIVER.lean` (after build-macos).
- Dev regression running: .lake/main-b3/dev-b3.log.
- Asked main-a2 about native Item_5 voice (not landed yet).
- Entry results so far (pre-potion-fix build): boss day/gate PASS (boss-main-arm64-2.log); bow v1 835 frames/18 shots all
  fields PASS except stream draw count (double Next(3), S09 → A) (bow-arm64-5.log); bow audio 873 frames/14 shots/11 Item_5
  volume+pan PASS, stream count fails same cause (bowaudio-arm64-3.log); potion: 20 failures = Cursed-press bug (fixed in
  source, not yet rebuilt) + altFunctionUse fuzz (now not-at-entry) (potion-arm64-2.log).
- Source edits pending build: useBuffPotionItem raw press + HasBufferedChange; S06/S08 doc fix (Next(3) is A's).
- SOCKET-REQUESTS: S09 OPEN + "B3 自改记录" written; main-a2 messaged twice (Item_5 voice, S09).
