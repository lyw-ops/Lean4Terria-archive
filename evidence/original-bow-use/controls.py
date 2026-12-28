"""Negative controls: each mutant is one meaningful branch/order/constant error in OriginalBowUse.lean.

    python3 -I controls.py NATIVE.json RUN_NAME

For every mutant: write controls/RUN_NAME/<name>/OriginalBowUse.lean (the replacement must apply exactly
once), build it privately with `private_build.py --module-source`, run the replay on NATIVE.json and record
DETECTED (replay failed, message kept) / SURVIVED (replay passed) / BUILD-FAILED. Results:
controls/RUN_NAME/results.json. Nothing is deleted.
"""
import hashlib, json, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
MODULE = REPO / 'Lean4Terria/OriginalBowUse.lean'
native, run = sys.argv[1], sys.argv[2]

M = [
 ('per-frame-roll-missing', '  let (hit, random) := roll random 3\n', '  let (hit, random) := (false, random)\n'),
 ('revolver-bonus-ignored', 'revolverCritChanceBonus := state.revolverCritChanceBonus - 2', 'revolverCritChanceBonus := state.revolverCritChanceBonus'),
 ('hasAmmo-includes-cursor', '(List.range 58).any fun i =>', '(List.range 59).any fun i =>'),
 ('ammo-order-inventory-first', 'def ammoOrder : Array Nat := (List.range 8).toArray.map (· + 50) ++ (List.range 54).toArray', 'def ammoOrder : Array Nat := (List.range 58).toArray'),
 ('conservation-short-circuit', '    if on then\n      let (hit, next) := roll random n', '    if on && !save then\n      let (hit, next) := roll random n'),
 ('consume-even-if-saved', '  if !save && ammo.consumable then', '  if ammo.consumable then'),
 ('last-stack-keeps-type', 'if s.stack - 1 ≤ 0 then {} else', 'if s.stack - 1 < 0 then {} else'),
 ('quiver-speed-missing', '    kb := kb * 1.1\n    speed := speed * 1.1', '    kb := kb * 1.1'),
 ('archery-ignored', '    speed := speed * 1.2\n', ''),
 ('item-time-not-applied', 'itemTime := bow.stats.useTime, itemTimeMax := bow.stats.useTime', 'itemTimeMax := bow.stats.useTime'),
 ('animation-plus-one', '        (if bow.autoReuse && bow.stats.reuseDelay == 0', '        (if !bow.autoReuse && bow.stats.reuseDelay == 0'),
 ('release-not-required', 'if frame.controlUseItem && state.releaseUseItem && state.itemAnimation == 0', 'if frame.controlUseItem && state.itemAnimation == 0'),
 ('zero-aim-faces-right', 'state := { state with direction := if dot > 0 then 1 else -1 }', 'state := { state with direction := if dot ≥ 0 then 1 else -1 }'),
 ('gravity-flip-ignored', '  if frame.gravDir == -1 then\n    vy := frame.screenPosition.y', '  if false then\n    vy := frame.screenPosition.y'),
 ('gfx-offset-ignored', '  let c : Vector := ⟨center.x, center.y + frame.gfxOffY⟩', '  let c : Vector := ⟨center.x, center.y⟩'),
 ('projectile-from-bow', 'let projectile := if ammo.shoot > 0 then ammo.shoot else bow.shoot', 'let projectile := bow.shoot'),
 ('ccd-not-blocking', '  if frame.ccd then\n', '  if false then\n'),
 ('rotation-without-direction', '(Float.atan2 (vy * dir).toFloat (vx * dir).toFloat)', '(Float.atan2 vy.toFloat vx.toFloat)'),
 ('time-decrement-after-shoot', '  if state.itemTime > 0 then state := { state with itemTime := state.itemTime - 1 }\n', ''),
 ('point-uses-bottom-only', '  ⟨anchor.x + rx + ox, anchor.y + ry + oy⟩', '  ⟨anchor.x + rx + ox, anchor.y + oy⟩'),
 ('ammo-damage-dropped', '  if num > 0 then\n    damage := damage +', '  if num < 0 then\n    damage := damage +'),
 ('magic-quiver-roll-missing', '[(flags.magicQuiver && arrowLauncher, 5), (flags.ammoBox, 5)', '[(flags.ammoBox, 5)'),
 ('ammo-cost-75-as-5', '(flags.ammoCost75, 4)', '(flags.ammoCost75, 5)'),
]

out = HERE / 'controls' / run
out.mkdir(parents=True, exist_ok=False)
base = MODULE.read_text()
results = []
for name, old, new in M:
    count = base.count(old)
    if count != 1:
        results.append({'name': name, 'status': 'NOT-APPLIED', 'occurrences': count}); print(name, 'NOT-APPLIED', count, flush=True); continue
    d = out / name; d.mkdir()
    src = d / 'OriginalBowUse.lean'
    src.write_text(base.replace(old, new))
    b = subprocess.run([sys.executable, '-I', str(HERE / 'private_build.py'), f'ctl-{run}-{name}', str(HERE / 'ReplayBowUse.lean'),
                        '--module-source', str(src)], capture_output=True, text=True)
    (d / 'build.out').write_text(b.stdout + b.stderr)
    entry = {'name': name, 'mutantSha256': hashlib.sha256(src.read_bytes()).hexdigest(), 'build': f'builds/ctl-{run}-{name}'}
    if b.returncode:
        entry['status'] = 'BUILD-FAILED'
    else:
        exe = HERE / 'builds' / f'ctl-{run}-{name}' / 'replay'
        entry['executableSha256'] = hashlib.sha256(exe.read_bytes()).hexdigest()
        r = subprocess.run([str(exe), native], capture_output=True, text=True, timeout=1200)
        (d / 'replay.out').write_text(r.stdout + r.stderr)
        entry['status'] = 'SURVIVED' if r.returncode == 0 else 'DETECTED'
        entry['first'] = (r.stderr.strip().splitlines() or [''])[0][:300]
    results.append(entry)
    print(name, entry['status'], entry.get('first', ''), flush=True)
(out / 'results.json').write_text(json.dumps({'native': native, 'moduleSha256': hashlib.sha256(base.encode()).hexdigest(),
                                              'results': results}, indent=2) + '\n')
print({s: sum(1 for r in results if r['status'] == s) for s in {r['status'] for r in results}})
