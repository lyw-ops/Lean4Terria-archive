"""Build the application and freeze exactly what was linked.

usage (from the repository root):  python3 .lake/forest-desktop-integration/pickup-dust-client/bound-build.py NAME

NAME/ is created next to this script. Steps:
  1. hash every source (Lean4Terria/**/*.lean, native/*.[ch], Main.lean, lakefile.lean, lean-toolchain);
  2. `bash scripts/build-macos.sh` (the only build command; LEAN_CC is whatever that script sets);
  3. hash the sources again: any difference is `sourceDriftDuringBuild` and nothing is frozen;
  4. copy every project file of the link line (.lake/build/ir/**.c.o.export, .lake/build/native/*.o, the
     raylib archive) and, for every linked Lean module, its .c, .olean, .ilean and setup JSON into
     NAME/frozen/ under the same relative path below .lake/. Each file is hashed before the copy, the copy
     is hashed, and the original is hashed again; all three must agree;
  5. setup JSONs and the response file are rewritten to point at the frozen copies only; no frozen
     response file or setup JSON may still name the live .lake/build;
  6. the compiled sources are copied to NAME/source/ and the tested executable to NAME/lean4terria-tested;
  7. the frozen response file is linked once more (NAME/frozen-link-check) to show it is self-contained.
receipt.json binds module -> source hash (unchanged across the build) -> object / olean / setup hashes.
`originalArtifactSha256` (= `frozenFiles`) holds the hash of each live artifact as copied;
`rewrittenFrozenSha256` holds the hash of each file that was rewritten after the copy (the setup JSONs and
app.rsp), which is the file a replay really uses. After all files are frozen every original and every copy
is hashed once more (`postFreezeVerification`).
A later replay must use NAME/frozen only and report workspace drift separately (build-replay.sh).
Nothing is deleted; an existing NAME is refused.
"""
from pathlib import Path
import hashlib, json, os, shlex, shutil, subprocess, sys

root = Path.cwd()
task = root / '.lake/forest-desktop-integration/pickup-dust-client'
assert Path(__file__).resolve().parent == task, 'run from the repository root'
out = task / sys.argv[1]
out.mkdir(exist_ok=False)
frozen = out / 'frozen'
live = root / '.lake'
ALIASES = ['~/Documents/ChatGPT/Lean4Terria']


