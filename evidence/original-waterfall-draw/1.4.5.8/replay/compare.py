#!/usr/bin/env python3
"""Compare replay output (DIR/<scene>.txt) with exp/<scene>.txt line by line.
Element kinds: pre, src, dist, stop, batch, spr, light, amb, clock.  A scene passes when every line is equal.
usage: compare.py [DIR] [--quiet]   (default DIR got)"""
import os, sys, glob, collections
HERE = os.path.dirname(os.path.abspath(__file__))
args = [a for a in sys.argv[1:] if not a.startswith("--")]
d = os.path.join(HERE, args[0] if args else "got")
quiet = "--quiet" in sys.argv
tot, ok = collections.Counter(), collections.Counter()
bad_scenes = []
for p in sorted(glob.glob(os.path.join(HERE, "exp", "*.txt"))):
    n = os.path.basename(p)[:-4]
    exp = open(p).read().split("\n")[:-1]
    gp = os.path.join(d, n + ".txt")
    got = open(gp).read().split("\n")[:-1] if os.path.exists(gp) else []
    shown, good = 0, True
    for i in range(max(len(exp), len(got))):
        e = exp[i] if i < len(exp) else None
        g = got[i] if i < len(got) else None
        k = (e or g).split(" ")[0]
        if e is not None: tot[k] += 1
        if e is not None and e == g: ok[k] += 1
        else:
            good = False
            if not quiet and shown < 4:
                print("  %s line %d\n    exp %s\n    got %s" % (n, i, e, g)); shown += 1
    s_tot = sum(1 for _ in exp)
    if not good: bad_scenes.append(n)
    print("%-18s %s" % (n, "OK" if good else "DIFF"))
kinds = ["pre", "src", "dist", "stop", "batch", "spr", "light", "amb", "clock"]
print("TOTAL " + "  ".join("%s %d/%d" % (k, ok[k], tot[k]) for k in kinds if tot[k]))
print("ALL %d/%d elements, %d/%d scenes" % (sum(ok.values()), sum(tot.values()), len(glob.glob(os.path.join(HERE, 'exp', '*.txt'))) - len(bad_scenes),
                                            len(glob.glob(os.path.join(HERE, 'exp', '*.txt')))))
sys.exit(1 if bad_scenes else 0)
