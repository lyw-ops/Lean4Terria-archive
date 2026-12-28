"""Task-end cleanup for .lake/original-cavern-enemies (LEAFKIT 6.5): write deleted-manifest.json (path, size, sha256, rule),
then delete rebuildable products. Only regular files below this leaf; never touches corpora, source/, native.json,
input-integrity.json, RELEASE/INTERFACE/REPORT, logs, receipts, link.rsp, mutant sources.   python3 -I cleanup.py [--apply]"""
import hashlib, json, os, shutil, subprocess, sys, time
from pathlib import Path
LEAF = Path(__file__).resolve().parent.parent
KEEP_NAMES = {"receipt.json", "link.rsp", "build.log", "failed-receipt.json"}
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()
def plan():
    out = []   # (path, rule)
    for d in ("build-g1", "build-g2", "build-g3", "build-r2", "build-release"):
        for p in sorted((LEAF / d).rglob("*")):
            if p.is_file() and p.name not in KEEP_NAMES and not p.name.endswith(".log"): out.append((p, "old-builder product (exe, ir, lib, src); rebuild: build.py + frozen-src"))
    for p in sorted((LEAF / "controls").glob("*/*/build/**/*")):
        if p.is_file() and p.name not in KEEP_NAMES and not p.name.endswith(".log"): out.append((p, "legacy negative-control build product; rebuild: negatives.py / lk rebuild-control"))
    for d in sorted(LEAF.glob("capture-*")):
        if d.name in ("capture-_rchq0cy", "capture-yiwg5kpy"):
            for p in sorted(d.rglob("*")):
                if p.is_file(): out.append((p, "trial focus capture while tuning geometry (12 / 16 cases), superseded by capture-gtegmpz8"))
            continue
        for p in sorted(d.iterdir()):
            if p.is_file() and (p.suffix in (".dll", ".exe") or p.name.endswith(".runtimeconfig.json")):
                out.append((p, "duplicate host copy (byte copy of the install file, hash in input-integrity.json / manifest); compiled probe dll rebuildable from source/"))
    return out
def main():
    items = plan(); t0 = time.time()
    rows = []
    for p, rule in items:
        st = p.lstat()
        rows.append({"path": str(p.relative_to(LEAF.parent.parent)), "bytes": st.st_size, "sha256": sha(p), "rule": rule, "nlink": st.st_nlink})
    man = {"schema": "leafkit-cleanup/1", "leaf": ".lake/original-cavern-enemies", "time": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "files": len(rows), "apparentBytes": sum(r["bytes"] for r in rows), "note": "apparentBytes counts APFS clones in full; the real release is the df change (see DATA-ASSESSMENT.md)", "items": rows}
    (LEAF / "deleted-manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    print("manifest", len(rows), "files", man["apparentBytes"] / 1e6, "MB")
    if "--apply" not in sys.argv: return
    for r in rows:
        p = LEAF.parent.parent / r["path"]; os.unlink(p)
    for d in sorted({LEAF.parent.parent / r["path"] for r in rows}, key=lambda x: -len(str(x))):
        q = d.parent
        while q != LEAF and q.is_dir() and not any(q.iterdir()): q.rmdir(); q = q.parent
    print("deleted", len(rows))
main()
