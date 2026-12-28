"""Read-only strict regressions against Claude's immutable pre-equipment frozen closure."""
from pathlib import Path
import hashlib, json, os, subprocess, time

root = Path.cwd()
task = root / '.lake/forest-desktop-integration/pickup-dust-client'
bound = task / 'stable-frozen-build'
out = bound / ('root-legacy-check-' + str(os.getpid()))
out.mkdir(exist_ok=False)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
binding = json.loads((bound / 'replay/binding.json').read_text())
exe = bound / 'replay/client-replay'
assert sha(exe) == binding['executableSha256']
receipt = json.loads((bound / 'receipt.json').read_text())
frozen = bound / 'frozen'
actual = {name: sha(frozen / name) for name in receipt['frozenFiles']}
nonsetup_changed = [name for name, digest in actual.items()
                    if not name.endswith('.setup.json') and digest != receipt['frozenFiles'][name]]
assert not nonsetup_changed, nonsetup_changed
record = {'scope': 'Frozen pre-equipment executable; current workspace changes are not tested here.',
          'executableSha256': sha(exe), 'bindingSha256': sha(bound / 'replay/binding.json'),
          'compiledSources': binding['bindings'], 'actualFrozenArtifactHashesBefore': actual,
          'workspaceDriftBefore': [n for n, h in binding['bindings'].items() if sha(root / n) != h],
          'runnerSha256': sha(__file__)}
(out / 'binding.json').write_text(json.dumps(record, indent=2) + '\n')
results = []

def run_case(kind, name, world, trace, reference):
    log = out / (kind + '-' + name + '.log')
    start = time.monotonic()
    with log.open('w') as stream:
        process = subprocess.run([str(exe), str(world), str(trace)], cwd=root,
                                 stdout=stream, stderr=subprocess.STDOUT)
    row = {'kind': kind, 'scenario': name, 'reference': reference,
           'worldSha256': sha(world), 'traceSha256': sha(trace),
           'exitCode': process.returncode, 'seconds': round(time.monotonic() - start, 3),
           'log': str(log), 'tail': log.read_text()[-2200:]}
    results.append(row)
    (out / 'results.json').write_text(json.dumps(results, indent=2) + '\n')
    print(kind, name, process.returncode, row['tail'][-400:].replace('\n', ' | '), flush=True)

previous = json.loads((task / 'client-replay-20261119-111649-24614/results.json').read_text())
for case in previous:
    capture = Path(case['run'])
    data = json.loads((capture / 'native.json').read_text())
    data['declaredClientEvents'] = str(capture / 'client-events.ndjson')
    data['declaredTextures'] = json.loads((capture / 'textures.json').read_text())
    data['declaredNormalizedLights'] = True
    trace = out / (capture.name + '-declared.json')
    trace.write_text(json.dumps(data) + '\n')
    run_case('client', data['scenario'], capture / 'world.wld', trace, str(capture))

fixtures = root / '.lake/forest-desktop-integration/candle-removal-interaction'
for manifest in ['capture-y_right_click.json', 'capture-batch-0aaec253d0e0c0c6.json']:
    for case in json.loads((fixtures / manifest).read_text()):
        run_case('ui', case['scenario'], Path(case['world']), Path(case['trace']), str(fixtures / manifest))

record['frozenArtifactsChangedDuringRun'] = [n for n, h in actual.items() if sha(frozen / n) != h]
record['executableUnchangedDuringRun'] = sha(exe) == binding['executableSha256']
(out / 'binding.json').write_text(json.dumps(record, indent=2) + '\n')
print('RESULTS', out / 'results.json', flush=True)
raise SystemExit(0 if all(r['exitCode'] == 0 for r in results)
                 and not record['frozenArtifactsChangedDuringRun']
                 and record['executableUnchangedDuringRun'] else 1)
