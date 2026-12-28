"""Second runtime attempt of the 38 caller negatives with the strict driver (HurtReplay.lean baef7090…,
fallStart compared whenever the capture has it). Nothing is recompiled: each case's already compiled
mutant object (caller-negatives/<case>/<Module>.o, hash checked against what the first run linked) is
linked with replay-strict/Replay.o in place of replay/Replay.o, and run on the same capture.
The first run's results (caller-negatives/results.json: 37 of 38 detected, one SURVIVED) are not touched.
usage (repository root): python3 .../hurt-runtime/relink-negatives-strict.py"""
from pathlib import Path
import hashlib, json, os, shlex, subprocess, sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path.cwd() / '.lake/forest-desktop-integration/pickup-dust-client'))
import frozen_verify

ROOT = Path.cwd()
HERE = ROOT / '.lake/forest-desktop-integration/hurt-runtime'
assert Path(__file__).resolve().parent == HERE, 'run from the repository root'
BOUND = ROOT / '.lake/forest-desktop-integration/pickup-dust-client/hurt-frozen-build-r4'
OLD, NEW = HERE / 'replay', HERE / 'replay-strict'
FIRST = HERE / 'caller-negatives'
TRACES = HERE / 'client-replay-20261119-160245-47716'      # the strict driver's own baseline run
OUT = HERE / 'caller-negatives-strict-driver'
OUT.mkdir(exist_ok=False)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
binding = json.loads((NEW / 'binding.json').read_text())
assert binding['frozenReceiptSha256'] == sha(BOUND / 'receipt.json') and binding['executableSha256'] == sha(NEW / 'client-replay')
first = json.loads((FIRST / 'results.json').read_text())
runs = json.loads((TRACES / 'results.json').read_text())
env = {k: v for k, v in os.environ.items() if k not in ('LEAN_SRC_PATH', 'LAKE', 'LAKE_HOME')}
env.update(LEAN_PATH=str(BOUND / 'frozen/build/lib/lean'), LEAN_CC='/usr/bin/clang')
results = []
for case in first:
    name, module = case['name'], case['module']
    d = OUT / name
    d.mkdir()
    obj = FIRST / name / (module + '.o')
    before = sha(obj)
    args = shlex.split((FIRST / name / 'Replay.rsp').read_text())
    assert args.count(str(OLD / 'Replay.o')) == 1 and args.count(str(obj)) == 1, name
    swapped = [str(NEW / 'Replay.o') if x == str(OLD / 'Replay.o') else x for x in args]
    (d / 'Replay.rsp').write_text('\n'.join(shlex.quote(x) for x in swapped) + '\n')
    exe = d / 'replay'
    assert not frozen_verify.verify(BOUND)[1]
    with (d / 'link.log').open('w') as log:
        linked = subprocess.run(['leanc', '-o', str(exe), '@' + str(d / 'Replay.rsp'), '-mmacosx-version-min=15.0'],
                                cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT).returncode == 0
    entry = next(t for t in runs if Path(t['run']).name + '-declared.json' == Path(case['trace']).name)
    trace = TRACES / (Path(entry['run']).name + '-declared.json')
    row = {'name': name, 'module': module, 'mutantObject': str(obj), 'mutantObjectSha256': before, 'relinked': linked,
           'strictDriverSha256': binding['replaySourceSha256'], 'firstRunDetected': case['detected'],
           'firstRunFirstDifference': case.get('firstDifference', '')}
    if linked:
        with (d / 'runtime.log').open('w') as log:
            r = subprocess.run([str(exe), str(Path(entry['run']) / 'world.wld'), str(trace)], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
        output = (d / 'runtime.log').read_text()
        line = output.splitlines()[0][:300] if output else ''
        baseline = '' if entry['exitCode'] == 0 else entry['tail'].splitlines()[0][:300]
        row.update(exitCode=r.returncode, firstDifference=line, baselineExitCode=entry['exitCode'], baselineFirstLine=baseline,
                   detected=r.returncode != 0 and 'MISMATCH' in output and line != baseline, executableSha256=sha(exe), trace=str(trace))
    else:
        row['detected'] = False
    assert sha(obj) == before and not frozen_verify.verify(BOUND)[1]
    results.append(row)
    (OUT / 'results.json').write_text(json.dumps(results, indent=2) + '\n')
    print(name, 'LINKED' if linked else 'LINK-FAILED', 'DETECTED' if row['detected'] else 'not detected',
          '(first run: ' + ('detected' if case['detected'] else 'SURVIVED') + ')', '|', row.get('firstDifference', '')[:110], flush=True)
print(sum(r['detected'] for r in results), '/', len(results), 'detected with the strict driver;',
      sum(not r['relinked'] for r in results), 'link failures; first run:', sum(c['detected'] for c in first), '/', len(first))
