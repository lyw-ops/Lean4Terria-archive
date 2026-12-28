#!/usr/bin/env python3
"""work/*.json (cp_dump.py) -> ../cases/{items,recipes,textures}.txt, the vanilla side of replay/Catalog.lean.
  i T NAMEHEX FITS(11 x 0/1) LINES(hex,... the BySearch lines, numLines of them)
  r I CREATE STACK REQ_CORRUPTION_HEX REQ_CRIMSON_HEX FITS LINES
  x T PATH                  TextureAssets.Item[T]'s content path after the real AssetInitializer.LoadTextures
  tex NAME W H              (../../probe/work/tex_sizes.json: every Texture2D XNB header of the install)
usage: cp_tolean.py ../work ../cases"""
import sys, os, json, glob
h = lambda s: "-" if s is None or s == "" else s.encode("utf-8").hex()
work, out = sys.argv[1], sys.argv[2]
it, rc = {}, {}
for f in glob.glob(os.path.join(work, "items_*.json")): it.update(json.load(open(f)))
for f in glob.glob(os.path.join(work, "recipes_*.json")): rc.update(json.load(open(f)))
def lines(p):
    n = 0
    while n < 30 and it_or(p, "line%d.null" % n) is False: n += 1
    return [it_or(p, "line%d" % k) for k in range(n)]
src = {}
def it_or(p, k): return src[p + k]
L = []
src = it
t = 1
while ("i%d.name" % t) in it:
    p = "i%d." % t
    ls = lines(p)
    L.append("i %d %s %s %s" % (t, h(it[p + "name"]), "".join("1" if it[p + "fit%d" % k] else "0" for k in range(11)),
                               ",".join(h(x) if x != "" else "~" for x in ls) or "-"))
    t += 1
open(os.path.join(out, "items.txt"), "w").write("\n".join(L) + "\n")
src = rc
L = []
r = 0
while ("r%d.create.type" % r) in rc:
    p = "r%d." % r
    ls = lines(p)
    L.append("r %d %d %d %s %s %s %s" % (r, rc[p + "create.type"], rc[p + "create.stack"], h(rc[p + "reqtext.0"]),
             h(rc[p + "reqtext.1"]), "".join("1" if rc[p + "fit%d" % k] else "0" for k in range(11)),
             ",".join(h(x) if x != "" else "~" for x in ls) or "-"))
    r += 1
open(os.path.join(out, "recipes.txt"), "w").write("\n".join(L) + "\n")
sizes = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "probe", "work", "tex_sizes.json")))
open(os.path.join(out, "textures.txt"), "w").write("".join("tex %s %d %d\n" % (k, w, hh) for k, (w, hh) in sorted(sizes.items())))
an = json.load(open(os.path.join(work, "anim.json")))
open(os.path.join(out, "anim.txt"), "w").write("".join("a %d %s\n" % (x, ",".join(str(an["a%d.%d" % (k, x)]) for k in range(an["ticks"] + 1)))
                                                for x in an["live"]))
ta = json.load(open(os.path.join(work, "texalias.json")))
open(os.path.join(out, "texalias.txt"), "w").write("".join("x %s %s\n" % (k[3:], v) for k, v in sorted(ta.items(), key=lambda kv: int(kv[0][3:]))))
print(t - 1, "items,", r, "recipes,", len(sizes), "textures")
