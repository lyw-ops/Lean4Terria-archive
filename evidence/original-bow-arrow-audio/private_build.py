"""Private build of OriginalBowUse / OriginalPlayerArrows (--target) + a driver, without the shared Lake.

Usage: python3 -I private_build.py NEW_BUILD_DIR_NAME DRIVER.lean [--module-source PATH]

Modelled on .lake/forest-desktop-integration/claude-api-controller/private_build.py: every project module in the
import closure is copied (hash-checked before and after) into BUILD/src and compiled by the pinned toolchain
into BUILD/lib (olean) and BUILD/ir (C + object); the driver is linked into BUILD/replay. Unlike that script,
non-released dependencies are allowed but every one is recorded with its sha256 in BUILD/receipt.json.
`--module-source` substitutes a different file for Lean4Terria/OriginalRainNpcs.lean (negative controls).
A cache (cache/) keyed by the source hash and the hashes of the imported oleans avoids recompiling unchanged units;
cached artefacts are copied (not linked) and re-hashed.
"""
from pathlib import Path
import hashlib, json, os, shlex, shutil, subprocess, sys

def clone(a, b):
    subprocess.run(['/bin/cp', '-c', '-p', str(a), str(b)], check=True)  # APFS clone (Root disk rule)


REPO = Path('~/Documents/ChatGPT/Lean4Terria')
PREFIX = Path('~/.elan/toolchains/leanprover--lean4---v4.35.0')
TASK = REPO / '.lake.nosync' / 'original-bow-arrow-audio'  # real path (Root: .lake symlink may move)
assert TASK.is_dir()
TARGET = 'Lean4Terria.OriginalBowUse'
args = sys.argv[1:]
if '--target' in args:
    i = args.index('--target'); TARGET = args[i + 1]; del args[i:i + 2]
substitute = None
if '--module-source' in args:
    i = args.index('--module-source'); substitute = Path(args[i + 1]).resolve(); del args[i:i + 2]
name, driver_arg = args
OUT = (TASK / 'builds' / name).resolve()
if not OUT.is_relative_to(TASK): raise ValueError('build output outside task dir')
OUT.mkdir(parents=True, exist_ok=False)
CACHE = TASK / 'cache'; CACHE.mkdir(exist_ok=True)
SRC, LIB, IR = [OUT / n for n in ['src', 'lib', 'ir']]
for p in [SRC, LIB, IR]: p.mkdir()
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
sources, ordered, visiting = {}, [], set()

def imports(path):
    out = []
    for line in Path(path).read_text().splitlines():
        if line.startswith('import '):
            out += line.split('--')[0].split()[1:]
    return out

def freeze(module, original=None):
    if not module.startswith('Lean4Terria') or module in sources: return
    if module in visiting: raise ValueError('import cycle ' + module)
    visiting.add(module)
    if original is None:
        original = substitute if (module == TARGET and substitute) else REPO / (module.replace('.', '/') + '.lean')
    digest = sha(original)
    copy = SRC / (module.replace('.', '/') + '.lean')
    copy.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(original, copy)
    if sha(copy) != digest: raise ValueError('source drift during copy ' + module)
    for d in imports(copy): freeze(d)
    visiting.remove(module)
    sources[module] = {'module': module, 'original': str(original), 'source': str(copy), 'sourceSha256': digest}
    ordered.append(module)

driver = Path(driver_arg).resolve()
if not driver.is_relative_to(TASK): raise ValueError('driver outside task dir')
for d in imports(driver): freeze(d)
dcopy = SRC / driver.name
shutil.copyfile(driver, dcopy)
sources[driver.stem] = {'module': driver.stem, 'original': str(driver), 'source': str(dcopy), 'sourceSha256': sha(dcopy)}
ordered.append(driver.stem)

env = {'PATH': str(PREFIX / 'bin') + ':/usr/bin:/bin', 'HOME': os.environ.get('HOME', ''),
       'TMPDIR': os.environ.get('TMPDIR', '/tmp'), 'LEAN_PATH': str(LIB), 'LEAN_CC': '/usr/bin/clang'}
receipt = {'target': TARGET, 'scope': 'private source/olean/C/object/executable closure; correctness is the replay',
           'substitutedModuleSource': str(substitute) if substitute else None,
           'toolchain': {'lean': str(PREFIX / 'bin/lean'), 'leanSha256': sha(PREFIX / 'bin/lean'),
                         'leancSha256': sha(PREFIX / 'bin/leanc')},
           'units': [], 'commands': []}
objects = []
with (OUT / 'build.log').open('w') as log:
    def call(cmd, link=False):
        cmd = list(map(str, cmd)); receipt['commands'].append(cmd)
        log.write('$ ' + shlex.join(cmd) + '\n'); log.flush()
        r = subprocess.run(cmd, cwd=OUT, env={k: v for k, v in env.items() if not (link and k == 'LEAN_CC')}, stdout=log, stderr=subprocess.STDOUT)
        if r.returncode:
            (OUT / 'failed-receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
            raise SystemExit('private build failed; see ' + str(OUT / 'build.log'))
    for module in ordered:
        u = sources[module]; rel = module.replace('.', '/')
        olean, ilean = LIB / (rel + '.olean'), LIB / (rel + '.ilean')
        c, obj = IR / (rel + '.c'), IR / (rel + '.o')
        olean.parent.mkdir(parents=True, exist_ok=True); c.parent.mkdir(parents=True, exist_ok=True)
        deps = sorted(d for d in imports(u['source']) if d in sources)
        keytext = u['sourceSha256'] + ''.join(d + sources[d]['oleanSha256'] for d in deps) + receipt['toolchain']['leanSha256']
        key = hashlib.sha256(keytext.encode()).hexdigest()
        cached = CACHE / key
        if (cached / 'done').exists():
            for src, dst in [('olean', olean), ('ilean', ilean), ('c', c), ('o', obj)]:
                clone(cached / src, dst)
            u['cache'] = key
        else:
            call([PREFIX / 'bin/lean', '--root=' + str(SRC), '-o', olean, '-i', ilean, '-c', c, u['source']])
            call([PREFIX / 'bin/leanc', '-O3', '-c', c, '-o', obj, '-mmacosx-version-min=15.0'])
            cached.mkdir(exist_ok=True)
            for src, dst in [('olean', olean), ('ilean', ilean), ('c', c), ('o', obj)]:
                clone(dst, cached / src)
            (cached / 'done').write_text(module + '\n')
        u.update(oleanSha256=sha(olean), ileanSha256=sha(ilean), cSha256=sha(c), objectSha256=sha(obj))
        receipt['units'].append(u); objects.append(obj)
    exe = OUT / 'replay'
    rsp = OUT / 'link.rsp'; rsp.write_text('\n'.join(shlex.quote(str(x)) for x in objects) + '\n')
    call([PREFIX / 'bin/leanc', '-o', exe, '@' + str(rsp), '-mmacosx-version-min=15.0'], link=True)  # bundled clang + toolchain libgmp
    receipt.update(responseFile=str(rsp), responseFileSha256=sha(rsp), executable=str(exe), executableSha256=sha(exe))
for m, u in sources.items():
    if sha(u['source']) != u['sourceSha256'] or sha(u['original']) != u['sourceSha256']:
        raise SystemExit('source drift before final binding: ' + m)
(OUT / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
print(json.dumps({'units': len(ordered), 'executable': str(exe), 'receipt': str(OUT / 'receipt.json')}))
