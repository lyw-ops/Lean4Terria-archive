#!/usr/bin/env python3
"""Executed-IL coverage of the watched NPC's UpdateNPC over every frame of a critter capture (through critter_interp.py):
for each method, the IL that ran with hit counts, and T/F counts for conditional branches.
usage: critter_coverage.py work/NAME.json [FIRST [LAST]]   -> ../il-coverage/<method>.txt"""
import sys, os
from collections import defaultdict, Counter
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("COVERAGE_OUT", os.path.join(os.path.dirname(HERE), "il-coverage")); os.makedirs(OUT, exist_ok=True)
src = open(os.path.join(HERE, "critter_interp.py")).read()
assert src.endswith("\nmain()\n")
g = {"__name__": "critter_interp", "__file__": os.path.join(HERE, "critter_interp.py")}
exec(compile(src[:-len("main()\n")], "critter_interp.py", "exec"), g)
hits = defaultdict(Counter); taken = defaultdict(Counter); state = {"it": None, "n": 0}
orig = g["run_frame"]
def run_frame(it, F, k, watch, u0, c0, u1, show):
    it.exec_log = []
    r = orig(it, F, k, watch, u0, c0, u1, False)
    log = it.exec_log; it.exec_log = None; state["it"] = it; state["n"] += 1
    for j, (dep, name, o, op, v, kind, nd) in enumerate(log):
        hits[name][o] += 1
        if kind == "br" and op not in ("br", "br.s", "leave", "leave.s", "switch"):
            nxt = log[j + 1] if j + 1 < len(log) else None
            if nxt and nxt[1] == name and nxt[0] == dep: taken[name][(o, nxt[2] == v)] += 1
    return r
g["run_frame"] = run_frame
g["main"]()
it = state["it"]
for name, c in sorted(hits.items()):
    L = ["# %s: executed instructions over %d frames of %s; [hits], conditional branches T=taken F=fell through" % (name, state["n"], os.path.basename(sys.argv[1]))]
    for r, _ in it.methods[name]:
        ins = it.body(r)[0]
        if not any(o in c for o, *_ in ins): continue
        for o, op, v, kind in ins:
            if o not in c: continue
            tok = it.asm.token(v) if kind == "tok" else ("IL_%04x" % v if kind == "br" else ("" if v is None else v))
            extra = "   T=%d F=%d" % (taken[name][(o, True)], taken[name][(o, False)]) if kind == "br" and op not in ("br", "br.s", "leave", "leave.s", "switch") else ""
            L.append("IL_%04x %-10s %s   [%d]%s" % (o, op, tok, c[o], extra))
    fn = name.replace("::", ".").replace("/", "_")
    open(os.path.join(OUT, fn + ".txt"), "w").write("\n".join(L) + "\n")
    print("%-60s %6d instructions" % (fn, len(L) - 1))
