"""Compiled negative controls: each mutant is a textual edit of the formal OriginalWorldGenPlan source, built with
build.py (--engine) into its own directory and replayed on the shipped-Mono arm64 corpus.
detected = replay exit 1; survived = exit 0; buildfailure = no executable. Every result (and log) kept.

    python3 -I negatives.py RUN_DIR CORPUS
"""
import json, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
REPO = Path('~/Documents/ChatGPT/Lean4Terria')
SRC = (REPO / 'Lean4Terria/OriginalWorldGenPlan.lean').read_text()

M = {
 'generate-resume-ignores-manifest': ('  let mut aborted := false\n  for _ in [0:fuel] do', '  let mut aborted := false\n  let base := s.results.size\n  for _ in [0:fuel] do'),
}

run = Path(sys.argv[1]).resolve(); corpus = Path(sys.argv[2]).resolve()
run.mkdir(exist_ok=False)
results = []
for name, (old, new) in M.items():
    n = SRC.count(old)
    if n != 1:
        results.append({'name': name, 'status': 'invalid-mutation', 'occurrences': n}); print(name, 'invalid', n, flush=True); continue
    src = run / f'{name}.lean'
    src.write_text(SRC.replace(old, new).replace('    if s.results.size == passes.size then break\n', '    if s.results.size - base == passes.size then break\n').replace('    let pass := passes[s.results.size]!', '    let pass := passes[s.results.size - base]!'))
    t = time.time()
    b = subprocess.run([sys.executable, '-I', str(HERE / 'build.py'), str(run / name), str(HERE / 'ReplayWorldGen.lean'), '--engine', str(src)], capture_output=True, text=True)
    exe = run / name / 'replay'
    if b.returncode or not exe.exists():
        status, tail = 'buildfailure', (b.stdout + b.stderr)[-400:]
    else:
        r = subprocess.run([str(exe), str(corpus)], capture_output=True, text=True)
        (run / f'{name}.replay.log').write_text(r.stdout + r.stderr)
        status = {0: 'SURVIVED', 1: 'detected'}.get(r.returncode, f'exit{r.returncode}')
        tail = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ''
    rec = {'name': name, 'status': status, 'mutantSourceSha256': __import__('hashlib').sha256(src.read_bytes()).hexdigest(), 'seconds': round(time.time() - t, 1), 'summary': tail}
    results.append(rec); print(json.dumps(rec), flush=True)
(run / 'results.json').write_text(json.dumps(results, indent=2) + '\n')
print('detected', sum(r['status'] == 'detected' for r in results), 'of', len(results))
