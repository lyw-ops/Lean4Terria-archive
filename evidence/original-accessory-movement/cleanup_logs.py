"""Task-end cleanup (LEAFKIT 6.5): lossless-compress the native.log of every legacy capture / micro-probe run of this leaf.
The logs are ~99.9 % repeated `Invariant Failed: WorldItem index desync` lines (stdout+stderr of the native run).
For every file: sha256 + size + APFS private bytes are recorded FIRST (cleanup-logs-manifest.json is written before any
delete), then `gzip -n -9` to native.log.gz, read back (sha256 must equal), only then the plain file is removed.
    python3 -I cleanup_logs.py"""
import glob, gzip, hashlib, json, os, subprocess, sys, time
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "leafkit"))
from kit.common import private_size  # noqa: E402

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

files = sorted(p for pat in ("traj-*/native.log", "micro-*/native.log", "feas-*/native.log") for p in glob.glob(os.path.join(HERE, pat)))
entries = []
for p in files:
    if os.path.exists(p + ".gz"):
        continue
    st = os.lstat(p)
    entries.append({"path": os.path.relpath(p, HERE), "bytes": st.st_size, "sha256": sha(p), "privateBytes": private_size(p),
                    "action": "gzip -n -9 -> native.log.gz (lossless), plain file removed after readback"})
man = os.path.join(HERE, "cleanup-logs-manifest.json")
json.dump({"schema": "leafkit-cleanup/1", "time": time.strftime("%Y-%m-%dT%H:%M:%S"), "entries": entries}, open(man, "w"), indent=1)
freed_before = os.statvfs(HERE).f_bavail * os.statvfs(HERE).f_frsize
for e in entries:
    p = os.path.join(HERE, e["path"]); gz = p + ".gz"; tmp = gz + ".tmp"
    with open(tmp, "wb") as f:
        subprocess.run(["/usr/bin/gzip", "-n", "-9", "-c", p], stdout=f, check=True)
    h = hashlib.sha256()
    with gzip.open(tmp, "rb") as g:
        for b in iter(lambda: g.read(1 << 20), b""):
            h.update(b)
    assert h.hexdigest() == e["sha256"], p
    os.replace(tmp, gz)
    assert os.stat(p).st_mtime_ns and sha(p) == e["sha256"]          # still unchanged right before the delete
    e["gzPath"] = e["path"] + ".gz"; e["gzBytes"] = os.stat(gz).st_size; e["gzSha256"] = sha(gz)
    os.remove(p)
    json.dump({"schema": "leafkit-cleanup/1", "time": time.strftime("%Y-%m-%dT%H:%M:%S"), "entries": entries}, open(man, "w"), indent=1)
after = os.statvfs(HERE).f_bavail * os.statvfs(HERE).f_frsize
res = {"files": len(entries), "plainBytes": sum(e["bytes"] for e in entries), "gzBytes": sum(e["gzBytes"] for e in entries),
       "privateBytesFreedLowerBound": sum((e["privateBytes"] or 0) for e in entries) - sum(e["gzBytes"] for e in entries),
       "statvfsFreeBefore": freed_before, "statvfsFreeAfter": after, "freedStatvfs": after - freed_before}
json.dump({"schema": "leafkit-cleanup/1", "time": time.strftime("%Y-%m-%dT%H:%M:%S"), "result": res, "entries": entries}, open(man, "w"), indent=1)
print(json.dumps(res))
