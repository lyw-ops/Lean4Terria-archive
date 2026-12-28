"""Private immutable build of OriginalWorldGenTerrain (+ pinned OriginalWorldGenPlan) (core-only imports) and a driver.

Same freezing rules as Root's ../forest-desktop-integration/claude-api-controller/private_build.py
(physical source copies into OUT/src, LEAN_PATH = OUT/lib only, no Lake, pinned dependency hash
checked, drift re-check before the receipt), plus:
  * the link response file carries `-L <toolchain>/lib` like the released OriginalLightMap RSP
    (Root's helper omits it and its link fails with `ld: library 'gmp' not found`, build-r3);
  * `--engine FILE` compiles a mutated engine source (negative controls) instead of the formal one.

    python3 -I build.py OUT DRIVER.lean [--engine MUTANT.lean]   (--engine = mutated module source)
"""
from pathlib import Path
import hashlib, json, shlex, shutil, subprocess, sys

REPO = Path('~/Documents/ChatGPT/Lean4Terria')
TASK = (REPO / '.lake/original-world-gen-terrain').resolve()  # .lake became a symlink to .lake.nosync (2026-11-20)
PREFIX = Path('~/.elan/toolchains/leanprover--lean4---v4.35.0')
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

args = sys.argv[1:]
engine_src = None
if '--engine' in args:
    k = args.index('--engine'); engine_src = Path(args[k + 1]).resolve(); del args[k:k + 2]
out, driver = Path(args[0]).resolve(), Path(args[1]).resolve()
for p in (out, driver) + ((engine_src,) if engine_src else ()):
    if not p.is_relative_to(TASK):
        raise ValueError(f'outside task dir: {p}')
out.mkdir(exist_ok=False)
SRC, LIB, IR = out / 'src', out / 'lib', out / 'ir'
for d in (SRC, LIB, IR):
    d.mkdir()
PIN = ('Lean4Terria.OriginalWorldGenPlan', '53131eff22113c807cac43ace6d378ef6f7a10c6412c45ffe9b1c98bd9e43469')
units = [(PIN[0], REPO / 'Lean4Terria/OriginalWorldGenPlan.lean'), ('Lean4Terria.OriginalWorldGenTerrain', engine_src or REPO / 'Lean4Terria/OriginalWorldGenTerrain.lean'),
         (driver.stem, driver)]
if sha(units[0][1]) != PIN[1]:
    raise ValueError('pinned OriginalWorldGenPlan source changed')
frozen = []
for module, original in units:
    copy = SRC / (module.replace('.', '/') + '.lean')
    copy.parent.mkdir(parents=True, exist_ok=True)
    digest = sha(original)
    shutil.copyfile(original, copy)
    if sha(copy) != digest:
        raise ValueError('drift during copy: ' + module)
    for line in copy.read_text().splitlines():
        if line.startswith('import Lean4Terria.') and line.split()[1] not in (PIN[0], 'Lean4Terria.OriginalWorldGenTerrain'):
            raise ValueError('unreleased import ' + line)
    frozen.append({'module': module, 'original': str(original), 'source': str(copy), 'sourceSha256': digest})
env = {'PATH': '/usr/bin:/bin', 'HOME': str(out), 'TMPDIR': str(out), 'LEAN_PATH': str(LIB), 'LEAN_CC': '/usr/bin/clang'}
receipt = {'scope': 'private source/olean/C/object/link closure (compile receipt, not native correctness)',
           'mutantEngine': str(engine_src) if engine_src else None,
           'toolchain': {'leanVersion': subprocess.check_output([PREFIX / 'bin/lean', '--version'], text=True).strip(),
                         'leanSha256': sha(PREFIX / 'bin/lean'), 'leancSha256': sha(PREFIX / 'bin/leanc'),
                         'staticLibraries': {p.name: sha(p) for p in sorted((PREFIX / 'lib/lean').glob('*.a'))}},
           'units': frozen, 'commands': []}
objects = []
with (out / 'build.log').open('w') as log:
    def call(cmd):
        cmd = list(map(str, cmd)); receipt['commands'].append(cmd)
        log.write('$ ' + shlex.join(cmd) + '\n'); log.flush()
        if subprocess.run(cmd, cwd=out, env=env, stdout=log, stderr=subprocess.STDOUT).returncode:
            (out / 'failed-receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
            print(json.dumps({'success': False, 'log': str(out / 'build.log')})); sys.exit(1)
    for u in frozen:
        rel = u['module'].replace('.', '/')
        olean, ilean, c, o = LIB / (rel + '.olean'), LIB / (rel + '.ilean'), IR / (rel + '.c'), IR / (rel + '.o')
        olean.parent.mkdir(parents=True, exist_ok=True); c.parent.mkdir(parents=True, exist_ok=True)
        call([PREFIX / 'bin/lean', '--root=' + str(SRC), '-o', olean, '-i', ilean, '-c', c, u['source']])
        call([PREFIX / 'bin/leanc', '-O3', '-c', c, '-o', o, '-mmacosx-version-min=15.0'])
        u.update(oleanSha256=sha(olean), ileanSha256=sha(ilean), cSha256=sha(c), objectSha256=sha(o))
        objects.append(o)
    exe = out / 'replay'
    rsp = out / 'link.rsp'
    rsp.write_text('\n'.join(['-o', str(exe), *map(str, objects), '-L', str(PREFIX / 'lib'), '-mmacosx-version-min=15.0']) + '\n')
    call([PREFIX / 'bin/leanc', '@' + str(rsp)])
for u in frozen:
    if sha(u['source']) != u['sourceSha256'] or sha(u['original']) != u['sourceSha256']:
        raise RuntimeError('source drift before binding: ' + u['module'])
receipt.update(responseFile=str(rsp), responseFileSha256=sha(rsp), responseFileText=rsp.read_text(),
               executable=str(exe), executableSha256=sha(exe))
(out / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
print(json.dumps({'success': True, 'executable': str(exe), 'receipt': str(out / 'receipt.json'),
                  'moduleSha256': frozen[1]['sourceSha256']}))
