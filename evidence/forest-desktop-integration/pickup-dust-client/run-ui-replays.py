"""Strict production replays. Keep every run, including failures, in a new directory."""
from pathlib import Path
import datetime
import hashlib
import json
import os
import subprocess
import time

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
FIXTURES = ROOT / '.lake/forest-desktop-integration/candle-removal-interaction'
out = HERE / ('replay-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S') + '-' + str(os.getpid()))
out.mkdir()
exe = HERE / 'build/candle-replay'
source = HERE / 'build/source-sha256.json'
bindings = json.loads(source.read_text())
for name, expected in bindings.items():
    assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected, name
(out / 'source-sha256.json').write_bytes(source.read_bytes())
results = []
for manifest in ['capture-y_right_click.json', 'capture-batch-0aaec253d0e0c0c6.json']:
    for case in json.loads((FIXTURES / manifest).read_text()):
        log = out / (case['scenario'] + '.log')
        started = time.time()
        with log.open('w') as stream:
            process = subprocess.run([str(exe), case['world'], case['trace']],
                                     stdout=stream, stderr=subprocess.STDOUT)
        result = {**case, 'exitCode': process.returncode,
                  'seconds': round(time.time() - started, 3), 'log': str(log),
                  'tail': log.read_text()[-1800:]}
        results.append(result)
        (out / 'results.json').write_text(json.dumps(results, indent=2) + '\n')
        print(case['scenario'], process.returncode, result['tail'][-1300:], flush=True)
print('RESULTS', out / 'results.json', flush=True)
raise SystemExit(0 if all(row['exitCode'] == 0 for row in results) else 1)
