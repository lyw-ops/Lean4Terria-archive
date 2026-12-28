"""Root-approved (2026-11-20) 6.5 cleanup of the legacy negatives-run1/2/2b: delete variant executables, build dirs
(ir/lib/src) and build-products.tar.zst; keep mutant sources/patches, results, logs, receipts, link.rsp, manifests.
Manifest (path, bytes, sha256, privateBytes) is written BEFORE any delete.   python3 -I cleanup_legacy_negatives.py"""
import hashlib, json, os, sys, time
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
cand = []
for run in ("negatives-run1", "negatives-run2", "negatives-run2b"):
    for r, ds, fs in os.walk(os.path.join(HERE, run)):
        rel = os.path.relpath(r, HERE).split(os.sep)
        for f in fs:
            p = os.path.join(r, f); st = os.lstat(p)
            in_build_tree = "build" in rel and any(x in rel for x in ("ir", "lib", "src"))
            is_exe = "build" in rel and rel[-1] == "build" and (st.st_mode & 0o111) and not f.endswith((".json", ".log", ".rsp", ".lean", ".txt"))
            if f.endswith(".tar.zst") or in_build_tree or is_exe:
                cand.append(p)
entries = []
for p in sorted(cand):
    st = os.lstat(p)
    entries.append({"path": os.path.relpath(p, HERE), "bytes": st.st_size, "sha256": sha(p), "privateBytes": private_size(p)})
man = os.path.join(HERE, "deleted-manifest-legacy-negatives.json")
free0 = os.statvfs(HERE).f_bavail * os.statvfs(HERE).f_frsize
json.dump({"schema": "leafkit-deleted/1", "time": time.strftime("%Y-%m-%dT%H:%M:%S"), "approvedBy": "Root session-redacted message 2026-11-20",
           "kept": "mutant sources, results, logs, receipt.json, link.rsp, build-products.manifest.json (member list of every deleted tar.zst)", "entries": entries}, open(man, "w"), indent=1)
for e in entries:
    os.remove(os.path.join(HERE, e["path"]))
for run in ("negatives-run1", "negatives-run2", "negatives-run2b"):
    for r, ds, fs in os.walk(os.path.join(HERE, run), topdown=False):
        if not os.listdir(r):
            os.rmdir(r)
free1 = os.statvfs(HERE).f_bavail * os.statvfs(HERE).f_frsize
res = {"files": len(entries), "bytes": sum(e["bytes"] for e in entries), "privateBytesFreedLowerBound": sum(e["privateBytes"] or 0 for e in entries),
       "statvfsFreeBefore": free0, "statvfsFreeAfter": free1, "freedStatvfs": free1 - free0}
d = json.load(open(man)); d["result"] = res; json.dump(d, open(man, "w"), indent=1)
print(json.dumps(res))
