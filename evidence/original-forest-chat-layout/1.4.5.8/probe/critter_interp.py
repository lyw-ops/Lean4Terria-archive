#!/usr/bin/env python3
"""Run vanilla NPC.UpdateNPC for the watched slot through the CIL interpreter, frame by frame, and compare with the host.

usage: critter_interp.py work/NAME.json [FIRST [LAST]] [--trace K]
Inputs per frame k: the slot's fields right before its update (R.b0.*), the other slots' key fields at that moment (R.k0.*),
player 1 after Player.Update (P.pl.*), the statics of the capture, the tile box, and the "UpdateNPCs" stream table at the
slot's turn with its cursor (chained from the untouched stream of frame 1).  Output: per frame, which captured fields
differ from R.b1.* and whether the stream table equals R.u1."""
import sys, os, json, struct
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
import spawninterp as SI
from replay_py import EXE, fb
from placelib import draws_between
import uni
NETIDMAP = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "il", "NPCID.NetIdMap.json")))
def ntype(nid): return NETIDMAP[-nid - 1] if nid < 0 else nid
FIELDS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "il", "npc_fields.json")))
KIND = dict(FIELDS["Terraria.Entity"] + FIELDS["Terraria.NPC"])

def parse_str(v):
    if isinstance(v, str):
        if v in ("True", "False"): return int(v == "True")
        if v.startswith("{R:"):
            d = dict(x.split(":") for x in v.strip("{}").split()); return SI.Obj("Color", **{k: int(x) for k, x in d.items()})
        try: return int(v)
        except ValueError:
            try: return SI.F(float(v), False)
            except ValueError: return v
    return v

def npc_obj(F, p, slot):
    o = SI.Obj("NPC"); o["whoAmI"] = slot; o["nextDialogue"] = None
    for key, v in F.items():
        if not key.startswith(p): continue
        f = key[len(p):]
        if "." in f:
            a, sub = f.split(".", 1)
            o.setdefault(a, SI.Obj("Rectangle", X=0, Y=0, Width=0, Height=0))[sub] = v
            continue
        base = f.rstrip("0123456789")
        if base in ("ai", "localAI", "buffType", "buffTime", "immune", "playerInteraction", "oldPos", "oldRot") and base != f:
            j = int(f[len(base):]); arr = o.setdefault(base, {})
            if isinstance(v, list): arr[j] = SI.vec(fb(v[0]), fb(v[1]))
            else: arr[j] = SI.F(fb(v), True) if base in ("ai", "localAI", "oldRot") else (int(v) if isinstance(v, bool) else v)
            continue
        k = KIND.get(f)
        if isinstance(v, list): o[f] = SI.vec(fb(v[0]), fb(v[1]))
        elif k == "f32": o[f] = SI.F(fb(v), True)
        elif isinstance(v, bool): o[f] = int(v)
        else: o[f] = parse_str(v)
    for base in ("ai", "localAI", "buffType", "buffTime", "immune", "playerInteraction", "oldPos", "oldRot"):
        if base in o: o[base] = ("arrmap", base, o[base])
    return o

def main():
    path = sys.argv[1]; D = json.load(open(path)); F = D["flat"]; watch = D["watch"]
    nums = [int(a) for a in sys.argv[2:] if a.isdigit()]
    first = nums[0] if nums else D["first"]; last = nums[1] if len(nums) > 1 else D["last"]
    trace = int(sys.argv[sys.argv.index("--trace") + 1]) if "--trace" in sys.argv else None
    base = dict(statics={k[3:]: v for k, v in F.items() if k.startswith("st:")}, getters={k[4:]: v for k, v in F.items() if k.startswith("get:")},
                arrays={k[4:]: v for k, v in F.items() if k.startswith("arr:")}, box=D["box"], tiles=F["tiles"], players_active=[1], players_dead=[])
    n2 = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "needs2.json")))
    ints = ["%s:%s" % (t, f) for t, f, k in n2["arrays"] if k == "int"]
    it = SI.Interp(EXE, base, int_arrays=ints); it.continue_newnpc = True
    # stream cursor: chain the "UpdateNPCs" stream from its first table through every recorded table
    inext = 0; prev = [F["npcstream0.rng%d" % i] for i in range(56)]
    def adv(tbl):
        nonlocal inext, prev
        if tbl != prev:
            n, inext = draws_between(inext, prev, tbl); assert n is not None
        prev = tbl; return inext
    ok = 0; results = []
    for k in range(1, last + 1):
        n0 = [F["f%d.n0.rng%d" % (k, i)] for i in range(56)]; adv(n0)
        if k >= D["first"] and "f%d.R.u0.rng0" % k in F:
            u0 = [F["f%d.R.u0.rng%d" % (k, i)] for i in range(56)]; c0 = adv(u0)
            u1 = [F["f%d.R.u1.rng%d" % (k, i)] for i in range(56)]
            if k >= first:
                results.append(run_frame(it, F, k, watch, u0, c0, u1, trace == k))
                ok += results[-1]["same"]
            adv(u1)
        adv([F["f%d.n1.rng%d" % (k, i)] for i in range(56)])
    errs = [r for r in results if r["error"]]
    if errs: print("first error at frame %d: %s" % (errs[0]["frame"], errs[0]["error"]))
    print("frames %d, identical (every captured field and the stream table) %d" % (len(results), ok))
    json.dump(results, open(path[:-5] + ".interp.json", "w"))

