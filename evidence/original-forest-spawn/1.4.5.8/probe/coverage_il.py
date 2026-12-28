#!/usr/bin/env python3
"""Executed-IL coverage over every captured attempt of the given scenarios: for each spawn method, the IL listing of the
instructions that ran, with how often each conditional branch was taken / not taken.  -> ../il-coverage/<method>.txt"""
import sys, os, json
from collections import defaultdict, Counter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
import spawninterp as SI
from replay_py import EXE, attempt
SURF = "--surface" in sys.argv
if SURF: sys.argv.remove("--surface")
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "il-coverage" + ("-surface" if SURF else "")); os.makedirs(OUT, exist_ok=True)
hits = defaultdict(Counter); taken = defaultdict(Counter); it = None; n = 0
for path in sys.argv[1:]:
    d = json.load(open(path)); it = SI.Interp(EXE, d)
    for a in d["attempts"]:
        it.exec_log = []
        attempt(it, d, a["seed"])
        if SURF:
            ft = [e for e in it.events if e["call"] == "Spawner::FindSpawnTile" and e["result"] == 1]
            if not ft or ft[0]["args"][2] > d["statics"]["Terraria.Main:worldSurface"]: continue
        n += 1
        log = it.exec_log
        for k, (dep, name, o, op, v, kind, nd) in enumerate(log):
            hits[name][o] += 1
            if kind == "br" and op not in ("br", "br.s", "leave", "leave.s"):
                nxt = log[k + 1] if k + 1 < len(log) else None
                if nxt and nxt[1] == name and nxt[0] == dep: taken[name][(o, nxt[2] == v)] += 1
for name, c in hits.items():
    if name in ("Spawner::CanSpawnEnemiesNear",): continue
    rid = [r for r, _ in it.methods[name]][0] if len(it.methods[name]) == 1 else None
    rids = [r for r, _ in it.methods[name]]
    L = ["# %s: executed instructions over %d attempts (%s); [hits] and for conditional branches T=taken F=fell through" % (name, n, ", ".join(os.path.basename(p) for p in sys.argv[1:]))]
    for r in rids:
        ins, idx, *_ = it.body(r)
        if not any(o in c for o, *_ in ins): continue
        for o, op, v, kind in ins:
            if o not in c: continue
            tok = it.asm.token(v) if kind == "tok" else ("IL_%04x" % v if kind == "br" else ("" if v is None else v))
            extra = ""
            if kind == "br" and op not in ("br", "br.s"): extra = "   T=%d F=%d" % (taken[name][(o, True)], taken[name][(o, False)])
            L.append("IL_%04x %-10s %s   [%d]%s" % (o, op, tok, c[o], extra))
    fn = name.replace("::", ".").replace("/", "_")
    open(os.path.join(OUT, fn + ".txt"), "w").write("\n".join(L) + "\n")
    print(fn, len(L))
