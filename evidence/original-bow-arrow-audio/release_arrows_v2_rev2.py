"""Publish OriginalPlayerArrows v2 (revision 2) in this leaf directory from evidence only.

    python3 -I release_arrows_v2_rev2.py

Why: the v2.0 RELEASE.json of OriginalPlayerArrows lives in ../original-player-arrows/ (written by release_v2.py, 11:22). Its hash keys are
bare file names (`safeio.py`, `REPORT.md`, `controls.py`, `private_build.py` ...) that exist in several leaf directories with different
content, its builds are spelled relative to a directory that does not exist, and the evidence directory of the v2 audio work is this one,
which had no RELEASE.json at all (so `lk gc` could not run here). This script writes RELEASE.json (v2, revision 2) HERE, with every bound
file spelled as an unambiguous `.lake/...` path, the replay executables listed with their claims, and the 31 PlayerArrows controls bound
through controls/arrows/results.json (an index; the mutant sources/executables/results stay in controls/{r1,g1}, builds/ctl-*).

Refuses unless: the formal source and every unit of the bound builds still hash as recorded in their receipts; the four replays (silent
arm64/x86_64 with rel-arrows, audible arm64/x86_64 with rel-audio) pass with the bound executables and print the lines of the v2.0
release; both corpora pairs are byte-identical across architectures; the audible captures ran an unmodified Terraria.exe with unchanged
inputs; every one of the 31 control executables is re-run on its own corpus (r1 mutants on the audible corpus, g1 mutants on the silent
corpus) and fails there, and was built from the current formal source. Nothing is deleted. The old RELEASE.json is not touched.
"""
import datetime, hashlib, json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAKE = HERE.parent
REPO = LAKE.parent
PA = LAKE / 'original-player-arrows'
MODULE = 'Lean4Terria.OriginalPlayerArrows'
OLD = ['~/Documents/ChatGPT/Lean4Terria/.lake.nosync', '~/Documents/ChatGPT/Lean4Terria/.lake 2',
       '~/Documents/ChatGPT/Lean4Terria/.lake']


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def real(p):
    p = str(p)
    for o in OLD:
        if p.startswith(o + '/'):
            return Path(str(LAKE) + p[len(o):])
    old_repo = '~/Documents/ChatGPT/Lean4Terria'
    return Path(str(REPO) + p[len(old_repo):]) if p.startswith(old_repo + '/') else Path(p)


def lk(p):
    return '.lake/' + str(Path(p).resolve().relative_to(LAKE.resolve()))


# mistake class per mutant; the words are matched against leafkit/kit/tier.py CATEGORIES (read off the mutation in
# controls.py of each run: ../original-player-arrows/controls.py for g1, controls.py here for r1)
KIND = {
    'hit-sound-missing': 'callee sound call removed',
    'death-sound-missing': 'branch guard callee sound call dropped',
    'death-sound-after-loot': 'order of sound and loot call',
    'kill-sound-missing': 'callee sound call removed',
    'kill-sound-after-dust': 'order of sound and dust',
    'dig-variation-not-drawn': 'callee random draw removed',
    'dig-pitch-range-6': 'constant boundary range -10..11 -> -6..7',
    'dig-position-not-truncated': 'float arith truncation dropped',
    'no-hit-particle-draws': 'callee random draw count changed',
    'crit-strict-less': 'compare constant offset on crit chance',
    'luck-ignored': 'callee random luck argument dropped',
    'crit-roll-shifted': 'callee order random draw shifted',
    'immune-respected': 'branch flag guard added',
    'features-not-marked': 'state flag not set',
    'npcProj-sentinel-owner': 'constant flag owner 255',
    'penetrate-not-spent': 'state counter not decremented',
    'targets-high-slot-first': 'order scan direction of targets',
    'allocate-last-free': 'order scan direction of free slot',
    'oldest-takes-last-tie': 'compare boundary < vs <=',
    'oldest-ignores-netImportant': 'branch flag guard removed',
    'oldest-none-999': 'constant boundary off by one',
    'generation-not-incremented': 'state counter not incremented',
    'clamp-vy-symmetric': 'float compare boundary < vs <=',
    'clamp-none': 'float boundary clamp removed',
    'gravity-from-14': 'constant boundary 15 -> 14',
    'tile-roll-missing': 'callee random draw removed',
    'kill-dust-9': 'constant 10 -> 9',
    'recovery-wooden-arrow': 'branch constant recovery dropped',
    'expiry-before-hit': 'order of expiry and hit',
    'slime-dust-floor': 'float rounding ceil -> floor',
    'world-edge-inclusive': 'compare boundary edge inclusive',
}

