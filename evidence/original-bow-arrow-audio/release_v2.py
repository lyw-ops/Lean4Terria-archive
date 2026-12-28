"""Write RELEASE.json v2 of OriginalBowUse and OriginalPlayerArrows (audible sound points) from actual evidence only.

    python3 -I release_v2.py

Refuses unless: every bound unit still has its recorded hash; the v1 silent corpora (arm64 + x86_64) replay PASS with the
v1 replay drivers rebuilt on the v2 sources; the audible corpora (arm64 + x86_64) replay PASS with ReplayAudio; the audio
captures ran an unmodified Terraria.exe; the audio controls (r1) and the re-run v1 controls (g1) of the module have no
SURVIVED / NOT-APPLIED entry. The v1 RELEASE.json is kept as RELEASE.v1.json (cloned before this script ran) and referenced.
"""
import datetime, hashlib, json, subprocess
from pathlib import Path
HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

AUDIO = {'arm64': 'mono-arm64-scuukt3i', 'x86_64': 'mono-x86_64-uhaapfv9'}
MODULES = {
  'Lean4Terria.OriginalBowUse': {
    'dir': HERE.parent / 'original-bow-use', 'build': 'rel-bow', 'driver': 'ReplayBowUse.lean',
    'silent': {'arm64': 'mono-arm64-2yowc7nq', 'x86_64': 'mono-x86_64-_4dijmjp'}},
  'Lean4Terria.OriginalPlayerArrows': {
    'dir': HERE.parent / 'original-player-arrows', 'build': 'rel-arrows', 'driver': 'ReplayPlayerArrows.lean',
    'silent': {'arm64': 'mono-arm64-6y__ycee', 'x86_64': 'mono-x86_64-c9n8x8sf'}},
}

def receipt_of(build):
    r = json.loads((HERE / 'builds' / build / 'receipt.json').read_text())
    for u in r['units']:
        assert sha(u['source']) == u['sourceSha256'], u['module']
        assert sha(u['original']) == u['sourceSha256'], 'source drift: ' + u['module']
    assert sha(r['executable']) == r['executableSha256'], build
    return r

def replay(build, receipt, capture_dir, label):
    native = capture_dir / 'native.json'
    meta = json.loads((capture_dir / 'capture.json').read_text())
    assert meta['exitCode'] == 0 and meta['nativeSha256'] == sha(native), capture_dir
    integrity = json.loads((capture_dir / 'input-integrity.json').read_text())
    assert integrity['before'] == integrity['after'], capture_dir
    out = HERE / 'runs' / f'release-v2-{label}.json'
    r = subprocess.run([receipt['executable'], str(native), str(out)], capture_output=True, text=True, timeout=1800)
    (HERE / 'runs' / f'release-v2-{label}.log').write_text(r.stdout + r.stderr)
    assert r.returncode == 0 and 'PASS' in r.stdout, label
    entry = {'capture': str(capture_dir.relative_to(HERE.parent)), 'nativeSha256': sha(native), 'arch': meta['arch'],
             'launcherSha256': meta['launcherSha256'], 'installedTerrariaExeSha256': meta['installedTerrariaExeSha256'],
             'probeSourceSha256': meta['probeSourceSha256'], 'inputIntegrityUnchanged': True, 'build': build,
             'summary': json.loads(out.read_text()), 'stdoutTail': r.stdout.strip().splitlines()[-1]}
    for k in ('terrariaExeUnmodified', 'fnaCloneSha256', 'fnaRecordingSha256', 'audioPatchSourceSha256'):
        if k in meta: entry[k] = meta[k]
    if 'terrariaExeUnmodified' in meta: assert meta['terrariaExeUnmodified'] is True
    return entry

