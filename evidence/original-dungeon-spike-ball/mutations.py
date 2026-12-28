"""Compile wrong NPC70 rules, then require rejection by continuous native data."""
from pathlib import Path
import json
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
SOURCE = (REPO / 'Lean4Terria/OriginalDungeonSpikeBall.lean').read_text()
DATA = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / 'controlled-bxknj186/native.json'
MUTANTS = {
    'integer-half-width': ('single x - 25.5', 'single x - 25'),
    'omit-initial-rng': ('let (roll,rng) := rng.next 15', 'let (roll,drawn) := rng.next 15'),
    'omit-horizontal-initial-reversal': ('direction := -n.direction,directionY := -n.directionY', 'direction := n.direction,directionY := -n.directionY'),
    'omit-initial-anchor-shift': ('n.position.y + single (n.height / 2 + 8)', 'n.position.y'),
    'hardcode-initial-phase-15': ('single (speed / acceleration / 2).toInt32.toInt', '(15 : Float32)'),
    'add-gravity': ('n := { n with oldPosition := n.position,oldDirection := n.direction,position := n.position + n.velocity }', 'n := { n with velocity.y := n.velocity.y + 0.3 }\n  n := { n with oldPosition := n.position,oldDirection := n.direction,position := n.position + n.velocity }'),
    'use-terrain-collision': ('n := { n with oldPosition := n.position,oldDirection := n.direction,position := n.position + n.velocity }', 'n := OriginalGreenSlime.updateCollision world.grid 0 n'),
    'update-old-velocity': ('oldPosition := n.position,oldDirection := n.direction,position := n.position + n.velocity', 'oldPosition := n.position,oldDirection := n.direction,oldVelocity := n.velocity,position := n.position + n.velocity'),
    'vulnerable-to-weapons': ('dontTakeDamage := true', 'dontTakeDamage := false'),
    'omit-check-active': ('OriginalGreenSlime.checkActive world players n', '(n, #[])'),
}

results = []
for name, (old, new) in MUTANTS.items():
    assert SOURCE.count(old) == 1, (name, SOURCE.count(old))
    home = ROOT / 'mutants' / name
    target = home / 'Lean4Terria'
    target.mkdir(parents=True, exist_ok=True)
    deps = REPO / '.lake/build/lib/lean/Lean4Terria'
    for p in deps.rglob('*.olean'):
        rel = p.relative_to(deps)
        if rel == Path('OriginalDungeonSpikeBall.olean'):
            continue
        q = target / rel
        q.parent.mkdir(parents=True, exist_ok=True)
        if not q.exists():
            q.symlink_to(p)
    path = target / 'OriginalDungeonSpikeBall.lean'
    path.write_text(SOURCE.replace(old, new))
    env = dict(os.environ, LEAN_PATH=str(home))
    build = subprocess.run(['lean', '-o', str(target / 'OriginalDungeonSpikeBall.olean'), str(path)],
                           cwd=REPO, env=env, capture_output=True, text=True, timeout=180)
    (home / 'compile.log').write_text(build.stdout + build.stderr)
    assert build.returncode == 0, (name, build.stdout, build.stderr)
    run = subprocess.run(['lean', '--run', str(ROOT / 'Replay.lean'), str(DATA)],
                         cwd=REPO, env=env, capture_output=True, text=True, timeout=180)
    (home / 'replay.log').write_text(run.stdout + run.stderr)
    failure = next((s for s in (run.stdout + run.stderr).splitlines()
                    if s.startswith('uncaught exception:')), None)
    assert run.returncode != 0 and failure, (name, run.returncode, run.stdout[-1000:], run.stderr[-1000:])
    results.append(dict(name=name, compiled=True, detected=True, firstDifference=failure))
    (ROOT / 'mutation-results.json').write_text(json.dumps(results, indent=2) + '\n')
    print('DETECTED', name, failure[:240], flush=True)
print('PASS', len(results), 'compiled Spike Ball native semantic negative controls', flush=True)