SHOW_METHODS = [a.split("=")[1] for a in sys.argv if a.startswith("--show=")]
def run_frame(it, F, k, watch, u0, c0, u1, show):
    r = uni.UnifiedRandom(0); r.seed = list(u0); r.inext = c0; r.inextp = c0 + 21 if c0 + 21 <= 55 else c0 + 21 - 55
    it.rand = r; it.draws = []; it.events = []; it.statics_written = {}; it.newnpcs = []
    for key, v in F.items():
        if key.startswith("f%d.T." % k):
            it.st[key[len("f%d.T." % k):]] = int(v) if isinstance(v, str) else v
    if show: it.exec_log = []
    me = npc_obj(F, "f%d.R.b0." % k, watch)
    others = {}
    for i in range(40):
        if i == watch: others[i] = me; continue
        if not F["f%d.R.k0.n%d.active" % (k, i)]: continue
        o = SI.Obj("NPC", whoAmI=i, active=1, netID=F["f%d.R.k0.n%d.netID" % (k, i)], type=ntype(F["f%d.R.k0.n%d.netID" % (k, i)]),
                   position=SI.vec(*(fb(x) for x in F["f%d.R.k0.n%d.position" % (k, i)])), velocity=SI.vec(*(fb(x) for x in F["f%d.R.k0.n%d.velocity" % (k, i)])),
                   direction=F["f%d.R.k0.n%d.direction" % (k, i)])
        pre = "f%d.R.k0.n%d." % (k, i)
        for key, v in F.items():
            if key.startswith(pre):
                f = key[len(pre):]
                if f in ("active", "netID", "position", "velocity", "direction", "timeLeft") or f.startswith("ai"): continue
                if isinstance(v, list): o[f] = SI.vec(fb(v[0]), fb(v[1]))
                elif KIND.get(f) == "f32": o[f] = SI.F(fb(v), True)
                elif isinstance(v, bool): o[f] = int(v)
                else: o[f] = parse_str(v)
        o["ai"] = ("arrmap", "ai", {j: SI.F(fb(F["f%d.R.k0.n%d.ai%d" % (k, i, j)]), True) for j in range(4)})
        others[i] = o
    it.npc_objs = others
    it.npc_types = [(i, o["type"]) for i, o in others.items()]
    pl = SI.Obj("Player", whoAmI=1)
    for key, v in F.items():
        if key.startswith("f%d.P.pl." % k):
            f = key[len("f%d.P.pl." % k):]
            if "[" in f:
                a, j = f[:-1].split("["); m = pl.setdefault(a, ("arrmap", a, {}))
                m[2][int(j)] = int(v) if isinstance(v, bool) else v; continue
            if isinstance(v, list): pl[f] = SI.vec(fb(v[0]), fb(v[1]))
            elif f in ("luck", "nearbyActiveNPCs"): pl[f] = SI.F(fb(v), True)
            elif isinstance(v, bool): pl[f] = int(v)
            else: pl[f] = parse_str(v)
    pl["nearbyActiveNPCs"] = SI.F(fb(F["f%d.R.near0" % k]), True)
    it.player = pl
    err = None
    rid = [r for r, _ in it.methods["Terraria.NPC::UpdateNPC"]][0]
    try: it.call_def(rid, [me, watch])
    except SI.Missing as e: err = "Missing: %s" % e
    diff = []
    after = npc_obj(F, "f%d.R.b1." % k, watch)
    for f, v in after.items():
        mv = me.get(f)
        if SI.show(mv) != SI.show(v) and not (isinstance(v, tuple) and mv == v): diff.append(f)
    same_rng = it.rand.seed == u1
    if show and it.exec_log:
        for dep, name, o, op, v, kind, nd in it.exec_log:
            if any(x in name for x in SHOW_METHODS):
                tok = it.asm.token(v) if kind == "tok" else ("IL_%04x" % v if kind == "br" else ("" if v is None else v))
                print("      %s%s IL_%04x %s %s" % ("  " * dep, name.split("::")[1], o, op, tok))
    if show or (k < 152 and (diff or err)):
        print("frame", k, "error", err, "draws", [(d["at"], d["call"], d["result"]) for d in it.draws], "rng", same_rng, "diff", diff[:12])
        for f in diff[:12]: print("   ", f, "interp", SI.show(me.get(f)), "host", SI.show(after[f]))
    return dict(frame=k, same=(not diff and same_rng and err is None), diff=diff, error=err, draws=[(d["at"], d["call"], d["result"]) for d in it.draws], rng=same_rng)

main()