formal = REPO / 'Lean4Terria/OriginalPlayerArrows.lean'
old_path = PA / 'RELEASE.json'
old = json.loads(old_path.read_text())
assert old['version'] == 2 and 'revision' not in old and old['module'] == MODULE

builds = {}
for name in ('rel-arrows', 'rel-audio', 'rel-bow'):
    d = HERE / 'builds' / name
    rc = json.loads((d / 'receipt.json').read_text())
    for u in rc['units']:
        assert sha(real(u['original'])) == u['sourceSha256'], f'{name}: source drift {u["module"]}'
        assert sha(real(u['source'])) == u['sourceSha256'], f'{name}: private copy drift {u["module"]}'
    assert sha(d / 'replay') == rc['executableSha256'], f'{name}: executable drift'
    assert sha(d / 'link.rsp') == rc['responseFileSha256'], f'{name}: link.rsp drift'
    builds[name] = rc
unit = next(u for u in builds['rel-arrows']['units'] if u['module'] == MODULE)
assert sha(formal) == unit['sourceSha256'] == old['formalSource']['sha256'], 'formal source changed since v2.0'
assert next(u for u in builds['rel-audio']['units'] if u['module'] == MODULE)['sourceSha256'] == unit['sourceSha256']

SILENT = {'arm64': PA / 'mono-arm64-6y__ycee', 'x86_64': PA / 'mono-x86_64-c9n8x8sf'}
AUDIO = {'arm64': HERE / 'mono-arm64-scuukt3i', 'x86_64': HERE / 'mono-x86_64-uhaapfv9'}
RUNS = {'silent-arm64': ('rel-arrows', SILENT['arm64']), 'silent-x86_64': ('rel-arrows', SILENT['x86_64']),
        'audio-arm64': ('rel-audio', AUDIO['arm64']), 'audio-x86_64': ('rel-audio', AUDIO['x86_64'])}
(HERE / 'runs').mkdir(exist_ok=True)
runs = {}
for label, (build, cap) in RUNS.items():
    native = cap / 'native.json'
    meta = json.loads((cap / 'capture.json').read_text())
    assert meta['exitCode'] == 0 and meta['nativeSha256'] == sha(native), cap
    integ = json.loads((cap / 'input-integrity.json').read_text())
    assert integ['before'] == integ['after'], cap
    exe = HERE / 'builds' / build / 'replay'
    out = HERE / 'runs' / f'release-arrows-v2r2-{label}.json'
    r = subprocess.run([str(exe), str(native), str(out)], capture_output=True, text=True, timeout=1800)
    (HERE / 'runs' / f'release-arrows-v2r2-{label}.log').write_text(r.stdout + r.stderr)
    assert r.returncode == 0 and 'PASS' in r.stdout, (label, r.stdout[-300:], r.stderr[-300:])
    tail = r.stdout.strip().splitlines()[-1]
    assert tail == old['runs'][label]['stdoutTail'], f'{label}: replay line differs from v2.0'
    entry = {'capture': lk(cap), 'native': lk(native), 'nativeSha256': sha(native), 'arch': meta['arch'],
             'launcherSha256': meta['launcherSha256'], 'installedTerrariaExeSha256': meta['installedTerrariaExeSha256'],
             'probeSourceSha256': meta['probeSourceSha256'], 'inputIntegrityUnchanged': True, 'build': build,
             'executable': lk(exe), 'summary': json.loads(out.read_text()), 'stdoutTail': tail}
    for k in ('terrariaExeUnmodified', 'fnaCloneSha256', 'fnaRecordingSha256', 'audioPatchSourceSha256'):
        if k in meta:
            entry[k] = meta[k]
    if 'terrariaExeUnmodified' in meta:
        assert meta['terrariaExeUnmodified'] is True
    runs[label] = entry
