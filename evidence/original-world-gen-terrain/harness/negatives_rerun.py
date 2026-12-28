"""Re-run the already-built negatives-run1 mutant executables (unchanged binaries, hashes recorded) on a newer
corpus; writes RUN2/results.json + per-mutant logs. Builds nothing.

    python3 -I negatives_rerun.py RUN1_DIR RUN2_DIR CORPUS
"""
import hashlib, json, subprocess, sys
from pathlib import Path
run1, run2, corpus = (Path(a).resolve() for a in sys.argv[1:4])
run2.mkdir(exist_ok=False)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
out = []
for r in json.loads((run1 / 'results.json').read_text()):
    exe = run1 / r['name'] / 'replay'
    rec = {'name': r['name'], 'run1Status': r['status']}
    if not exe.exists():
        rec['status'] = r['status']
    else:
        p = subprocess.run([str(exe), str(corpus)], capture_output=True, text=True)
        (run2 / f"{r['name']}.replay.log").write_text(p.stdout + p.stderr)
        rec.update(status={0: 'SURVIVED', 1: 'detected'}.get(p.returncode, f'exit{p.returncode}'), executableSha256=sha(exe),
                   summary=p.stdout.strip().splitlines()[-1] if p.stdout.strip() else '')
    out.append(rec); print(json.dumps(rec)[:200], flush=True)
(run2 / 'results.json').write_text(json.dumps({'corpus': str(corpus), 'corpusSha256': sha(corpus), 'results': out}, indent=2) + '\n')
print('detected', sum(x['status'] == 'detected' for x in out), 'of', len(out))
