"""Re-publish OriginalBowUse v2 (revision 2) from evidence only.

    python3 -I release_v2_rev2.py

Why: the v2.0 RELEASE.json (release_v2.py in original-bow-arrow-audio, 2026-11-20 11:22) was truthful, but its hash
keys were bare file names (`safeio.py`, `REPORT.md` ...) that exist in two leaf directories, its builds/controls were
spelled relative to the wrong directory and its replay evidence could not be found by `leafkit verify`, which then
bound the v1 build (builds/b07) instead. Revision 2 keeps the same evidence and spells every bound file as an
unambiguous `.lake/...` path, lists the replay executables the claims were made with, and binds the control index.

Refuses unless: the formal source and every unit of the two bound builds still hash as recorded; the four replays
(silent arm64/x86_64 with rel-bow, audible arm64/x86_64 with rel-audio) pass again with the bound executables and print the
same line as in v2.0; both corpora pairs are byte-identical across architectures; the audible captures ran an unmodified
Terraria.exe with unchanged inputs; all 29 controls of controls/v2/results.json are DETECTED on the current source.
Nothing is deleted. RELEASE.json v2.0 is kept as RELEASE.v2.0.json.
"""
import datetime, hashlib, json, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAKE = HERE.parent
REPO = LAKE.parent
AUDIO = LAKE / 'original-bow-arrow-audio'
MODULE = 'Lean4Terria.OriginalBowUse'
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


v20 = HERE / 'RELEASE.v2.0.json'
if not v20.exists():
    old = json.loads((HERE / 'RELEASE.json').read_text())
    assert old.get('version') == 2 and 'revision' not in old, 'RELEASE.json is not the v2.0 release'
    shutil.copy2(HERE / 'RELEASE.json', v20)
old = json.loads(v20.read_text())

formal = REPO / 'Lean4Terria/OriginalBowUse.lean'
builds = {}
for name in ('rel-bow', 'rel-audio'):
    d = AUDIO / 'builds' / name
    rc = json.loads((d / 'receipt.json').read_text())
    for u in rc['units']:
        assert sha(real(u['original'])) == u['sourceSha256'], f'{name}: source drift {u["module"]}'
        assert sha(real(u['source'])) == u['sourceSha256'], f'{name}: private copy drift {u["module"]}'
    assert sha(d / 'replay') == rc['executableSha256'], f'{name}: executable drift'
    assert sha(d / 'link.rsp') == rc['responseFileSha256'], f'{name}: link.rsp drift'
    builds[name] = rc
unit = next(u for u in builds['rel-bow']['units'] if u['module'] == MODULE)
assert sha(formal) == unit['sourceSha256'] == old['formalSource']['sha256'], 'formal source changed since v2.0'
assert next(u for u in builds['rel-audio']['units'] if u['module'] == MODULE)['sourceSha256'] == unit['sourceSha256']

RUNS = {'silent-arm64': ('rel-bow', HERE / 'mono-arm64-2yowc7nq'), 'silent-x86_64': ('rel-bow', HERE / 'mono-x86_64-_4dijmjp'),
        'audio-arm64': ('rel-audio', AUDIO / 'mono-arm64-scuukt3i'), 'audio-x86_64': ('rel-audio', AUDIO / 'mono-x86_64-uhaapfv9')}
(HERE / 'runs').mkdir(exist_ok=True)
runs = {}
for label, (build, cap) in RUNS.items():
    native = cap / 'native.json'
    meta = json.loads((cap / 'capture.json').read_text())
    assert meta['exitCode'] == 0 and meta['nativeSha256'] == sha(native), cap
    integ = json.loads((cap / 'input-integrity.json').read_text())
    assert integ['before'] == integ['after'], cap
    exe = AUDIO / 'builds' / build / 'replay'
    out = HERE / 'runs' / f'release-v2r2-{label}.json'
    r = subprocess.run([str(exe), str(native), str(out)], capture_output=True, text=True, timeout=1800)
    (HERE / 'runs' / f'release-v2r2-{label}.log').write_text(r.stdout + r.stderr)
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

