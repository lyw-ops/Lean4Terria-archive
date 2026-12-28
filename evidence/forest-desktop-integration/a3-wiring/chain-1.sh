#!/bin/bash
# main-a3 dev regression chain (TownNpcSpawn + WiringSwitches wiring). Logs kept here.
set -u
cd ~/Lean4Terria
A=.lake/forest-desktop-integration/a3-wiring; D=.lake/forest-desktop-integration/death-runtime
L="lockf -k .lake/root-brain/build.lock"
echo "== dev build $(date)"
$L bash $D/dev-replay.sh $D/DeathReplay.lean > $A/dev-build-1.log 2>&1; echo "dev build exit $?" >> $A/dev-build-1.log
EXE=$D/dev/replay bash .lake/forest-desktop-integration/g02-runtime/dev-all.sh $A/captures-3.txt > $A/dev-all-1.log 2>&1
echo "== full test $(date)"
$L bash -c "lake build lean4terria_test && lake exe lean4terria_test && lake build tests-player && lake exe tests-player; echo exit=\$?" > $A/full-test-1.log 2>&1
echo "== done $(date)"
