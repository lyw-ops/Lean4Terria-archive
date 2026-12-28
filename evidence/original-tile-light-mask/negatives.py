"""Small distinct compiled runtime faults against a pinned actual native corpus.

Usage: python3 -I negatives.py BASELINE_BUILD CORPUS_JSON OUT_DIR
The baseline executable and immutable inputs must exist first. Failed attempts are retained.
"""
from pathlib import Path
import hashlib, importlib.util, json, os, subprocess, sys

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('mask_private_build', HERE / 'build.py')
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)
baseline, corpus, out = map(lambda x: Path(x).resolve(), sys.argv[1:])
out.mkdir(exist_ok=False)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
source = baseline / 'src/Lean4Terria/OriginalTileLightMask.lean'
driver = baseline / 'src/ReplayMask.lean'
base_source = source.read_text()
pinned = {str(p): sha(p) for p in [source, driver, corpus, baseline / 'ReplayMask']}
with (out / 'baseline.log').open('w') as log:
    result = subprocess.run([baseline / 'ReplayMask', corpus], stdout=log, stderr=subprocess.STDOUT)
if result.returncode:
    raise RuntimeError('Baseline did not pass; no fault can be counted')

controls = [
    ('inactive-still-blocks', 'if !t.active then', 'if false then'),
    ('lookup-fault-swallowed', 'let blocks ← lookupBool ctx.tileBlockLight t.typeId.toNat',
     'let blocks := ctx.tileBlockLight[t.typeId.toNat]?.getD false'),
    ('invisible-flag-inverted', 'return ctx.drawInvisibleWalls', 'return !ctx.drawInvisibleWalls'),
    ('tile131-solid', 't.typeId != 131', 'true'),
    ('actuator-ignored', '!t.inActive', 'true'),
    ('slope-ignored', 't.slope == 0', 'true'),
    ('cracked-bricks-solid', 'if cracked then', 'if false then'),
    ('liquid128-is-wet', 't.liquid.toNat <= 128', 't.liquid.toNat < 128'),
    ('lava-is-water', 't.lava || t.liquid.toNat <= 128', 't.liquid.toNat <= 128'),
    ('honey-is-water', 'if t.honey then\n    return 3', 'if t.honey then\n    return 2'),
    ('liquid-overrides-solid', 'if blocked && t.typeId', 'if blocked && t.liquid == 0 && t.typeId'),
    ('null-fault-class', '| none => .error .nullReference', '| none => .error .indexOutOfRange'),
    ('provider-coordinates-swapped', 'let tile ← provider x y', 'let tile ← provider y x'),
    ('provider-fault-mapped-to-null', 'let tile ← provider x y',
     'let tile ← match provider x y with\n    | .ok tile => .ok tile\n    | .error _ => .ok none'),
]
# Fault-order controls: native still indexes tileBlockLight before these later predicates.
for label, condition in [('lookup-after-actuator', 't.inActive'),
                         ('lookup-after-slope', 't.slope != 0'),
                         ('lookup-after-invisibility', 't.invisibleBlock && !ctx.drawInvisibleWalls')]:
    controls.append((label, 'let blocked ← lightIsBlocked ctx tile',
        'let blocked ← match tile with\n    | some t => if ' + condition + ' then .ok false else lightIsBlocked ctx tile\n    | none => lightIsBlocked ctx tile'))
selected = os.environ.get('MASK_CONTROLS')
if selected:
    names = selected.split(',')
    controls = [c for c in controls if c[0] in names]
    if len(controls) != len(names):
        raise RuntimeError('Unknown selected control')

records = []
for name, old, new in controls:
    directory = out / name
    directory.mkdir()
    if old not in base_source:
        raise RuntimeError('Mutation does not bind: ' + name)
    mutant = directory / 'OriginalTileLightMask.lean'
    # The null change applies to the first null dereference only, preserving the second site.
    mutant.write_text(base_source.replace(old, new, 1))
    record = {'name':name, 'sourceSha256':sha(mutant), 'compiledAndLinked':False,
              'detected':False, 'classification':'not-run'}
    try:
        executable = builder.build(directory / 'build', driver=driver, source=mutant)
        record['compiledAndLinked'] = True
        record['executableSha256'] = sha(executable)
        with (directory / 'runtime.log').open('w') as log:
            result = subprocess.run([executable, corpus], stdout=log, stderr=subprocess.STDOUT)
        output = (directory / 'runtime.log').read_text()
        record.update(exitCode=result.returncode, firstOutputLines=output.splitlines()[:4])
        record['detected'] = result.returncode != 0 and 'MISMATCH' in output
        record['classification'] = 'detected' if record['detected'] else 'survived-or-unclassified-runtime-failure'
    except Exception as error:
        record.update(classification='build-failed', error=type(error).__name__)
    records.append(record)
    (out / 'results.json').write_text(json.dumps({'pinned':pinned, 'controls':records},indent=2)+'\n')
    print(name, record['classification'], flush=True)

unchanged = all(sha(Path(p)) == expected for p, expected in pinned.items())
summary = {'pinned':pinned, 'baselineInputsUnchanged':unchanged, 'controls':records,
           'total':len(records), 'detected':sum(r['detected'] for r in records),
           'buildFailed':sum(r['classification']=='build-failed' for r in records)}
(out / 'results.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps({k:summary[k] for k in ['total','detected','buildFailed','baselineInputsUnchanged']}))
if not unchanged or summary['detected'] != summary['total']:
    sys.exit(1)
