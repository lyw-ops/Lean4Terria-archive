#!/usr/bin/env python3
"""cl_measure.py output -> cases/measure.txt: `t TEXTHEX MOUSETEXT_X MOUSETEXT_Y ITEMSTACK_X ITEMSTACK_Y WRAPPEDHEX` (f32 bits)
usage: cl_measure_tolean.py work/NAME.json OUT.txt"""
import sys, json
D = json.load(open(sys.argv[1])); hx = lambda s: s.encode("utf-8").hex() or "-"
open(sys.argv[2], "w").write("\n".join("t %s %d %d %d %d %s" % (hx(t), m[0][0], m[0][1], m[1][0], m[1][1], hx(w))
                                       for t, m, w in zip(D["texts"], D["measure"], D["wrapped"])) + "\n")
