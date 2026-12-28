#!/usr/bin/env python3
"""Compare this workspace's capture of the snail slot (work/sn_replica.json, after its NPC.UpdateNPC each frame) with the
raw archive trace ../../../forest-desktop-integration/snail-native/snail.json ("after" = after the NPC stage), field by field.
usage: archive_check.py > ../archive-check.txt"""
import json, struct, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
A = json.load(open(os.path.join(HERE, "../../../forest-desktop-integration/snail-native/snail.json")))
F = json.load(open(os.path.join(HERE, "work/sn_replica.json")))["flat"]
def norm(f, v):
    if f == "frameCounter": return struct.unpack("<Q", struct.pack("<d", float(v)))[0]
    if isinstance(v, str):
        try: return int(v)
        except ValueError: return struct.unpack("<I", struct.pack("<f", float(v)))[0]
    return v
n = 0; bad = collections.defaultdict(list)
for k in sorted(A, key=int):
    for f, v in A[k]["after"].items():
        mine = F["f%s.R.b1.%s" % (k, {"frameY": "frame.Y"}.get(f, f))]
        n += 1
        if not (norm(f, mine) == v or (isinstance(v, bool) and bool(mine) == v)): bad[int(k)].append((f, v, mine))
print("archive frames %s..%s, fields per frame %d, values compared %d, different %d" % (min(A, key=int), max(A, key=int),
      len(A["3832"]["after"]), n, sum(len(b) for b in bad.values())))
for k in sorted(bad): print("frame %d (before the birth): %s" % (k, ", ".join("%s archive=%s here=%s" % b for b in bad[k][:6]) + (" …" if len(bad[k]) > 6 else "")))
born = [k for k in sorted(A, key=int) if A[k]["after"]["active"] and A[k]["after"]["type"] == 359]
print("from the birth (frame %s) on: %s" % (born[0], "identical" if not [k for k in bad if k >= int(born[0])] else "DIFFERENT"))
