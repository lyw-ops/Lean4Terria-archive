"""Run native client captures through the replay that was built from the frozen closure only.

usage: run-replays.py RUN_DIR ...   (each RUN_DIR holds world.wld, native.json, client-events.ndjson, textures.json)
Same declared-trace preparation as ../run-client-replays.py; the executable and its binding come from
replay/ next to this file. binary-receipt.json records the binding and the workspace drift at run time.
"""
from pathlib import Path
import datetime, hashlib, json, os, subprocess, sys, time

HERE = Path('~/Documents/ChatGPT/Lean4Terria/.lake/forest-desktop-integration/weather-runtime')
ROOT = Path('~/Documents/ChatGPT/Lean4Terria')
exe = HERE / 'replay/client-replay'
binding = json.loads((HERE / 'replay/binding.json').read_text())
sha = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()
assert sha(exe) == binding['executableSha256'], 'the replay executable is not the bound one'
stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S') + '-' + str(os.getpid())
out = Path('~/Documents/ChatGPT/Lean4Terria/.lake/forest-desktop-integration/root-review/weather-g01/rerun-' + stamp)
out.mkdir()
drift = sorted(n for n, digest in binding['bindings'].items() if not (ROOT / n).is_file() or sha(ROOT / n) != digest)
(out / 'binary-receipt.json').write_text(json.dumps({
    'executableSha256': sha(exe), 'frozenBuild': binding['frozenBuild'],
    'frozenReceiptSha256': binding['frozenReceiptSha256'], 'replaySourceSha256': binding['replaySourceSha256'],
    'bindings': binding['bindings'], 'currentWorkspaceDrift': drift,
    'scope': 'the executable linked from the frozen closure; workspace drift is reported, not tested'
}, indent=2) + '\n')
results = []
for arg in sys.argv[1:]:
    run = Path(arg).resolve()
    native = json.loads((run / 'native.json').read_text())
    native['declaredClientEvents'] = str(run / 'client-events.ndjson')
    native['declaredTextures'] = json.loads((run / 'textures.json').read_text())
    native['declaredNormalizedLights'] = True
    trace = out / (run.name + '-declared.json')
    trace.write_text(json.dumps(native) + '\n')
    log = out / (run.name + '.log')
    start = time.time()
    with log.open('w') as stream:
        # the driver opens project-relative resources (fonts): always run it from the repository root
        process = subprocess.run([str(exe), str(run / 'world.wld'), str(trace)], cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT)
    result = {'run': str(run), 'source': native.get('sourceAssembly'), 'flags': native.get('nativeClient'),
              'scenario': native['scenario'], 'frames': len(native['rows']), 'exitCode': process.returncode,
              'seconds': round(time.time() - start, 3), 'log': str(log), 'tail': log.read_text()[-2000:]}
    results.append(result)
    (out / 'results.json').write_text(json.dumps(results, indent=2) + '\n')
    print(result['scenario'], process.returncode, result['tail'][-400:].strip().replace('\n', ' | '), flush=True)
print('RESULTS', out / 'results.json', flush=True)
raise SystemExit(0 if all(row['exitCode'] == 0 for row in results) else 1)
