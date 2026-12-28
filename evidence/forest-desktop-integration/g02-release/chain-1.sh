#!/bin/bash
# G02-start + S00–S05 freeze chain, part 1 (Claude main A2, 2026-11-20). Each log is kept.
set -u
cd ~/Lean4Terria
T=.lake/forest-desktop-integration/pickup-dust-client
N=.lake/forest-desktop-integration/g02-release
lockf -k .lake/root-brain/build.lock python3 $T/bound-build.py g02-frozen-build > $N/bound-build-1.log 2>&1; echo "bound-build exit $?" >> $N/bound-build-1.log
bash $T/build-replay.sh $T/g02-frozen-build $N/replay .lake/forest-desktop-integration/death-runtime/DeathReplay.lean > $N/build-replay-1.log 2>&1; echo "build exit $?" >> $N/build-replay-1.log
python3 $N/run-replays.py $(cat $N/captures.txt) > $N/replays-frozen-1.log 2>&1; echo "replays exit $?" >> $N/replays-frozen-1.log
echo chain-1-done
