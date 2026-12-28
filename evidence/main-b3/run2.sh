#!/bin/bash
# main-b3 verification chain on the final B3 sources; each shared step takes the build lock separately.
cd ~/Lean4Terria
L="lockf -k .lake/root-brain/build.lock"
E=.lake/main-b3/entry; W=.lake/original-player-death-client/run-death_contact-02ke424f/world.wld
echo "== build $(date)"; $L lake build Lean4Terria.OriginalDesktop 2>&1 | grep -v "^✔" | tail -5
echo "== dev-replay build + entry links $(date)"
$L bash -c "bash .lake/forest-desktop-integration/death-runtime/dev-replay.sh .lake/forest-desktop-integration/death-runtime/DeathReplay.lean && for d in EntryPotionReplay EntryBossReplay EntryBowReplay; do bash $E/link.sh $E/\$d.lean; done" 2>&1 | tail -5
echo "== entry replays $(date)"
for a in arm64-ysjavfb4 x86_64-ynjds4ni; do $E/bin-EntryPotionReplay/EntryPotionReplay $W .lake/original-potion-buffs/mono-$a/corpus.txt 10 > $E/final-potion-$a.log 2>&1; echo "potion $a rc=$?"; tail -3 $E/final-potion-$a.log; done
for c in main-arm64-20261120-023015 main-x86_64-20261120-024833 terrain-arm64-20261120-031701 terrain-x86_64-20261120-031727; do $E/bin-EntryBossReplay/EntryBossReplay $W .lake/original-eye-of-cthulhu/captures/$c/corpus.ndjson > $E/final-boss-$c.log 2>&1; echo "boss $c rc=$?"; tail -1 $E/final-boss-$c.log; done
for a in arm64-2yowc7nq x86_64-_4dijmjp; do $E/bin-EntryBowReplay/EntryBowReplay $W .lake/original-bow-use/mono-$a/native.json > $E/final-bow-$a.log 2>&1; echo "bow $a rc=$?"; tail -3 $E/final-bow-$a.log; done
for a in arm64-scuukt3i x86_64-uhaapfv9; do $E/bin-EntryBowReplay/EntryBowReplay $W .lake/original-bow-arrow-audio/mono-$a/native.json > $E/final-bowaudio-$a.log 2>&1; echo "bowaudio $a rc=$?"; tail -3 $E/final-bowaudio-$a.log; done
echo "== dev regression $(date)"
$L bash -c "EXE=~/Lean4Terria/.lake/forest-desktop-integration/death-runtime/dev/replay bash .lake/forest-desktop-integration/g02-runtime/dev-all.sh .lake/forest-desktop-integration/g02-runtime/captures-2.txt" > .lake/main-b3/dev-b3-final.log 2>&1; cat .lake/main-b3/dev-b3-final.log
echo "== full test $(date)"
$L bash -c "lake build lean4terria_test && lake exe lean4terria_test && lake build tests-player && lake exe tests-player; echo exit=\$?" > .lake/main-b3/full-test-b3.log 2>&1; grep -v "^✔" .lake/main-b3/full-test-b3.log | tail -6
echo "== done $(date)"
