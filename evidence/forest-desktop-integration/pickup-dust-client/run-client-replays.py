"""Compare new native observations with a particular frozen production executable.

Record its exact bindings and any later workspace drift. A pass is about this
binary snapshot, not an automatic certification of concurrently edited sources.
"""
from pathlib import Path
import datetime
import hashlib
import json
import os
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
exe = HERE / 'build/candle-replay'
stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S') + '-' + str(os.getpid())
out = HERE / ('client-replay-' + stamp)
out.mkdir()
bindings = json.loads((HERE / 'build/source-sha256.json').read_text())
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
drift = [name for name, digest in bindings.items() if sha(ROOT / name) != digest]
(out / 'binary-receipt.json').write_text(json.dumps({
    'executableSha256': sha(exe), 'bindings': bindings, 'currentWorkspaceDrift': drift,
    'scope': 'this frozen linked executable; later workspace edits need a new build'
}, indent=2) + '\n')
(out / 'Replay-tested.c').write_bytes((HERE / 'build/Replay.c').read_bytes())
results = []
for arg in sys.argv[1:]:
    run = Path(arg).resolve()
    native = json.loads((run / 'native.json').read_text())
    native['declaredClientEvents'] = str(run / 'client-events.ndjson')
    native['declaredTextures'] = json.loads((run / 'textures.json').read_text())
    # Final captures record the actual LightingEngine.AddLight entry, including
    # Torch overload conversion; do not compare only the RGB wrapper subset.
    native['declaredNormalizedLights'] = True
    trace = out / (run.name + '-declared.json')
    trace.write_text(json.dumps(native) + '\n')
    log = out / (run.name + '.log')
    start = time.time()
    with log.open('w') as stream:
        process = subprocess.run([str(exe), str(run / 'world.wld'), str(trace)],
                                 stdout=stream, stderr=subprocess.STDOUT)
    result = {'run': str(run), 'source': native.get('sourceAssembly'),
              'flags': native.get('nativeClient'), 'scenario': native['scenario'],
              'frames': len(native['rows']), 'exitCode': process.returncode,
              'seconds': round(time.time() - start, 3), 'log': str(log),
              'tail': log.read_text()[-2000:]}
    results.append(result)
    (out / 'results.json').write_text(json.dumps(results, indent=2) + '\n')
    print(result['scenario'], process.returncode, result['tail'][-1300:], flush=True)
print('RESULTS', out / 'results.json', flush=True)
raise SystemExit(0 if all(row['exitCode'] == 0 for row in results) else 1)
