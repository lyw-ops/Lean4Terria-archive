#!/usr/bin/env python3
"""Independent cross-check: vanilla WorldFile.LoadChests result (Main.chest[] read back from the running game after a
normal world load) vs the stdlib decoder chestcodec.py, for every chest of a .wld.
usage: crosscheck.py <world.wld>   (the file is copied to work/xcheck.wld first; only the copy is opened)"""
import sys, os, json, shutil, hashlib
from craftlib import *
import chestcodec
src = os.path.abspath(sys.argv[1]); dst = os.path.join(HERE, "work", "xcheck.wld")
shutil.copyfile(src, dst); os.chmod(dst, 0o644)
j, _ = chestcodec.decode_file(src)
s = CStream(); host_base(s, dst)
s.gets("ver", "Terraria.IO.WorldFile", "_versionNumber", "i32")
for c in j["chests"]:
    i = c["file_index"]
    for f, kind in (("x", "i32"), ("y", "i32"), ("maxItems", "i32"), ("name", "str")):
        chest_reg(s, i); regf(s, f); s.callm2("c%d.%s" % (i, f), "reg", "ToString", [], ret="str")
    for k in range(c["maxItems"]):
        for f in ("type", "stack", "prefix"):
            chest_item_reg(s, i, k); regf(s, f); s.callm2("c%d.%d.%s" % (i, k, f), "reg", "ToString", [], ret="str")
res, _ = run_named("crosscheck", s); r = {t: v for t, v in res}
mism = []
for c in j["chests"]:
    i = c["file_index"]; g = lambda key: r[key]["ret"]
    v = dict(x=int(g("c%d.x" % i)), y=int(g("c%d.y" % i)), maxItems=int(g("c%d.maxItems" % i)), name=g("c%d.name" % i))
    items = []
    for k in range(v["maxItems"]):
        t, st, pre = (int(g("c%d.%d.%s" % (i, k, f))) for f in ("type", "stack", "prefix"))
        if st != 0 or t != 0: items.append(dict(slot=k, stack=st, type=t, prefix=pre))
    ref = dict(x=c["x"], y=c["y"], maxItems=c["maxItems"], name=c["name"], items=c["items"])
    if dict(v, items=items) != ref: mism.append((i, ref, dict(v, items=items)))
out = dict(file=src, sha256=hashlib.sha256(open(src, "rb").read()).hexdigest(), version=r["ver"], chests=j["count"],
           slots_compared=sum(c["maxItems"] for c in j["chests"]), mismatches=mism)
json.dump(out, open(os.path.join(HERE, "work", "crosscheck_%s.json" % os.path.basename(src).replace(".", "_")), "w"), indent=1, ensure_ascii=False)
print("%s: version %d, %d chests, %d slots, mismatches %d" % (os.path.basename(src), r["ver"], j["count"], out["slots_compared"], len(mism)))
for m in mism[:3]: print(m)
sys.exit(1 if mism else 0)
