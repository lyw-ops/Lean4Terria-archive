"""Re-run the released negative controls of OriginalBowUse (r2, 23 mutants) and OriginalPlayerArrows (r2, 23 mutants)
on the CHANGED formal sources, with the released replay drivers (byte-identical clones ReplayBowUse.lean /
ReplayPlayerArrows.lean) against the released silent corpora. The mutant lists are read (not modified) from
../original-bow-use/controls.py and ../original-player-arrows/controls.py.

    python3 -I controls_regress.py RUN_NAME
"""
import ast, hashlib, json, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
run = sys.argv[1]

def mutants(path):
    tree = ast.parse(Path(path).read_text())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, 'id', None) == 'M' for t in node.targets):
            return ast.literal_eval(node.value)
    raise SystemExit('no M in ' + str(path))

SETS = [
  ('Lean4Terria.OriginalBowUse', HERE.parent / 'original-bow-use/controls.py', 'ReplayBowUse.lean',
   HERE.parent / 'original-bow-use/mono-arm64-2yowc7nq/native.json'),
  ('Lean4Terria.OriginalPlayerArrows', HERE.parent / 'original-player-arrows/controls.py', 'ReplayPlayerArrows.lean',
   HERE.parent / 'original-player-arrows/mono-arm64-6y__ycee/native.json'),
]
out = HERE / 'controls' / run
out.mkdir(parents=True, exist_ok=False)
results = []
for target, listing, driver, native in SETS:
    module = REPO / (target.replace('.', '/') + '.lean')
    base = module.read_text()
    for name, old, new in mutants(listing):
        tag = target.split('.')[-1] + '-' + name
        count = base.count(old)
        if count != 1 and 'kill ' in old:
            # `kill` now takes the context (`kill ctx step …`); the same mutation, adapted mechanically
            old, new = (x.replace('kill {', 'kill ctx {').replace('kill step', 'kill ctx step') for x in (old, new))
            count = base.count(old)
            name = name + ' (kill ctx)'
        if count != 1:
            results.append({'name': tag, 'status': 'NOT-APPLIED', 'occurrences': count}); print(tag, 'NOT-APPLIED', count, flush=True); continue
        d = out / tag; d.mkdir()
        src = d / module.name
        src.write_text(base.replace(old, new))
        b = subprocess.run([sys.executable, '-I', str(HERE / 'private_build.py'), f'ctl-{run}-{tag}', str(HERE / driver),
                            '--target', target, '--module-source', str(src)], capture_output=True, text=True)
        (d / 'build.out').write_text(b.stdout + b.stderr)
        entry = {'name': tag, 'target': target, 'native': str(native), 'moduleSha256': hashlib.sha256(base.encode()).hexdigest(),
                 'mutantSha256': hashlib.sha256(src.read_bytes()).hexdigest()}
        if b.returncode:
            entry['status'] = 'BUILD-FAILED'
        else:
            exe = HERE / 'builds' / f'ctl-{run}-{tag}' / 'replay'
            r = subprocess.run([str(exe), str(native)], capture_output=True, text=True, timeout=1200)
            (d / 'replay.out').write_text(r.stdout + r.stderr)
            entry['status'] = 'SURVIVED' if r.returncode == 0 else 'DETECTED'
            entry['first'] = ((r.stderr.strip() or r.stdout.strip()).splitlines() or [''])[-1][:300]
        results.append(entry)
        print(tag, entry['status'], entry.get('first', '')[:160], flush=True)
(out / 'results.json').write_text(json.dumps({'results': results}, indent=2) + '\n')
print({s: sum(1 for r in results if r['status'] == s) for s in {r['status'] for r in results}})
