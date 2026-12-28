"""APFS-clone dedupe of byte-identical native.json corpora in this leaf (content and sha256 unchanged).
For each sha256 group: keeper = first path (sorted, captures/*-arm64 preferred); every other file is replaced by `cp -c keeper f.tmp`, sha256 of the tmp checked, then atomic mv.
Writes dedupe-manifest.json (path, bytes, sha256, cloneOf). Usage: python3 -I dedupe_corpora.py [--apply]"""
import glob, hashlib, json, os, subprocess, sys, collections
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""): h.update(b)
    return h.hexdigest()
files = sorted(glob.glob("capture-*/native.json") + glob.glob("captures/*/native.json"), key=lambda p: (0 if "-arm64-" in p else 1, p))
groups = collections.defaultdict(list)
for p in files: groups[sha(p)].append(p)
plan = [(h, v[0], v[1:]) for h, v in groups.items() if len(v) > 1]
tot = sum(os.path.getsize(k) * len(rest) for _, k, rest in plan)
print(f"{len(plan)} duplicate groups, {tot/1e9:.2f} GB in duplicates")
if "--apply" not in sys.argv:
    for h, k, rest in plan: print(h[:12], k, "<-", rest)
    sys.exit(0)
man = []
for h, keeper, rest in plan:
    for p in rest:
        tmp = p + ".dedupe.tmp"
        subprocess.run(["cp", "-c", keeper, tmp], check=True)
        assert sha(tmp) == h and os.path.getsize(tmp) == os.path.getsize(keeper), p
        os.replace(tmp, p)
        assert sha(p) == h
        man.append({"path": p, "bytes": os.path.getsize(p), "sha256": h, "cloneOf": keeper})
json.dump({"method": "cp -c (APFS clone) of the byte-identical keeper, sha256 verified before atomic replace", "files": man}, open("dedupe-manifest.json", "w"), indent=1)
print("replaced", len(man))