index = HERE / 'controls/v2/results.json'
ctl = json.loads(index.read_text())['results']
assert len(ctl) == 29 and all(c['status'] == 'DETECTED' and c['moduleSha256'] == unit['sourceSha256'] for c in ctl)

DOCS = ['INTERFACE.md', 'INTERFACE.v1.md', 'REPORT.md', 'FAILURES.md', 'REPUBLISH-v2.md']
AUDIO_DOCS = ['REPORT.md', 'FAILURES.md', 'COORDINATION.md']
AUDIO_FILES = ['AudioProbe.cs', 'AudioPatch.cs', 'capture_audio.py', 'safeio.py', 'ReplayAudio.lean', 'ReplayBowUse.lean',
               'ReplayPlayerArrows.lean', 'private_build.py', 'controls.py', 'controls_regress.py', 'release_v2.py']
LEAF_FILES = ['controls.py', 'private_build.py', 'safeio.py', 'ReplayBowUse.lean', 'v2_controls_index.py', 'RELEASE.v1.json',
              'RELEASE.v2.0.json']
release = {
    'module': MODULE, 'version': 2, 'revision': 2, 'game': 'Terraria desktop 1.4.5.8 Classic',
    'time': datetime.datetime.now().isoformat(timespec='seconds'),
    'change': old['change'], 'revisionChange': 'same evidence as v2.0, republished: unambiguous .lake/ paths for every bound file, '
              'replay executables listed with the claims, control index bound (see REPUBLISH-v2.md)',
    'requestedBy': old['requestedBy'],
    'previousRelease': {'file': 'RELEASE.v2.0.json', 'sha256': sha(v20), 'v1': old['previousRelease']},
    'formalSource': {'path': 'Lean4Terria/OriginalBowUse.lean', 'sha256': unit['sourceSha256'], 'oleanSha256': unit['oleanSha256'],
                     'cSha256': unit['cSha256'], 'objectSha256': unit['objectSha256']},
    'boundBuilds': {n: {'receipt': lk(AUDIO / 'builds' / n / 'receipt.json'), 'receiptSha256': sha(AUDIO / 'builds' / n / 'receipt.json'),
                        'executable': lk(AUDIO / 'builds' / n / 'replay'), 'executableSha256': rc['executableSha256'],
                        'linkResponse': lk(AUDIO / 'builds' / n / 'link.rsp'), 'linkResponseSha256': rc['responseFileSha256'],
                        'units': [{k: u[k] for k in ('module', 'sourceSha256', 'oleanSha256', 'cSha256', 'objectSha256')} for u in rc['units']],
                        'toolchain': rc['toolchain']} for n, rc in builds.items()},
    'nativeHost': old['nativeHost'],
    'runs': runs, 'corporaIdentical': corpora,
    'negativeControls': {'index': lk(index), 'indexSha256': sha(index), 'count': len(ctl), 'detected': 29, 'survived': 0, 'buildFailed': 0,
                         'runs': {'use-sound (r1)': lk(AUDIO / 'controls/r1/results.json'), 'v1 controls on v2 source (g1)': lk(AUDIO / 'controls/g1/results.json')},
                         'v1ControlsOnV1Source': {'results': lk(HERE / 'controls/r2/results.json'), 'detected': 23, 'of': 23,
                                                  'note': 'evidence of RELEASE.v1.json; the same 23 mutations are re-run on the v2 source in g1'},
                         'names': [c['name'] for c in ctl]},
    'documents': {lk(HERE / n): sha(HERE / n) for n in DOCS},
    'audioDocuments': {lk(AUDIO / n): sha(AUDIO / n) for n in AUDIO_DOCS},
    'evidenceFiles': {**{lk(AUDIO / n): sha(AUDIO / n) for n in AUDIO_FILES}, **{lk(HERE / n): sha(HERE / n) for n in LEAF_FILES}},
}
(HERE / 'RELEASE.json').write_text(json.dumps(release, indent=2, ensure_ascii=False) + '\n')
print('RELEASE.json v2 rev 2', sha(HERE / 'RELEASE.json'))
for k, v in runs.items():
    print(k, v['stdoutTail'][:90])