corpora = {'silent': runs['silent-arm64']['nativeSha256'] == runs['silent-x86_64']['nativeSha256'],
           'audio': runs['audio-arm64']['nativeSha256'] == runs['audio-x86_64']['nativeSha256']}
assert all(corpora.values()), corpora

# ---- the 31 controls: index + re-run of every executable on its own corpus ------------------------------------------
entries = []
for run, corpus in (('r1', AUDIO['arm64']), ('g1', SILENT['arm64'])):
    res = json.loads((HERE / 'controls' / run / 'results.json').read_text())['results']
    for c in res:
        if c.get('target') != MODULE:
            continue
        short = c['name'].removeprefix('OriginalPlayerArrows-')
        src = HERE / 'controls' / run / c['name'] / 'OriginalPlayerArrows.lean'
        exe = HERE / 'builds' / f"ctl-{run}-{c['name']}" / 'replay'
        assert src.is_file() and sha(src) == c['mutantSha256'], (run, c['name'], 'mutant source')
        assert c['status'] == 'DETECTED' and c['moduleSha256'] == unit['sourceSha256'], (run, c['name'])
        assert exe.is_file(), (run, c['name'], 'executable missing')
        exe_sha = sha(exe)
        assert exe_sha == c.get('executableSha256', exe_sha), (run, c['name'], 'executable drift')
        native = corpus / 'native.json'
        x = subprocess.run([str(exe), str(native)], capture_output=True, text=True, timeout=1800)
        assert x.returncode != 0, (run, c['name'], 'mutant passes its corpus')
        first = ((x.stderr.strip() or x.stdout.strip()).splitlines() or [''])[0][:300]
        entries.append({'name': short, 'run': run, 'target': MODULE, 'moduleSha256': c['moduleSha256'], 'mutantSha256': c['mutantSha256'],
                        'status': 'DETECTED', 'kind': KIND[short], 'first': first, 'corpus': lk(native),
                        'driver': 'ReplayAudio.lean' if run == 'r1' else 'ReplayPlayerArrows.lean',
                        'src': lk(src), 'build': lk(exe.parent), 'exe': lk(exe), 'executableSha256': exe_sha})
        print('control', run, short, 'DETECTED', flush=True)
assert len(entries) == 31 and len({e['name'] for e in entries}) == 31, len(entries)
assert {e['name'] for e in entries} == set(KIND), set(KIND) ^ {e['name'] for e in entries}
cdir = HERE / 'controls' / 'arrows'
cdir.mkdir(exist_ok=True)
index = cdir / 'results.json'
index.write_text(json.dumps({'schema': 'legacy-index/1', 'module': MODULE,
                             'note': 'index only; the mutant sources, executables and run results stay in controls/{r1,g1} and builds/ctl-*; '
                                     'r1 mutants (8) are built with ReplayAudio.lean and fail on the audible arm64 corpus, g1 mutants (23, '
                                     'the v1 mutants re-run on the v2 source) are built with ReplayPlayerArrows.lean and fail on the silent arm64 corpus',
                             'results': entries}, indent=2, ensure_ascii=False) + '\n')

DOCS = [PA / n for n in ('INTERFACE.md', 'INTERFACE.v1.md', 'REPORT.md', 'FAILURES.md')]
LEAF_DOCS = [HERE / n for n in ('REPORT.md', 'FAILURES.md', 'COORDINATION.md', 'REPUBLISH-arrows-v2.md')]
FILES = [HERE / n for n in ('AudioProbe.cs', 'AudioPatch.cs', 'capture_audio.py', 'safeio.py', 'ReplayAudio.lean', 'ReplayBowUse.lean',
                            'ReplayPlayerArrows.lean', 'private_build.py', 'controls.py', 'controls_regress.py', 'release_v2.py',
                            'release_arrows_v2_rev2.py')] + [PA / 'controls.py', PA / 'RELEASE.v1.json']


