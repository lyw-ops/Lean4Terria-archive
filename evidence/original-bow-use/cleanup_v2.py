"""Task-end cleanup (LEAFKIT.md 6.5) for the OriginalBowUse v2 re-publication: delete rebuildable products that are not in
`lk gc`'s reach, writing deleted-manifest.json (path, bytes, private bytes, sha256) BEFORE anything is removed.

    python3 -I cleanup_v2.py            # writes the manifest, then deletes
    python3 -I cleanup_v2.py --dry-run

Scope (only what belongs to this leaf; OriginalPlayerArrows' builds/controls in original-bow-arrow-audio are untouched):
  A. executables and compile intermediates of the 29 BowUse controls (builds/ctl-r1-use-sound-*, builds/ctl-g1-OriginalBowUse-*)
     and of the superseded scratch builds a02 / r-bow in original-bow-arrow-audio. Receipts, link.rsp and build.log stay.
     Each control rebuilds from its stored mutant source in ~35 s (`lk rebuild-control`, verify does it on demand).
  B. host/ copies (duplicate Terraria host clones) of the six failed / diagnostic captures in original-bow-use
     (mono-arm64-{_zwa9c_f,q98ev9v4,_e2frnfv,zipuuni_,ookzaa16}, diag-arm64-okxe0vt6). native.json, capture.json,
     input-integrity.json, probe and logs stay.
  C. scratch the task itself created: leafkit/scratch/rebuild-control/original-bow-use.
The lk gc part (v1 builds, v1 mutant executables, compile intermediates of original-bow-use) is recorded in gc/GC-*.json.
"""
import hashlib, json, os, shutil, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAKE = HERE.parent
AUDIO = LAKE / 'original-bow-arrow-audio'
sys.path.insert(0, str(LAKE / 'leafkit'))
from kit.common import private_size  # noqa: E402

KEEP = {'receipt.json', 'build.log', 'link.rsp'}
DRY = '--dry-run' in sys.argv


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def files_of(root, keep_top=()):
    for d, ds, fs in os.walk(root):
        for f in fs:
            p = Path(d) / f
            if p.is_symlink():
                continue
            if Path(d) == root and f in keep_top:
                continue
            yield p


items = []   # (category, path)
builds = AUDIO / 'builds'
for b in sorted(builds.iterdir()):
    if b.name.startswith('ctl-r1-use-sound-') or b.name.startswith('ctl-g1-OriginalBowUse-') or b.name in ('a02', 'r-bow'):
        items += [('A-rebuildable-control-or-scratch-build', p) for p in files_of(b, KEEP)]
for n in ('mono-arm64-_zwa9c_f', 'mono-arm64-q98ev9v4', 'mono-arm64-_e2frnfv', 'mono-arm64-zipuuni_', 'mono-arm64-ookzaa16', 'diag-arm64-okxe0vt6'):
    h = HERE / n / 'host'
    if h.is_dir():
        items += [('B-duplicate-host-clone', p) for p in files_of(h)]
sc = LAKE / 'leafkit/scratch/rebuild-control/original-bow-use'
if sc.is_dir():
    items += [('C-task-scratch', p) for p in files_of(sc)]

st = os.statvfs(LAKE)
manifest = {'schema': 'deleted-manifest/1', 'task': 'OriginalBowUse v2 revision 2 re-publication', 'time': time.strftime('%Y-%m-%dT%H:%M:%S'),
            'lkGc': {'manifest': '.lake/original-bow-use/gc/GC-20261120-221941.json',
                     'note': 'v1 builds b01-b07, 46 v1 mutant executables and compile intermediates were packed into 20 verified archives and then removed; see that manifest for every member'},
            'members': []}
for cat, p in items:
    s = p.stat()
    manifest['members'].append({'category': cat, 'path': '.lake/' + str(p.relative_to(LAKE)), 'bytes': s.st_size,
                                'privateBytes': private_size(p), 'sha256': sha(p), 'mode': oct(s.st_mode & 0o777)})
manifest['files'] = len(items)
manifest['bytes'] = sum(m['bytes'] for m in manifest['members'])
manifest['privateBytes'] = sum(m['privateBytes'] or 0 for m in manifest['members'])
manifest['statvfsFreeBefore'] = st.f_bavail * st.f_frsize
out = HERE / 'deleted-manifest.json'
if DRY:
    print(len(items), 'files', manifest['bytes'], 'bytes', manifest['privateBytes'], 'private')
    sys.exit(0)
out.write_text(json.dumps(manifest, indent=1) + '\n')           # manifest first
for cat, p in items:
    p.unlink()
for cat, p in sorted(items, key=lambda x: -len(str(x[1]))):       # remove emptied directories only
    d = p.parent
    while d != LAKE and d.is_dir() and not any(d.iterdir()) and d.name not in ('builds',) and d.parent != HERE:
        d.rmdir(); d = d.parent
st = os.statvfs(LAKE)
manifest['statvfsFreeAfter'] = st.f_bavail * st.f_frsize
manifest['deleted'] = True
out.write_text(json.dumps(manifest, indent=1) + '\n')
print(len(items), 'files deleted', manifest['bytes'], 'bytes; private', manifest['privateBytes'])
