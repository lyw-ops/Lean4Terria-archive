"""Run cavern search captures in parallel; keep a summary; remove failing run dirs (scenario.json and the birth list
are kept under coverage-2/search/, with a deleted-manifest of the removed files).
usage (repo root): cavern_batch.py TICKS X,Y [X,Y ...]"""
import hashlib, json, os, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
SEARCH = HERE / 'search'
SEARCH.mkdir(exist_ok=True)
SUPPORTED = {1, -3, -7, -8, -9, 32, 71, 70, 34, 46, 359, 68, 123, 685, 3, 2, 31, 294, 295, 296, -13, -14}
ticks = int(sys.argv[1])
points = [tuple(map(int, p.split(','))) for p in sys.argv[2:]]

def one(p):
    x, y = p
    log = SEARCH / f'cavern_{x}_{y}_{ticks}.log'
    with log.open('w') as out:
        r = subprocess.run([sys.executable, str(HERE / 'tools/capture_variant.py'), 'cavern', str(x), str(y), str(ticks)],
                           stdout=out, stderr=subprocess.STDOUT)
    text = log.read_text()
    m = re.search(r'RUN (\S+) BIRTHS (.*)', text)
    if not m:
        return dict(x=x, y=y, ok=False, error=text[-500:])
    run, births = Path(m.group(1)), eval(m.group(2))
    first = next(((t, n) for t, n in births if n not in SUPPORTED), None)
    good = first is not None and 494 <= first[1] <= 506
    row = dict(x=x, y=y, ticks=ticks, run=str(run), births=births, firstUnsupported=first, candidate=good)
    if not good:
        keep = SEARCH / run.name
        keep.mkdir()
        shutil.copy(run / 'scenario.json', keep / 'scenario.json')
        files = []
        for f in sorted(run.rglob('*')):
            if f.is_file() and not f.is_symlink():
                files.append(dict(path=str(f.relative_to(run)), size=f.stat().st_size))
        (keep / 'deleted-manifest.json').write_text(json.dumps(dict(dir=str(run), reason='search attempt, not a candidate (rebuild: capture_variant.py cavern X Y TICKS)', files=files), indent=1) + '\n')
        shutil.rmtree(run)
        row['runRemoved'] = True
    return row

with ThreadPoolExecutor(max_workers=6) as pool:
    rows = list(pool.map(one, points))
summary = SEARCH / 'summary.jsonl'
with summary.open('a') as out:
    for r in rows:
        out.write(json.dumps(r) + '\n')
        print(r['x'], r['y'], 'CANDIDATE' if r.get('candidate') else '-', r.get('firstUnsupported'), r.get('births', r.get('error')), flush=True)
