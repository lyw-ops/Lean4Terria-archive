from pathlib import Path
import hashlib, json, datetime

base = Path('.lake/original-spawn-luck')
release = json.loads((base / 'RELEASE.json').read_text())
checks = []

def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda: f.read(1048576), b''): h.update(chunk)
    return h.hexdigest()

def check(path, expected, kind):
    path = Path(path)
    actual = sha(path) if path.exists() else None
    checks.append(dict(path=str(path), kind=kind, expected=expected, actual=actual, match=actual == expected))

for name, entry in release['changedSources'].items(): check(name, entry['after'], 'formal source')
for name, h in release['artifacts'].items(): check(base / name, h, 'release artifact')
identity = release['originalMethodIdentity']
for name, h in identity['methods'].items(): check(Path(identity['dump']) / name, h, 'native IL')
receipts = [(release['privateBuild']['receipt'], release['privateBuild']['receiptSha256'])]
receipts += [(v['receipt'], v['receiptSha256']) for v in release['positive']['sessionMirror'].values()]
for path, h in receipts:
    path = Path(path)
    check(path, h, 'receipt')
    r = json.loads(path.read_text())
    for key in ['responseFile', 'executable']: check(r[key]['path'], r[key]['sha256'], key)
    for module in r['modules']:
        relative = module['module'].replace('.', '/')
        for key, target in [('source', module['source']), ('olean', path.parent / 'lib' / (relative + '.olean')),
                            ('c', path.parent / 'ir' / (relative + '.c')), ('object', path.parent / 'ir' / (relative + '.o'))]:
            check(target, module[key + 'Sha256'], key)
    for extra in r.get('linkExtra', []):
        if 'sha256' in extra: check(extra['arg'], extra['sha256'], 'extra linked input')
check(release['positive']['unitCorpus'], release['positive']['unitCorpusSha256'], 'native unit corpus')
mirrors = {}
for name, meta in release['positive']['sessionMirror'].items():
    results = json.loads(Path(meta['results']).read_text())['results']
    mirrors[name] = dict(captures=len(results), exit0=sum(r['exitCode'] == 0 for r in results), reportedPassed=meta['passed'])
    for row in results: check(Path(row['run']) / 'native.json', row['nativeSha256'], 'native session corpus')
record = dict(time=datetime.datetime.now().isoformat(), releaseSha256=sha(base / 'RELEASE.json'),
              count=len(checks), mismatches=[c for c in checks if not c['match']], mirrors=mirrors,
              negativeScope=dict(unitFinal=release['negatives']['unitFinal'], session=release['negatives']['session'],
                                 distinctDetectedAcrossCorpora=28, equivalent=1, remainingSurvivor='nocturnal-plain-next'),
              scope='Root readonly actual source/IL/docs/compiled module/exe/RSP/extra linked input and corpus hashes; recorded result review only. No new execution. Private B preview is not current Main acceptance; old lethal captures retain sound-point scope. Posthoc traces are not original retained inputs.',
              checks=checks)
output = Path('.lake/forest-desktop-integration/pickup-dust-client/root-receipts/20261119-spawn-luck-actual.json')
output.write_text(json.dumps(record, indent=2) + '\n')
print(json.dumps({k: v for k, v in record.items() if k != 'checks'}))
