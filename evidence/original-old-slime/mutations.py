"""Compile wrong NPC685 rules, then require rejection by continuous native data."""
from pathlib import Path
import json
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
SOURCE = (REPO / 'Lean4Terria/OriginalOldSlime.lean').read_text()
DATA = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / 'controlled-awfzi6a2/native.json'
MUTANTS = {
    'omit-jump-rng': ('random := next', 'random := random'),
    'omit-horizontal-damping': ('n.velocity.x * 0.2, n.velocity.y * 0.5', 'n.velocity.x, n.velocity.y * 0.5'),
    'omit-vertical-damping': ('n.velocity.x * 0.2, n.velocity.y * 0.5', 'n.velocity.x * 0.2, n.velocity.y'),
    'reverse-turn-condition': ('if turn == 0 then', 'if turn != 0 then'),
    'dungeon-slime-ai-speed': ('n := { n with aiAction := 0 }', 'n := { n with ai0 := n.ai0 + 3 }\n  n := { n with aiAction := 0 }'),
    'generic-slime-animation': ('let (checked, nearby) := OriginalGreenSlime.checkActive world players n', 'n := OriginalGreenSlime.findFrame world n\n  let (checked, nearby) := OriginalGreenSlime.checkActive world players n'),
    'guide-regeneration-six': ('regen := regen + 1', 'regen := regen + 6'),
    'early-regeneration': ('if regen > 180 then', 'if regen >= 180 then'),
    'omit-check-active': ('OriginalGreenSlime.checkActive world players n', '(n, #[])'),
    'hostile-classification': ('friendly := true', 'friendly := false'),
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
        if rel == Path('OriginalOldSlime.olean'):
            continue
        q = target / rel
        q.parent.mkdir(parents=True, exist_ok=True)
        if not q.exists():
            q.symlink_to(p)
    path = target / 'OriginalOldSlime.lean'
    path.write_text(SOURCE.replace(old, new))
    env = dict(os.environ, LEAN_PATH=str(home))
    build = subprocess.run(['lean', '-o', str(target / 'OriginalOldSlime.olean'), str(path)],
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
print('PASS', len(results), 'compiled native semantic negative controls', flush=True)
