"""Remove coverage-2 search capture dirs (rebuildable with tools/capture_variant.py cavern X Y TICKS), after keeping
scenario.json, native.json births summary and a deleted-manifest (path, size, sha256) under coverage-2/search/<run>/."""
import hashlib, json, shutil, sys
from pathlib import Path
SEARCH = Path(__file__).resolve().parents[1] / 'search'
CAP = Path('~/Lean4Terria/.lake/original-player-death-client')
freed = 0
for name in sys.argv[1:]:
    run = CAP / name
    assert run.is_dir() and name.startswith('run-g02s_cavern_'), name
    keep = SEARCH / name
    keep.mkdir(exist_ok=True)
    for f in ('scenario.json', 'input-integrity.json'):
        if (run / f).is_file():
            shutil.copy(run / f, keep / f)
    files = []
    for f in sorted(run.rglob('*')):
        if f.is_file() and not f.is_symlink():
            files.append(dict(path=str(f.relative_to(run)), size=f.stat().st_size, sha256=hashlib.sha256(f.read_bytes()).hexdigest()))
            freed += f.stat().st_size
    (keep / 'deleted-manifest.json').write_text(json.dumps(dict(dir=str(run), reason='coverage-2 search attempt; the chosen positions were recaptured by timeline.py g02_cavern_spawn / g02_cavern_spawn_chest; rebuild: tools/capture_variant.py cavern X Y TICKS', files=files), indent=1) + '\n')
    shutil.rmtree(run)
    print('removed', run, len(files), 'files')
print('apparent bytes freed', freed)
