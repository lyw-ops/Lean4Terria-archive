"""Negative controls: each mutant is one meaningful branch/order/constant error in OriginalRainNpcs.lean.

    python3 -I controls.py NATIVE.json RUN_NAME

For every mutant: write controls/RUN_NAME/<name>/OriginalRainNpcs.lean (the replacement must apply exactly
once), build it privately with `private_build.py --module-source`, run the replay on NATIVE.json and record
DETECTED (replay failed, message kept) / SURVIVED (replay passed) / BUILD-FAILED. Results:
controls/RUN_NAME/results.json. Nothing is deleted.
"""
import hashlib, json, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent  # .lake.nosync/<task> -> repo
MODULE = REPO / 'Lean4Terria/OriginalRainNpcs.lean'
native, run = sys.argv[1], sys.argv[2]

M = [
 ('net-scale-small-0.95', '| -54 => some (223, 0.9)', '| -54 => some (223, 0.95)'),
 ('knockback-resist-unscaled', 'b.knockBackResist * (2 - scale)', 'b.knockBackResist * scale'),
 ('time-left-no-1.25', '(Float.ofInt activeTime * 1.25)', '(Float.ofInt activeTime * 1.0)'),
 ('birth-anchor-off-by-one', 'single (y - height)⟩', 'single (y - height + 1)⟩'),
 ('rain-zombie-speed-1.0', 'def speedBase : Float32 := 1.05', 'def speedBase : Float32 := 1.0'),
 ('zombie-groan-roll-missing', 'if pursue then rng.next 1000 else (1, rng)', 'if pursue then (1, rng) else (1, rng)'),
 ('fish-reset-inverted', '    canHitCenters grid n.center target.center\n', '    !canHitCenters grid n.center target.center\n'),
 ('fish-acceleration-0.06', 'let mut acc : Float32 := 0.05', 'let mut acc : Float32 := 0.06'),
 ('fish-max-speed-2.5', 'let mut maxX : Float32 := 3', 'let mut maxX : Float32 := 2.5'),
 ('fish-frame-5-ticks', 'if n.frameCounter ≥ 6 then n := { n with frameY := n.frameY + 32', 'if n.frameCounter ≥ 5 then n := { n with frameY := n.frameY + 32'),
 ('fish-rotation-0.25', 'rotation := n.velocity.y * 0.2 }', 'rotation := n.velocity.y * 0.25 }'),
 ('fish-gravity-applied', '    let n := move world.grid true gravity n\n', '    let n := move world.grid true gravity { n with velocity.y := n.velocity.y + gravity }\n'),
 ('umbrella-hop-5.5', 'n := { n with velocity.y := -6, velocity.x', 'n := { n with velocity.y := -5.5, velocity.x'),
 ('umbrella-frame-height-48', 'let w := { world with frameHeight := 60, frameCount := 2 }', 'let w := { world with frameHeight := 48, frameCount := 2 }'),
 ('zombie-death-dust-40', 'deadCount := 50, deadSpeed := fun d => ⟨2.5', 'deadCount := 40, deadSpeed := fun d => ⟨2.5'),
 ('zombie-gore-offset-32', '(311, 34, true), (311, 34, true)', '(311, 32, true), (311, 32, true)'),
 ('fish-hit-dust-factor-100', 'factor := 20', 'factor := 100'),
 ('umbrella-dust-type-5', 'dust := 4, alpha := 100', 'dust := 5, alpha := 100'),
 ('live-dust-floor', '.ceil.toUInt64.toNat', '.floor.toUInt64.toNat'),
 ('gore-scale-ignored', '(if scaled then n.scale else 1)', '1'),
 ('gore-up-range-30', 'let (up, random) := random.next 10 31', 'let (up, random) := random.next 10 30'),
 ('rain-armor-1-in-25', 'out.random.next 0 20', 'out.random.next 0 25'),
 ('glowstick-max-3', '    out := (common env position 282 1 1 4 out).2\n  | .flyingFish', '    out := (common env position 282 1 1 3 out).2\n  | .flyingFish'),
 ('fish-4021-missing', '    out := (common env position 4021 50 1 1 out).2\n', ''),
 ('gel-even-with-umbrella', '    if !umbrella then out := (common', '    out := (common'),
 ('contact-damage-plus-one', 'npc.toCombatNpc npc.body.damage body', 'npc.toCombatNpc (npc.body.damage + 1) body'),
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
    src = d / 'OriginalRainNpcs.lean'
    src.write_text(base.replace(old, new))
    b = subprocess.run([sys.executable, '-I', str(HERE / 'private_build.py'), f'ctl-{run}-{name}', str(HERE / 'ReplayRainNpcs.lean'),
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
