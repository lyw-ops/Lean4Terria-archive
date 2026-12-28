"""Rehash actual private artifacts, then write this leaf's scoped release. No builds."""
from pathlib import Path
import datetime, hashlib, json

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
files = {}

def bind(path, expected=None):
    path = Path(path).absolute()
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if expected is not None and actual != expected:
        raise RuntimeError('Hash mismatch: ' + str(path))
    if str(path) in files and files[str(path)] != actual:
        raise RuntimeError('Changed during verification: ' + str(path))
    files[str(path)] = actual
    return actual

builds = [ROOT / 'build-replay-v3']
names = []
for directory in ['negatives-run1', 'negatives-run2']:
    base = ROOT / directory
    results = json.loads((base / 'results.json').read_text())
    assert results['baselineInputsUnchanged'] and results['detected'] == results['total'] and results['buildFailed'] == 0
    bind(base / 'results.json')
    bind(base / 'baseline.log')
    for control in results['controls']:
        assert control['compiledAndLinked'] and control['detected'] and control['exitCode'] != 0
        folder = base / control['name']
        bind(folder / 'OriginalTileLightMask.lean', control['sourceSha256'])
        bind(folder / 'build/ReplayMask', control['executableSha256'])
        bind(folder / 'runtime.log')
        assert 'MISMATCH' in (folder / 'runtime.log').read_text()
        builds.append(folder / 'build')
        names.append(control['name'])
assert len(set(names)) == len(names) == 17

for folder in builds:
    receipt = json.loads((folder / 'receipt.json').read_text())
    bind(folder / 'receipt.json')
    bind(folder / 'build.log')
    bind(receipt['lean'], receipt['leanSha256'])
    prefix = Path(receipt['lean']).parents[1]
    bind(prefix / 'bin/leanc', receipt['leancSha256'])
    for name, digest in receipt['toolchainLibSha256'].items():
        bind(prefix / 'lib/lean' / name, digest)
    for unit in receipt['units']:
        module = unit['module'].replace('.', '/')
        bind(unit['boundSource'], unit['sourceSha256'])
        for category, suffix, key in [
            ('lib', '.olean', 'oleanSha256'), ('lib', '.ilean', 'ileanSha256'),
            ('ir', '.c', 'cSha256'), ('ir', '.o', 'objectSha256')]:
            bind(folder / category / (module + suffix), unit[key])
    bind(receipt['responseFile']['path'], receipt['responseFile']['sha256'])
    bind(receipt['executable']['path'], receipt['executable']['sha256'])

for directory in ['capture-oycuc9k8', 'capture-vkm15gt0']:
    folder = ROOT / directory
    capture = json.loads((folder / 'capture.json').read_text())
    integrity = json.loads((folder / 'input-integrity.json').read_text())
    assert integrity['before'] == integrity['after']
    for name in ['capture.json', 'input-integrity.json', 'probe.log']:
        bind(folder / name)
    for name, key in [('Terraria.exe', 'terrariaExeSha256'), ('FNA.dll', 'fnaSha256'),
                      ('MaskProbe.cs', 'probeSourceSha256'), ('MaskProbe.dll', 'probeDllSha256'),
                      ('corpus.json', 'corpusSha256')]:
        bind(folder / name, capture[key])

baseline = json.loads((ROOT / 'build-replay-v3/receipt.json').read_text())
capture = json.loads((ROOT / 'capture-vkm15gt0/capture.json').read_text())
core = REPO / 'Lean4Terria/OriginalTileLightMask.lean'
bind(core, baseline['units'][0]['sourceSha256'])
bind(ROOT / 'ReplayMask.lean', baseline['units'][1]['sourceSha256'])
bind(ROOT / 'MaskProbe.cs', capture['probeSourceSha256'])
for name in ['INTERFACE.md', 'REPORT.md', 'safeio.py', 'capture.py', 'build.py', 'negatives.py', 'verify_release.py']:
    bind(ROOT / name)
for method in ['GetMaskMode-100672128', 'GetTileMask-100672129', 'LightIsBlocked-100672132']:
    bind(REPO / '.lake/original-lightmap/dump-e07x7182/il' / ('TileLightScanner.' + method + '.il'))

verification = {'verifiedUtc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
                'fileCount':len(files), 'files':dict(files), 'buildClosures':len(builds), 'mismatches':[]}
(ROOT / 'actual-closure-verification.json').write_text(json.dumps(verification,indent=2)+'\n')
bind(ROOT / 'actual-closure-verification.json')
manifest = {str(core.relative_to(REPO)):files[str(core)]}
(ROOT / 'source-sha256.json').write_text(json.dumps(manifest,indent=2)+'\n')
bind(ROOT / 'source-sha256.json')
release = {
    'status':'RELEASED independent unintegrated tile-mask leaf', 'formalSource':manifest,
    'runtime':'.NET8.0.0 original unmodified desktop CIL; bool/integer scope',
    'originalExeSha256':capture['terrariaExeSha256'], 'nativeMethods':capture['methods'],
    'corpus':{'path':str(ROOT / 'capture-vkm15gt0/corpus.json'), 'sha256':capture['corpusSha256'],
              'tileRows':877, 'gridRows':11, 'nativeComparisons':1765, 'providerContractChecks':2631, 'allChecks':4396},
    'testedReplay':baseline['executable'],
    'buildReceipt':{'path':str(ROOT / 'build-replay-v3/receipt.json'), 'sha256':files[str(ROOT / 'build-replay-v3/receipt.json')]},
    'negativeControls':{'distinct':17, 'detected':17, 'buildFailed':0, 'survived':0,
        'runs':['negatives-run1/results.json','negatives-run2/results.json'],
        'faultOrderScope':'last three use intentionally out-of-range ushort tile types'},
    'verification':{'path':str(ROOT / 'actual-closure-verification.json'),
                    'sha256':files[str(ROOT / 'actual-closure-verification.json')],
                    'actualFileCount':verification['fileCount'], 'buildClosures':len(builds), 'mismatches':0},
    'inputInstallAndRealSavesUnchanged':True, 'reportedApiTokens':31431,
    'unknownApiUsage':'initial450s timeout',
    'pending':['actual shared scanner grid provider wiring','source colors/full TileLightScanner scan/export',
               'LightingEngine temporal caller/renderer/GPU/other modes'], 'binding':files}
(ROOT / 'RELEASE.json').write_text(json.dumps(release,indent=2)+'\n')
print(json.dumps({'releaseSha256':hashlib.sha256((ROOT / 'RELEASE.json').read_bytes()).hexdigest(),
                  'sourceSha256':files[str(core)], 'actualFiles':verification['fileCount'],
                  'buildClosures':len(builds), 'controls':len(names), 'mismatches':0},indent=2))
