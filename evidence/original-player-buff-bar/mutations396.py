"""Require compiled Buff396 regressions to fail real native UI data."""
from pathlib import Path
import json
import os
import subprocess
import sys

root = Path(__file__).resolve().parent
repo = root.parents[1]
source = (repo / 'Lean4Terria/OriginalPlayerBuffBar.lean').read_text()
trace = Path(sys.argv[1]).resolve()
registration = ',\n    { id := 396, name := lookup "BuffName.ManaHeat", description := lookup "BuffDescription.ManaHeat" }'
mutants = {
    'missing-production-registration': (registration, ''),
    'no-time-for-396': ('if !buff.noTime &&', 'if !buff.noTime && id != 396 &&'),
    'deny-cancel-for-396': ('&& id != 60 &&', '&& id != 396 && id != 60 &&'),
    'static-tooltip-for-396': ('if buff.id == 396 then', 'if false then'),
    'floor-percentage': ('.toFloat.ceil.toInt64', '.toFloat.floor.toInt64'),
    'multiply-after-float64-promotion': ('(manaHeat * 100).toFloat.ceil', '(manaHeat.toFloat * 100).ceil'),
}
results = []
for name, (old, new) in mutants.items():
    assert source.count(old) == 1, (name, source.count(old))
    home = root / 'mana396' / 'mutants' / name
    module = home / 'Lean4Terria'
    module.mkdir(parents=True, exist_ok=True)
    deps = repo / '.lake/build/lib/lean/Lean4Terria'
    for artifact in deps.rglob('*.olean'):
        rel = artifact.relative_to(deps)
        if rel == Path('OriginalPlayerBuffBar.olean'):
            continue
        target = module / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            target.symlink_to(artifact)
    path = module / 'OriginalPlayerBuffBar.lean'
    path.write_text(source.replace(old, new))
    env = dict(os.environ, LEAN_PATH=str(home))
    build = subprocess.run(['lean', '-o', str(module / 'OriginalPlayerBuffBar.olean'), str(path)],
                           cwd=repo, env=env, capture_output=True, text=True, timeout=180)
    (home / 'compile.log').write_text(build.stdout + build.stderr)
    assert build.returncode == 0, (name, build.stdout, build.stderr)
    run = subprocess.run(['lean', '--run', str(root / 'Replay.lean'), str(trace), str(root / 'fonts')],
                         cwd=repo, env=env, capture_output=True, text=True, timeout=180)
    (home / 'replay.log').write_text(run.stdout + run.stderr)
    failure = next((s for s in (run.stdout + run.stderr).splitlines()
                    if s.startswith('uncaught exception:')), None)
    assert run.returncode != 0 and failure, (name, run.returncode, run.stdout[-1000:], run.stderr[-1000:])
    results.append(dict(name=name, compiled=True, detected=True, firstDifference=failure))
    (root / 'mana396/mutation-results.json').write_text(json.dumps(results, indent=2) + '\n')
    print('DETECTED', name, failure[:240], flush=True)
print('PASS all', len(results), 'compiled Buff396 native negative controls', flush=True)