def bound(name, rc):
    return {'receipt': lk(HERE / 'builds' / name / 'receipt.json'), 'receiptSha256': sha(HERE / 'builds' / name / 'receipt.json'),
            'executable': lk(HERE / 'builds' / name / 'replay'), 'executableSha256': rc['executableSha256'],
            'linkResponse': lk(HERE / 'builds' / name / 'link.rsp'), 'linkResponseSha256': rc['responseFileSha256'],
            'units': [{k: u[k] for k in ('module', 'sourceSha256', 'oleanSha256', 'cSha256', 'objectSha256')} for u in rc['units']],
            'toolchain': rc['toolchain']}


release = {
    'module': MODULE, 'version': 2, 'revision': 2, 'game': 'Terraria desktop 1.4.5.8 Classic',
    'time': datetime.datetime.now().isoformat(timespec='seconds'),
    'change': old['change'],
    'revisionChange': 'same source and evidence as v2.0, republished in the evidence directory original-bow-arrow-audio: unambiguous .lake/ '
                      'paths for every bound file, replay executables listed with the claims, the 31 controls bound through an index '
                      '(see REPUBLISH-arrows-v2.md)',
    'requestedBy': old['requestedBy'],
    'previousRelease': {'file': lk(old_path), 'sha256': sha(old_path), 'v1': {**old['previousRelease'], 'file': lk(PA / 'RELEASE.v1.json')},
                        'note': 'v2.0 stays where it was written; it is not rewritten by this revision'},
    'formalSource': {'path': 'Lean4Terria/OriginalPlayerArrows.lean', 'sha256': unit['sourceSha256'], 'oleanSha256': unit['oleanSha256'],
                     'cSha256': unit['cSha256'], 'objectSha256': unit['objectSha256']},
    'boundBuilds': {n: bound(n, builds[n]) for n in ('rel-arrows', 'rel-audio')},
    'sharedBuilds': {'note': 'rel-bow is the released replay build of OriginalBowUse v2 (bound by .lake/original-bow-use/RELEASE.json); it lives '
                             'in this directory and its replay executable must survive lk gc here',
                     'rel-bow': {'receipt': lk(HERE / 'builds/rel-bow/receipt.json'), 'receiptSha256': sha(HERE / 'builds/rel-bow/receipt.json'),
                                 'executable': lk(HERE / 'builds/rel-bow/replay'), 'executableSha256': builds['rel-bow']['executableSha256']}},
    'nativeHost': old['nativeHost'],
    'runs': runs, 'corporaIdentical': corpora,
    'negativeControls': {'index': lk(index), 'indexSha256': sha(index), 'count': 31, 'detected': 31, 'survived': 0, 'buildFailed': 0,
                         'runs': {'sound points (r1)': lk(HERE / 'controls/r1/results.json'), 'v1 controls on v2 source (g1)': lk(HERE / 'controls/g1/results.json')},
                         'v1ControlsOnV1Source': {'results': lk(PA / 'controls/r2/results.json'), 'detected': 23, 'of': 23,
                                                  'note': 'evidence of RELEASE.v1.json; the same 23 mutations are re-run on the v2 source in g1'},
                         'names': [e['name'] for e in entries]},
    'documents': {lk(p): sha(p) for p in DOCS},
    'leafDocuments': {lk(p): sha(p) for p in LEAF_DOCS},
    'evidenceFiles': {lk(p): sha(p) for p in FILES},
}
(HERE / 'RELEASE.json').write_text(json.dumps(release, indent=2, ensure_ascii=False) + '\n')
print('RELEASE.json v2 rev 2', sha(HERE / 'RELEASE.json'))
for k, v in runs.items():
    print(k, v['stdoutTail'][:90])
