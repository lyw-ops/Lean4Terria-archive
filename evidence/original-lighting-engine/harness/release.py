"""Bind the release: hash every formal/harness/native/build/negative artifact into source-sha256.json and
write RELEASE.json (exclusive create: refuses to overwrite an existing source-sha256.json)."""
import hashlib, json, sys, time
from pathlib import Path
TASK = Path('~/Documents/ChatGPT/Lean4Terria/.lake/original-lighting-engine')
REPO = TASK.parents[1]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
BUILD, ARM, X86, NEG = (TASK / sys.argv[1], TASK / 'harness' / sys.argv[2], TASK / 'harness' / sys.argv[3], TASK / sys.argv[4])
files = [REPO / 'Lean4Terria/OriginalLightingEngine.lean', REPO / 'Lean4Terria/OriginalLightMap.lean',
         TASK / 'INTERFACE.md', TASK / 'REPORT.md',
         *[TASK / 'harness' / n for n in ('EngineProbe.cs', 'ReplayEngine.lean', 'capture_mono.py', 'safeio.py', 'build.py', 'negatives.py', 'dumpsel.py', 'DumpSel.cs', 'release.py')],
         *sorted(BUILD.rglob('*')), *[p for d in (ARM, X86) for p in sorted(d.glob('*')) if p.is_file()],
         TASK / 'harness' / (ARM.name + '.replay-r5.log'), TASK / 'harness' / (X86.name + '.replay-r5.log'),
         *sorted(p for p in NEG.glob('*') if p.is_file()), *sorted(NEG.glob('*/receipt.json')), *sorted(NEG.glob('*/replay'))]
hashes = {str(p.relative_to(REPO)): sha(p) for p in files if p.is_file()}
out = TASK / 'source-sha256.json'
with open(out, 'x') as f:
    json.dump(hashes, f, indent=1); f.write('\n')
receipt = json.loads((BUILD / 'receipt.json').read_text())
neg = json.loads((NEG / 'results.json').read_text())
arm, x86 = (json.loads((d / 'capture.json').read_text()) for d in (ARM, X86))
rel = {
 'module': 'Lean4Terria.OriginalLightingEngine',
 'status': 'RELEASED leaf (not integrated; no caller/renderer uses it)',
 'time': time.strftime('%Y-%m-%dT%H:%M:%S'),
 'formalSource': {'path': 'Lean4Terria/OriginalLightingEngine.lean', 'sha256': receipt['units'][1]['sourceSha256'],
                  'olean': receipt['units'][1]['oleanSha256'], 'ilean': receipt['units'][1]['ileanSha256'],
                  'c': receipt['units'][1]['cSha256'], 'object': receipt['units'][1]['objectSha256']},
 'pinnedDependency': {'module': 'Lean4Terria.OriginalLightMap', 'sourceSha256': receipt['units'][0]['sourceSha256'],
                      'olean': receipt['units'][0]['oleanSha256'], 'object': receipt['units'][0]['objectSha256'],
                      'release': '.lake/original-lightmap/RELEASE.json'},
 'driver': {'module': 'ReplayEngine', **{k: receipt['units'][2][k] for k in ('sourceSha256', 'oleanSha256', 'cSha256', 'objectSha256')}},
 'build': {'receipt': str((BUILD / 'receipt.json').relative_to(REPO)), 'receiptSha256': sha(BUILD / 'receipt.json'),
           'responseFileSha256': receipt['responseFileSha256'], 'responseFileText': receipt['responseFileText'],
           'executableSha256': receipt['executableSha256'], 'toolchain': receipt['toolchain']['leanVersion']},
 'native': {'runtime': 'shipped macOS Mono 6.13.0 (main/bac5187f), physical copy of Terraria.bin.osx',
            'terrariaExe': arm['copiedResourcesSha256']['Terraria.exe'], 'fna': arm['copiedResourcesSha256']['FNA.dll'],
            'mscorlib': arm['copiedResourcesSha256']['mscorlib.dll'], 'launcher': arm['launcherSha256'],
            'captures': [{'arch': c['arch'], 'dir': str(d.relative_to(REPO)), 'corpusSha256': c['corpusSha256'], 'probeExeSha256': c['probeExeSha256'],
                          'integrityUnchanged': (lambda j: j['before'] == j['after'])(json.loads((d / 'input-integrity.json').read_text()))}
                         for c, d in ((arm, ARM), (x86, X86))],
            'arm64EqualsX86_64Corpus': arm['corpusSha256'] == x86['corpusSha256']},
 'replay': {'ops': 201, 'compared': 198, 'mismatches': 0, 'nativeFaultsMatched': 9, 'getTileLightLookups': 242868,
            'logs': [str((TASK / 'harness' / (d.name + '.replay-r5.log')).relative_to(REPO)) for d in (ARM, X86)]},
 'negatives': {'run': str(NEG.relative_to(REPO)), 'total': len(neg),
               'byStatus': {s: sorted(r['name'] for r in neg if r['status'] == s) for s in sorted({r['status'] for r in neg})}},
 'sourceSha256Json': sha(out),
 'preservedFailures': ['build-c1 (compile error)', 'build-r1/build-r2 (driver compile errors)', 'build-r3 (Root helper link: gmp not found)',
                       'build-r4 + harness/mono-arm64-bz8r5r_o (probe TargetException) + harness/mono-arm64-_zqlsxez (3 minimap mismatches, sky rows)',
                       'build-run5..7 and versions/* (API worker WIP, rejected)'],
}
with open(TASK / 'RELEASE.json', 'w') as f:
    json.dump(rel, f, indent=2); f.write('\n')
print(json.dumps(rel['negatives']['byStatus'], indent=1)); print('RELEASE.json', sha(TASK / 'RELEASE.json'))
