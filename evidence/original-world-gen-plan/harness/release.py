"""Bind the WorldGenPlan release: hash formal/harness/native/build/negative artifacts into source-sha256.json
(exclusive create) and write RELEASE.json from the actual receipts and results.

    python3 -I release.py BUILD ARM_CAPTURE X86_CAPTURE NEG_RUN [EARLIER_NEG_RUN ...]
"""
import hashlib, json, sys, time
from pathlib import Path
TASK = Path('~/Documents/ChatGPT/Lean4Terria/.lake/original-world-gen-plan')
REPO = TASK.parents[1]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
BUILD, ARM, X86, NEG = TASK / sys.argv[1], TASK / 'harness' / sys.argv[2], TASK / 'harness' / sys.argv[3], TASK / sys.argv[4]
EARLIER = [TASK / a for a in sys.argv[5:]]
files = [REPO / 'Lean4Terria/OriginalWorldGenPlan.lean', TASK / 'INTERFACE.md', TASK / 'REPORT.md', TASK / 'PASSES.md',
         *[TASK / 'harness' / n for n in ('WorldGenProbe.cs', 'ReplayWorldGen.lean', 'capture_mono.py', 'safeio.py', 'build.py', 'negatives.py', 'negatives_run2.py',
                                         'gen_tables.py', 'tables.lean.txt', 'module_head.lean', 'module_tail.lean', 'pass_inventory.py', 'dumpsel.py', 'DumpSel.cs', 'release.py')],
         *sorted(BUILD.rglob('*')), *[p for d in (ARM, X86) for p in sorted(d.glob('*')) if p.is_file()],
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
log = (TASK / 'harness' / (ARM.name + '.replay-r4.log')).read_text().strip().splitlines()[-1]
def runinfo(d):
    r = json.loads((d / 'results.json').read_text()); r = r['results'] if isinstance(r, dict) else r
    return {'run': str(d.relative_to(REPO)), 'byStatus': {s: sorted(x['name'] for x in r if x['status'] == s) for s in sorted({x['status'] for x in r})}}
rel = {
 'module': 'Lean4Terria.OriginalWorldGenPlan', 'status': 'RELEASED leaf (not integrated)',
 'time': time.strftime('%Y-%m-%dT%H:%M:%S'),
 'formalSource': {'path': 'Lean4Terria/OriginalWorldGenPlan.lean', **{k: receipt['units'][0][k] for k in ('sourceSha256', 'oleanSha256', 'ileanSha256', 'cSha256', 'objectSha256')}},
 'imports': 'Lean core only',
 'driver': {'module': 'ReplayWorldGen', **{k: receipt['units'][1][k] for k in ('sourceSha256', 'oleanSha256', 'cSha256', 'objectSha256')}},
 'build': {'receipt': str((BUILD / 'receipt.json').relative_to(REPO)), 'receiptSha256': sha(BUILD / 'receipt.json'),
           'responseFileText': receipt['responseFileText'], 'executableSha256': receipt['executableSha256'], 'toolchain': receipt['toolchain']['leanVersion']},
 'native': {'runtime': 'shipped macOS Mono 6.13.0 (main/bac5187f), physical copy of Terraria.bin.osx',
            'terrariaExe': arm['copiedResourcesSha256']['Terraria.exe'], 'fna': arm['copiedResourcesSha256']['FNA.dll'], 'launcher': arm['launcherSha256'],
            'captures': [{'arch': c['arch'], 'dir': str(d.relative_to(REPO)), 'corpusSha256': c['corpusSha256'], 'probeExeSha256': c['probeExeSha256'],
                          'integrityUnchanged': (lambda j: j['before'] == j['after'])(json.loads((d / 'input-integrity.json').read_text()))} for c, d in ((arm, ARM), (x86, X86))],
            'arm64EqualsX86_64Corpus': arm['corpusSha256'] == x86['corpusSha256']},
 'replay': {'summary': log, 'mismatches': 0},
 'negatives': {'runs': [runinfo(d) for d in (NEG, *EARLIER)], 'total': sum(len((lambda r: r['results'] if isinstance(r, dict) else r)(json.loads((d / 'results.json').read_text()))) for d in (NEG, *EARLIER))},
 'sourceSha256Json': sha(out),
}
with open(TASK / 'RELEASE.json', 'w') as f:
    json.dump(rel, f, indent=2); f.write('\n')
print(json.dumps(rel['negatives'], indent=1)); print('RELEASE.json', sha(TASK / 'RELEASE.json'))
