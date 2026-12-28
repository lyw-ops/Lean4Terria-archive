#!/bin/bash
# Build the client replay driver against a FROZEN application build only.
#   build-replay.sh [FROZEN_BUILD_DIR [OUT_DIR [REPLAY_SOURCE]]]
# FROZEN_BUILD_DIR is a directory made by bound-build.py (default: stable-frozen-build). The driver is
# elaborated with LEAN_PATH set to the frozen oleans alone (no `lake env`, which would add the live
# .lake/build), compiled, and linked with the frozen response file in which only the Main object is
# replaced. binding.json records the frozen receipt, the hashes of what was really compiled and linked,
# and, separately, how the workspace differs from the frozen sources now. Nothing is deleted.
set -euo pipefail
cd -- ~/Documents/ChatGPT/Lean4Terria
task=.lake/forest-desktop-integration/pickup-dust-client
bound="${1:-$task/stable-frozen-build}"
out="${2:-$bound/replay}"
source="${3:-$task/Replay.lean}"
frozen="$(cd "$bound/frozen" && pwd -P)"
mkdir -p "$out"
out="$(cd "$out" && pwd -P)"
python3 - "$bound" <<'PY'
import json, sys
receipt = json.load(open(sys.argv[1] + '/receipt.json'))
assert receipt.get('frozen') is True and not receipt['sourceDriftDuringBuild'], 'not a frozen build'
PY
# every frozen file, setup JSONs included (their rewritten hash), before anything is compiled
python3 "$task/frozen_verify.py" "$bound" before-elaboration > "$out/frozen-verify-before.json"
cp "$source" "$out/Replay.lean"
( unset LEAN_SRC_PATH LAKE LAKE_HOME; export LEAN_PATH="$frozen/build/lib/lean"
  lean -c "$out/Replay.c" -o "$out/Replay.olean" "$out/Replay.lean" > "$out/elab.log" 2>&1 )
LEAN_CC=/usr/bin/clang leanc -O3 -c "$out/Replay.c" -o "$out/Replay.o" -mmacosx-version-min=15.0 > "$out/cc.log" 2>&1
python3 - "$bound" "$out" "$source" <<'PY'
from pathlib import Path
import hashlib, json, shlex, sys
root = Path.cwd()
bound, out, source = Path(sys.argv[1]).resolve(), Path(sys.argv[2]), Path(sys.argv[3])
frozen = bound / 'frozen'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
receipt = json.loads((bound / 'receipt.json').read_text())
args = shlex.split((frozen / 'app.rsp').read_text())
main = str(frozen / 'build/ir/Main.c.o.export')
assert args.count(main) == 1
args = [str(out / 'Replay.o') if a == main else a for a in args]
live = str(root / '.lake/build') + '/'
assert not any(a.startswith(live) for a in args), 'the response file names the live build'
(out / 'Replay.rsp').write_text('\n'.join(shlex.quote(a) for a in args) + '\n')
drift = sorted(n for n, digest in receipt['bindings'].items() if not (root / n).is_file() or sha(root / n) != digest)
(out / 'binding.json').write_text(json.dumps({
    'frozenBuild': str(bound), 'frozenReceiptSha256': sha(bound / 'receipt.json'),
    'testedExecutableOfThatBuild': receipt['executableSha256'],
    'leanPath': str(frozen / 'build/lib/lean'), 'responseFile': str(out / 'Replay.rsp'),
    'replaySource': str(source), 'replaySourceSha256': sha(out / 'Replay.lean'),
    'replayObjectSha256': sha(out / 'Replay.o'),
    'bindings': receipt['bindings'],
    'workspaceDriftAtReplayBuild': drift,
    'scope': 'bindings are the sources the frozen objects and oleans were compiled from; workspace drift lists files that differ from them now and are NOT part of this executable'
}, indent=2) + '\n')
PY
LEAN_CC=/usr/bin/clang leanc -o "$out/client-replay" @"$out/Replay.rsp" -mmacosx-version-min=15.0 > "$out/link.log" 2>&1
# and once more after the link
python3 "$task/frozen_verify.py" "$bound" after-link > "$out/frozen-verify-after.json"
python3 - "$out" <<'PY'
from pathlib import Path
import hashlib, json, sys
out = Path(sys.argv[1])
b = json.loads((out / 'binding.json').read_text())
b['frozenVerification'] = [json.loads((out / n).read_text()) for n in ('frozen-verify-before.json', 'frozen-verify-after.json')]
b['executableSha256'] = hashlib.sha256((out / 'client-replay').read_bytes()).hexdigest()
(out / 'binding.json').write_text(json.dumps(b, indent=2) + '\n')
print('built', out / 'client-replay', 'workspace drift:', b['workspaceDriftAtReplayBuild'])
PY
