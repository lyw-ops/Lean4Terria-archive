"""Write RELEASE.json from actual evidence only. Refuses unless every bound file still has its recorded hash,
both final corpora replay PASS with the bound executable (re-run here), and controls have no SURVIVED/NOT-APPLIED."""
import hashlib, json, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
build, arm, x86, controls = sys.argv[1:5]
receipt = json.loads((HERE / 'builds' / build / 'receipt.json').read_text())
module = REPO / 'Lean4Terria/OriginalBowUse.lean'
unit = next(u for u in receipt['units'] if u['module'] == 'Lean4Terria.OriginalBowUse')
assert sha(module) == unit['sourceSha256'], 'formal module source changed since the bound build'
for u in receipt['units']:
    assert sha(u['source']) == u['sourceSha256'], u['module']
    assert sha(u['original']) == u['sourceSha256'], 'dependency drift: ' + u['module']
exe = Path(receipt['executable']); assert sha(exe) == receipt['executableSha256']
runs = {}
for label, cap in [('arm64', arm), ('x86_64', x86)]:
    native = HERE / cap / 'native.json'
    meta = json.loads((HERE / cap / 'capture.json').read_text())
    assert meta['exitCode'] == 0 and meta['nativeSha256'] == sha(native)
    integrity = json.loads((HERE / cap / 'input-integrity.json').read_text())
    assert integrity['before'] == integrity['after']
    out = HERE / 'runs' / f'release-{label}-summary.json'
    r = subprocess.run([str(exe), str(native), str(out)], capture_output=True, text=True, timeout=1200)
    (HERE / 'runs' / f'release-{label}.log').write_text(r.stdout + r.stderr)
    assert r.returncode == 0 and 'PASS' in r.stdout, label
    runs[label] = {'capture': cap, 'nativeSha256': sha(native), 'arch': meta['arch'], 'launcherSha256': meta['launcherSha256'],
                   'launcherLipo': meta['launcherLipo'], 'installedTerrariaExeSha256': meta['installedTerrariaExeSha256'],
                   'probeSourceSha256': meta['probeSourceSha256'], 'probeExeSha256': meta['probeExeSha256'],
                   'inputIntegrityUnchanged': True, 'summary': json.loads(out.read_text()), 'stdoutTail': r.stdout.strip().splitlines()[-1]}
ctl = json.loads((HERE / 'controls' / controls / 'results.json').read_text())
statuses = [c['status'] for c in ctl['results']]
assert 'SURVIVED' not in statuses and 'NOT-APPLIED' not in statuses, statuses
assert ctl['moduleSha256'] == unit['sourceSha256']
release = {
  'module': 'Lean4Terria.OriginalBowUse', 'leaf': 'leaf-queue section 2 row 3 (G03)', 'version': 'Terraria desktop 1.4.5.8 Classic',
  'time': __import__('datetime').datetime.now().isoformat(timespec='seconds'),
  'formalSource': {'path': 'Lean4Terria/OriginalBowUse.lean', 'sha256': unit['sourceSha256'],
                   'oleanSha256': unit['oleanSha256'], 'cSha256': unit['cSha256'], 'objectSha256': unit['objectSha256']},
  'boundBuild': {'receipt': f'builds/{build}/receipt.json', 'receiptSha256': sha(HERE / 'builds' / build / 'receipt.json'),
                 'executableSha256': receipt['executableSha256'], 'responseFileSha256': receipt['responseFileSha256'],
                 'units': [{k: u[k] for k in ('module', 'sourceSha256', 'oleanSha256', 'cSha256', 'objectSha256')} for u in receipt['units']],
                 'toolchain': receipt['toolchain']},
  'nativeHost': 'shipped macOS Mono 6.13 (APFS clone of Terraria.bin.osx) + unmodified clone of Terraria.exe, reflection only, sandboxed',
  'runs': runs,
  'corporaIdentical': runs['arm64']['nativeSha256'] == runs['x86_64']['nativeSha256'],
  'negativeControls': {'run': controls, 'count': len(statuses), 'detected': statuses.count('DETECTED'),
                       'buildFailed': statuses.count('BUILD-FAILED'), 'survived': 0,
                       'results': [{k: c.get(k) for k in ('name', 'status', 'mutantSha256', 'first')} for c in ctl['results']]},
  'scope': 'one Player.ItemCheck() per frame, local player holding the Wooden Bow (also prefixes 17 and 65); empty ammo and ammo '
           'only in cursor slot 58 (blocked); ammo-slot vs inventory priority and order; empty slot skipped; last stack consumed to '
           'air then blocked; hold without autoReuse; two clicks; each conservation flag and all together; magic quiver speed; '
           'archery x1.2; aims left/up/at the point/facing change; reverse gravity; gfxOffY; sub-pixel position; frozen (CCed); '
           'typed spawn handed to OriginalPlayerArrows and two end-to-end arrows (hit on a green slime; arc to the floor) through '
           'the same frame projectile phase',
  'notCovered': 'mounts/pulley/sleeping/sitting/stool, fullRotation, buffered hotbar change, pending inventory actions, ammo '
                'cycling, multiplayer, molten quiver, sharp barb, noItems, ammo other than 40/41; magic quiver on non-zero base '
                'knockback and the archery 20 cap have no native coverage (Wooden Bow knockBack 0, speed 9.1)',
  'diagnosticOnlyNotEvidence': ['diag-arm64-okxe0vt6', 'capture_diag.py', 'DiagPatch.cs'],
  'documents': {n: sha(HERE / n) for n in ('INTERFACE.md', 'REPORT.md', 'FAILURES.md')},
  'evidenceFiles': {n: sha(HERE / n) for n in ('BowProbe.cs', 'capture_mono.py', 'safeio.py', 'ReplayBowUse.lean',
                                               'private_build.py', 'controls.py', 'release.py', 'tools/reach.py', 'xnb.txt')},
}
(HERE / 'RELEASE.json').write_text(json.dumps(release, indent=2, ensure_ascii=False) + '\n')
print('RELEASE.json', sha(HERE / 'RELEASE.json'))