def sha(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def sources():
    files = list((root / 'Lean4Terria').rglob('*.lean')) + list((root / 'native').glob('*.[ch]'))
    files += [root / 'Main.lean', root / 'lakefile.lean', root / 'lean-toolchain', root / 'scripts/build-macos.sh']
    return {str(p.relative_to(root)): sha(p) for p in sorted(files)}


before = sources()
(out / 'before.json').write_text(json.dumps(before, indent=2) + '\n')
with (out / 'app.log').open('w') as log:
    build = subprocess.run(['bash', 'scripts/build-macos.sh'], stdout=log, stderr=subprocess.STDOUT)
after = sources()
(out / 'after.json').write_text(json.dumps(after, indent=2) + '\n')
changed = sorted(n for n in set(before) | set(after) if before.get(n) != after.get(n))
# Only a change of something that was compiled, linked or imported invalidates the build. A file that is
# not part of the link closure (another session's unlinked work in progress) is reported separately.
linked = set()
if build.returncode == 0:
    for arg in shlex.split((live / 'build/bin/lean4terria.rsp').read_text()):
        prefix_ir = str(live / 'build/ir') + '/'
        if arg.startswith(prefix_ir) and arg.endswith('.c.o.export'):
            linked.add(arg[len(prefix_ir):-len('.c.o.export')] + '.lean')
linked |= {n for n in set(before) | set(after) if not n.startswith('Lean4Terria/')}      # native, Main, lakefile, toolchain, build script
drift = [n for n in changed if n in linked or build.returncode != 0]
unlinked = [n for n in changed if n not in drift]
receipt = {'exitCode': build.returncode, 'sourceDriftDuringBuild': drift,
           'unlinkedWorkspaceChangesDuringBuild': unlinked, 'frozen': False}


def freeze(path, table):
    """Copy one live file below .lake/ to the same relative path in frozen/; bind its hash."""
    path = Path(path)
    rel = path.relative_to(live)
    dest = frozen / rel
    if str(rel) in table:
        return dest
    first = sha(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(path, dest)
    copied, again = sha(dest), sha(path)
    assert first == copied == again, ('file changed while it was frozen', str(path))
    table[str(rel)] = first
    return dest


if build.returncode == 0 and not drift:
    live_rsp = (live / 'build/bin/lean4terria.rsp').read_text()
    (out / 'app.rsp').write_text(live_rsp)
    files, modules, external, args = {}, {}, {}, []
    for arg in shlex.split(live_rsp):
        if arg.startswith(str(live) + '/'):
            dest = freeze(arg, files)
            args.append(str(dest))
            rel = Path(arg).relative_to(live)
            if str(rel).startswith('build/ir/') and str(rel).endswith('.c.o.export'):
                stem = str(rel)[len('build/ir/'):-len('.c.o.export')]
                source = stem + '.lean'
                assert (root / source).is_file(), source
                entry = {'source': source, 'sourceSha256': after[source], 'object': files[str(rel)]}
                for kind, item in (('c', f'build/ir/{stem}.c'), ('olean', f'build/lib/lean/{stem}.olean'),
                                   ('ilean', f'build/lib/lean/{stem}.ilean'), ('setup', f'build/ir/{stem}.setup.json')):
                    if (live / item).is_file():
                        freeze(live / item, files)
                        entry[kind] = files[item]
                assert 'olean' in entry, ('no olean for a linked module', stem)
                modules[stem.replace('/', '.')] = entry
        else:
            args.append(arg)
            if arg.startswith('/') and Path(arg).is_file():
                external[arg] = sha(arg)
    # rewrite the setup JSONs: every import artifact must be a frozen file
    prefix = str(live / 'build') + '/'
    rewritten = {}
    for item in [k for k in files if k.endswith('.setup.json')]:
        text = (frozen / item).read_text().replace(prefix, str(frozen / 'build') + '/')
        # (A2, 2026-11-20) lake may still write the workspace's former path, an alias of this repository
        # (g02-frozen-build kept 237 such setups, so its imports resolved to the LIVE oleans): rewrite it too
        for alias in ALIASES:
            text = text.replace(alias + '/.lake/build/', str(frozen / 'build') + '/')
        assert prefix not in text, item
        for arts in json.loads(text)['importArts'].values():
            for group in arts:
                for art in group:
                    assert Path(art).is_file(), ('setup names an artifact that was not frozen', item, art)
                    assert not any(art.startswith(a + '/.lake/') for a in ALIASES + [str(root)]) or art.startswith(str(frozen) + '/'), ('setup names a live artifact', item, art)
        (frozen / item).write_text(text)
        # files[item] stays the hash of the original artifact; the file really used is the rewritten one
        rewritten[item] = sha(frozen / item)
    frozen_rsp = '\n'.join(shlex.quote(a) for a in args) + '\n'
    assert all(a.startswith(str(frozen) + '/') for a in args if a.startswith(str(live) + '/')), 'a link input still points at the live .lake'
    (frozen / 'app.rsp').write_text(frozen_rsp)
    rewritten['app.rsp'] = sha(frozen / 'app.rsp')
    # After the whole batch: every original and every copy once more, so that a file replaced while
    # other files were being copied cannot go unnoticed.
    mismatches = []
    for rel, digest in files.items():
        if sha(live / rel) != digest:
            mismatches.append({'file': rel, 'which': 'original changed after it was frozen'})
        if sha(frozen / rel) != rewritten.get(rel, digest):
            mismatches.append({'file': rel, 'which': 'frozen copy'})
    native = [n for n in after if n.startswith('native/')] + ['Main.lean', 'lakefile.lean', 'lean-toolchain', 'scripts/build-macos.sh']
    bound_sources = sorted({m['source'] for m in modules.values()} | set(native))
    for name in bound_sources:
        dest = out / 'source' / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / name, dest)
        assert sha(dest) == after[name], name
    tested = out / 'lean4terria-tested'
    shutil.copyfile(live / 'build/bin/lean4terria', tested)
    tested.chmod(0o700)
    env = dict(os.environ, LEAN_CC='/usr/bin/clang')
    with (out / 'frozen-link-check.log').open('w') as log:
        link = subprocess.run(['leanc', '-o', str(out / 'frozen-link-check'), '@' + str(frozen / 'app.rsp'),
                               '-mmacosx-version-min=15.0'], cwd=root, env=env, stdout=log, stderr=subprocess.STDOUT)
    toolchain = subprocess.run(['lean', '--version'], cwd=root, capture_output=True, text=True).stdout.strip()
    receipt.update(frozen=link.returncode == 0 and not mismatches, modules=modules, frozenFiles=files,
                   originalArtifactSha256=files, rewrittenFrozenSha256=rewritten,
                   postFreezeVerification={'originalsRehashed': len(files), 'copiesRehashed': len(files), 'mismatches': mismatches},
                   externalLinkInputs=external,
                   bindings={n: after[n] for n in bound_sources}, executableSha256=sha(tested),
                   frozenLinkCheck={'exitCode': link.returncode,
                                    'sha256': sha(out / 'frozen-link-check') if link.returncode == 0 else None},
                   toolchain=toolchain, frozenRoot=str(frozen),
                   scope='the linked objects, oleans and setup files copied here; later workspace edits are drift, not part of this closure')
(out / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
print(json.dumps({k: (len(v) if isinstance(v, dict) else v) for k, v in receipt.items()}), flush=True)
raise SystemExit(0 if receipt['frozen'] else 1)