audio_receipt = receipt_of('rel-audio')
r1 = json.loads((HERE / 'controls/r1/results.json').read_text())['results']
g1 = json.loads((HERE / 'controls/g1/results.json').read_text())['results']
for module, m in MODULES.items():
    receipt = receipt_of(m['build'])
    unit = next(u for u in receipt['units'] if u['module'] == module)
    formal = REPO / (module.replace('.', '/') + '.lean')
    assert sha(formal) == unit['sourceSha256']
    assert next(u for u in audio_receipt['units'] if u['module'] == module)['sourceSha256'] == unit['sourceSha256']
    assert sha(HERE / m['driver']) == sha(m['dir'] / m['driver']), 'v1 replay driver differs'
    runs = {}
    for arch in ('arm64', 'x86_64'):
        runs['silent-' + arch] = replay(m['build'], receipt, m['dir'] / m['silent'][arch], module.split('.')[-1] + '-silent-' + arch)
        runs['audio-' + arch] = replay('rel-audio', audio_receipt, HERE / AUDIO[arch], module.split('.')[-1] + '-audio-' + arch)
    controls = [c for c in r1 if c['target'] == module] + [c for c in g1 if c['target'] == module]
    statuses = [c['status'] for c in controls]
    assert statuses and 'SURVIVED' not in statuses and 'NOT-APPLIED' not in statuses, statuses
    assert all(c['moduleSha256'] == unit['sourceSha256'] for c in controls)
    v1 = m['dir'] / 'RELEASE.v1.json'
    release = {
      'module': module, 'version': 2, 'game': 'Terraria desktop 1.4.5.8 Classic',
      'time': datetime.datetime.now().isoformat(timespec='seconds'),
      'change': ('itemCheckM / UseSound / useSoundAt / playUseSound: the use sound at its original place (Item_5 pitch '
                 'Main.rand.Next(-6, 7) between the per-frame Next(3) and the ammo rolls); itemCheck unchanged')
                if module.endswith('BowUse') else
                ('Context.onSound (HitSound after HitEffect, DeathSound before NPCLoot) and Context.onKillSound (Kill Dig, '
                 'before the ten dust), digSound, Hit.sounds / styleCalls, Step.sounds; defaults reproduce v1'),
      'requestedBy': 'Root for main session A (S03 projectile pool, audible window sound)',
      'previousRelease': {'file': 'RELEASE.v1.json', 'sha256': sha(v1), 'formalSourceSha256': json.loads(v1.read_text())['formalSource']['sha256']},
      'formalSource': {'path': str(formal.relative_to(REPO)), 'sha256': unit['sourceSha256'], 'oleanSha256': unit['oleanSha256'],
                       'cSha256': unit['cSha256'], 'objectSha256': unit['objectSha256']},
      'boundBuilds': {b: {'receipt': f'original-bow-arrow-audio/builds/{b}/receipt.json', 'receiptSha256': sha(HERE / 'builds' / b / 'receipt.json'),
                          'executableSha256': rc['executableSha256'],
                          'units': [{k: u[k] for k in ('module', 'sourceSha256', 'oleanSha256', 'cSha256', 'objectSha256')} for u in rc['units']],
                          'toolchain': rc['toolchain']}
                      for b, rc in ((m['build'], receipt), ('rel-audio', audio_receipt))},
      'nativeHost': ('shipped macOS Mono 6.13 (APFS clone of Terraria.bin.osx) + unmodified clone of Terraria.exe, reflection only, '
                     'sandboxed; audio corpora: the private FNA.dll clone carries recording hooks (AudioPatch.cs, as in the released '
                     'OriginalNightEnemies evidence), loaded sound assets without audio data'),
      'runs': runs,
      'corporaIdentical': {'silent': runs['silent-arm64']['nativeSha256'] == runs['silent-x86_64']['nativeSha256'],
                           'audio': runs['audio-arm64']['nativeSha256'] == runs['audio-x86_64']['nativeSha256']},
      'negativeControls': {'audioRun': 'original-bow-arrow-audio/controls/r1', 'v1RerunOnV2': 'original-bow-arrow-audio/controls/g1',
                           'count': len(statuses), 'detected': statuses.count('DETECTED'), 'buildFailed': statuses.count('BUILD-FAILED'),
                           'survived': 0, 'results': [{k: c.get(k) for k in ('name', 'status', 'mutantSha256', 'first')} for c in controls]},
      'documents': {n: sha(m['dir'] / n) for n in ('INTERFACE.md', 'INTERFACE.v1.md', 'REPORT.md', 'FAILURES.md')},
      'audioDocuments': {n: sha(HERE / n) for n in ('REPORT.md', 'FAILURES.md', 'COORDINATION.md')},
      'evidenceFiles': {n: sha(HERE / n) for n in ('AudioProbe.cs', 'AudioPatch.cs', 'capture_audio.py', 'safeio.py', 'ReplayAudio.lean',
                                                   'ReplayBowUse.lean', 'ReplayPlayerArrows.lean', 'private_build.py', 'controls.py',
                                                   'controls_regress.py', 'release_v2.py')},
    }
    (m['dir'] / 'RELEASE.json').write_text(json.dumps(release, indent=2, ensure_ascii=False) + '\n')
    print(module, 'RELEASE.json v2', sha(m['dir'] / 'RELEASE.json'))
