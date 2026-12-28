"""Task-end cleanup of original-bow-arrow-audio (LEAFKIT 6.5): write deleted-manifest.json, then delete the old private_build.py compile
cache (cache/, content-addressed intermediates of the superseded private builder; nothing bound by RELEASE.json refers to it; the kit
builds with its own cache). Everything lk gc packed is in gc/GC-20261120-232827.json (referenced here, not repeated).
    python3 -I cleanup_arrows_v2.py
"""
import hashlib, json, os, shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'leafkit'))
from kit.gc import private_size
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''): h.update(b)
    return h.hexdigest()
d = HERE / 'cache'
files = {}
for dp, _, fs in os.walk(d):
    for f in fs:
        p = Path(dp) / f
        assert not p.is_symlink()
        files[str(p.relative_to(HERE))] = {'bytes': p.stat().st_size, 'sha256': sha(p), 'privateBytes': private_size(p)}
rel_text = (HERE / 'RELEASE.json').read_text()
assert 'cache/' not in rel_text
vfs = os.statvfs(HERE); free0 = vfs.f_bavail * vfs.f_frsize
man = {'schema': 'leaf-deleted-manifest/1', 'leaf': '.lake/original-bow-arrow-audio', 'task': 'PlayerArrows v2 rev 2 republication',
       'gcManifest': '.lake/original-bow-arrow-audio/gc/GC-20261120-232827.json',
       'gcNote': '7515 files (31 control executables, 3 other Lean executables, 7481 build intermediates) packed in 14 verified chunks and then deleted by lk gc; restorable with lk restore',
       'deleted': [{'what': 'old private_build.py compile cache', 'dir': 'cache', 'files': files,
                    'totalBytes': sum(v['bytes'] for v in files.values()), 'totalPrivateBytes': sum(v['privateBytes'] for v in files.values())}],
       'smallScratch': 'lk rebuild-control scratch of 3 probe rebuilds (clamp-vy-symmetric, oldest-takes-last-tie, slime-dust-floor), about 8 MB, under .lake/leafkit/scratch/rebuild-control/original-bow-arrow-audio; removed before this manifest was written (not itemised)'}
(HERE / 'deleted-manifest.json').write_text(json.dumps(man, indent=1) + '\n')
assert (HERE / 'deleted-manifest.json').stat().st_size > 0
shutil.rmtree(d)
vfs = os.statvfs(HERE)
man['freedBytesStatvfs'] = vfs.f_bavail * vfs.f_frsize - free0
(HERE / 'deleted-manifest.json').write_text(json.dumps(man, indent=1) + '\n')
print(len(files), 'files', man['deleted'][0]['totalBytes'], 'bytes', man['deleted'][0]['totalPrivateBytes'], 'private', man['freedBytesStatvfs'], 'statvfs')
