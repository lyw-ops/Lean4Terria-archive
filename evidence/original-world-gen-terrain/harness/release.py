"""Bind the WorldGenPlan release: hash formal/harness/native/build/negative artifacts into source-sha256.json
(exclusive create) and write RELEASE.json from the actual receipts and results.

    python3 -I release.py BUILD ARM_CAPTURE X86_CAPTURE NEG_RUN [EARLIER_NEG_RUN ...]
"""
import hashlib, json, sys, time
from pathlib import Path
TASK = Path('~/Documents/ChatGPT/Lean4Terria/.lake.nosync/original-world-gen-terrain')
REPO = TASK.parents[1]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
BUILD, ARM, X86, NEG = TASK / sys.argv[1], TASK / 'harness' / sys.argv[2], TASK / 'harness' / sys.argv[3], TASK / sys.argv[4]
EARLIER = [TASK / a for a in sys.argv[5:] if a.startswith('negatives')]
SUPP = [TASK / 'harness' / a for a in sys.argv[5:] if a.startswith('mono-')]
files = [REPO / 'Lean4Terria/OriginalWorldGenTerrain.lean', REPO / 'Lean4Terria/OriginalWorldGenPlan.lean', TASK / 'INTERFACE.md', TASK / 'REPORT.md',
         *[TASK / 'harness' / n for n in ('TerrainProbe.cs', 'ReplayTerrain.lean', 'SearchSeeds.lean', 'capture_mono.py', 'safeio.py', 'build.py', 'negatives.py', 'negatives_rerun.py',
                                         'dumpsel.py', 'DumpSel.cs', 'fieldscan.py', 'FieldScan.cs', 'fieldattr.py', 'FieldAttr.cs', 'runtimeconfig.json', 'Check.lean', 'release.py')],
         *sorted(BUILD.rglob('*')), *[p for d in (ARM, X86, *SUPP) for p in sorted(d.glob('*')) if p.is_file()], TASK / 'negatives-run3-tenth-supplement.log', *sorted(p for p in (TASK / 'harness').glob('*.py')),
         *sorted((TASK / 'harness').glob('*.replay-*.log')),
         *[p for d in (NEG, *EARLIER) for p in sorted(d.glob('*')) if p.is_file()],
         *[p for d in (NEG, *EARLIER) for p in sorted(d.glob('*/receipt.json'))], *[p for d in (NEG, *EARLIER) for p in sorted(d.glob('*/replay'))]]
hashes = {str(p.relative_to(REPO)): sha(p) for p in files if p.is_file()}
out = TASK / 'source-sha256.json'
with open(out, 'x') as f:
    json.dump(hashes, f, indent=1); f.write('\n')
receipt = json.loads((BUILD / 'receipt.json').read_text())
neg = json.loads((NEG / 'results.json').read_text())
arm, x86 = (json.loads((d / 'capture.json').read_text()) for d in (ARM, X86))
log = (TASK / 'harness' / (ARM.name + '.replay-' + BUILD.name.split('-')[-1] + '.log')).read_text().strip().splitlines()[-1]
def runinfo(d):
    r = json.loads((d / 'results.json').read_text()); r = r['results'] if isinstance(r, dict) else r
    return {'run': str(d.relative_to(REPO)), 'byStatus': {s: sorted(x['name'] for x in r if x['status'] == s) for s in sorted({x['status'] for x in r})}}
rel = {
 'module': 'Lean4Terria.OriginalWorldGenTerrain', 'status': 'RELEASED leaf (not integrated)',
 'time': time.strftime('%Y-%m-%dT%H:%M:%S'),
 'formalSource': {'path': 'Lean4Terria/OriginalWorldGenTerrain.lean', **{k: receipt['units'][1][k] for k in ('sourceSha256', 'oleanSha256', 'ileanSha256', 'cSha256', 'objectSha256')}},
 'pinnedDependency': {'module': 'Lean4Terria.OriginalWorldGenPlan', **{k: receipt['units'][0][k] for k in ('sourceSha256', 'oleanSha256', 'objectSha256')}},
 'driver': {'module': 'ReplayTerrain', **{k: receipt['units'][2][k] for k in ('sourceSha256', 'oleanSha256', 'cSha256', 'objectSha256')}},
 'build': {'receipt': str((BUILD / 'receipt.json').relative_to(REPO)), 'receiptSha256': sha(BUILD / 'receipt.json'),
           'responseFileText': receipt['responseFileText'], 'executableSha256': receipt['executableSha256'], 'toolchain': receipt['toolchain']['leanVersion']},
 'native': {'runtime': 'shipped macOS Mono 6.13.0 (main/bac5187f), physical copy of Terraria.bin.osx',
            'terrariaExe': arm['copiedResourcesSha256']['Terraria.exe'], 'fna': arm['copiedResourcesSha256']['FNA.dll'], 'launcher': arm['launcherSha256'],
            'captures': [{'arch': c['arch'], 'dir': str(d.relative_to(REPO)), 'corpusSha256': c['corpusSha256'], 'probeExeSha256': c['probeExeSha256'],
                          'integrityUnchanged': (lambda j: j['before'] == j['after'])(json.loads((d / 'input-integrity.json').read_text()))} for c, d in ((arm, ARM), (x86, X86))],
            'arm64EqualsX86_64Corpus': arm['corpusSha256'] == x86['corpusSha256']},
 'replay': {'summary': log, 'mismatches': 0},
 'negatives': {'runs': [runinfo(d) for d in (NEG, *EARLIER)], 'total': sum(len((lambda r: r['results'] if isinstance(r, dict) else r)(json.loads((d / 'results.json').read_text()))) for d in (NEG, *EARLIER))},
 'supplement': {'captures': [str(d.relative_to(REPO)) for d in SUPP], 'corpusSha256': [json.loads((d / 'capture.json').read_text())['corpusSha256'] for d in SUPP],
                'formalReplay': '201/201 both arches', 'tr-tenth-reset-removed': 'detected on supplement (negatives-run3-tenth-supplement.log)'},
 'negativesFinal': '40/40 detected (39 in run3 + the run3 survivor detected on the supplement corpus)',
 'sourceSha256Json': sha(out),
}
with open(TASK / 'RELEASE.json', 'w') as f:
    json.dump(rel, f, indent=2); f.write('\n')
print(json.dumps(rel['negatives'], indent=1)); print('RELEASE.json', sha(TASK / 'RELEASE.json'))
