#!/bin/bash
# Evidence chain of the weather-stage (package 4) frozen candidate (Claude, 2026-11-19). Each log is kept.
set -u
cd ~/Documents/ChatGPT/Lean4Terria
T=.lake/forest-desktop-integration/pickup-dust-client
N=.lake/forest-desktop-integration/weather-runtime
bash $T/build-replay.sh $T/weather-frozen-build $N/replay .lake/forest-desktop-integration/death-runtime/DeathReplay.lean > $N/build-replay-1.log 2>&1; echo "build exit $?" >> $N/build-replay-1.log
python3 $N/run-replays.py $(cat $N/captures.txt) > $N/replays-frozen-1.log 2>&1; echo "replays exit $?" >> $N/replays-frozen-1.log
R=$(ls -td $N/client-replay-* | head -1); R=$(basename $R)
python3 $N/negatives.py weather-frozen-build replay caller-negatives $R > $N/negatives-run-1.log 2>&1; echo "negatives exit $?" >> $N/negatives-run-1.log
bash $T/build-replay.sh $T/weather-frozen-build > $N/root-driver-build.log 2>&1; echo "root driver build exit $?" >> $N/root-driver-build.log
sed 's/ROOT = HERE.parents\[3\]/ROOT = HERE.parents[3]/' $T/stable-frozen-build/run-replays.py > $T/weather-frozen-build/run-replays.py
(cd $T && python3 - <<'PY' > ../weather-runtime/regression-nine-cases.log 2>&1
import json,subprocess,sys
runs=[x['run'] for x in json.load(open('client-replay-20261119-131210-73052/results.json'))]
S='~/Documents/ChatGPT/Lean4Terria/.lake/original-snow-ice-client/'
runs+=[S+'run-client_pick_snow-19x4mbbh',S+'run-client_pick_ice-d4w83pdn']
r=subprocess.run([sys.executable,'weather-frozen-build/run-replays.py']+runs); print('nine exit',r.returncode)
PY
)
python3 - > $N/full-test-source-check.txt <<'PY'
import json,hashlib
from pathlib import Path
r=json.load(open('.lake/forest-desktop-integration/pickup-dust-client/weather-frozen-build/receipt.json'))
print('workspace drift against the frozen bindings before the full test:', [n for n,d in r['bindings'].items() if not Path(n).is_file() or hashlib.sha256(Path(n).read_bytes()).hexdigest()!=d])
PY
(lockf -k .lake/root-brain/build.lock env -u LEAN_CC lake build lean4terria_test > $N/full-test.log 2>&1 && lockf -k .lake/root-brain/build.lock env -u LEAN_CC lake exe lean4terria_test >> $N/full-test.log 2>&1; echo "exit $?" >> $N/full-test.log)
echo chain-done
