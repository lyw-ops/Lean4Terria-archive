#!/usr/bin/env python3
"""Replay every frame of a continuous capture (fullworld.py) with the CIL interpreter.

usage: fw_interp.py work/NAME.json [OUT.json]
Per frame: the interpreter starts from the host's SpawnNPC stream table (cursor tracked from the start), the player fields
read after Player.Update, the per-frame statics and the active NPC types, runs Spawner..ctor + Spawner.SpawnNPC(), and
continues past NPC.NewNPC (assumed to draw nothing; checked by the table comparison).  It reports per frame: draws, the
draw sites, every NewNPC call, and whether table and spawned NPCs match the host."""
import sys, os, json, struct
from pathlib import Path
probe = Path(__file__).resolve().parent.parent / "original-forest-spawn/1.4.5.8/probe"
sys.path[:0] = [str(probe), str(probe / "tools")]
import spawninterp as SI
from replay_py import EXE, fb
from placelib import draws_between
import uni
NETID_TYPE = {-3: 1, -4: 1, -7: 1, -8: 1, -9: 1, -10: 1}

def main():
    path = sys.argv[1]
    only = None
    if "--frames" in sys.argv:
        only = set(map(int, sys.argv[sys.argv.index("--frames") + 1].split(",")))
    D = json.load(open(path)); F = D["flat"]; frames = D["frames"]
    slots = sorted({int(k.split(".n")[1].split(".")[0]) for k in F if k.startswith("f1.P.n")})
    base = dict(statics={k[3:]: v for k, v in F.items() if k.startswith("st:")},
                getters={k[4:]: v for k, v in F.items() if k.startswith("get:")},
                arrays={k[4:]: v for k, v in F.items() if k.startswith("arr:")},
                box=D["box"], tiles=F["tiles"], players_active=[1], players_dead=[])
    p0 = {k[6:]: v for k, v in F.items() if k.startswith("p0.pl.")}
    fields = [name[len("f1.P.pl."):] for name in F if name.startswith("f1.P.pl.")]
    it = SI.Interp(EXE, base); it.continue_newnpc = True
    inext = 0; prev = [F["stream0.rng%d" % i] for i in range(56)]
    out = []; ok = 0
    for k in range(1, frames + 1):
        a = [F["f%d.r0.rng%d" % (k, i)] for i in range(56)]; b = [F["f%d.r1.rng%d" % (k, i)] for i in range(56)]
        assert a == prev
        n, inext2 = draws_between(inext, a, b)
        if only is not None and k not in only:
            prev = b; inext = inext2; continue
        # interpreter state for this frame
        r = uni.UnifiedRandom(0); r.seed = list(a); r.inext = inext; r.inextp = (inext + 21) % 56 if inext + 21 < 56 else inext + 21 - 55
        r.inextp = inext + 21 if inext + 21 <= 55 else inext + 21 - 55
        it.rand = r; it.draws = []; it.events = []; it.statics_written = {}; it.newnpcs = []
        for f in ("time", "dayTime", "windSpeedTarget", "raining", "slimeRain", "bloodMoon", "eclipse", "invasionType"):
            it.st["Terraria.Main:" + f] = F["f%d.P.st.%s" % (k, f)]
        pl = SI.Obj("Player")
        src = dict(p0); src.update({name: F["f%d.P.pl.%s" % (k, name)] for name in fields})
        for kk, v in src.items():
            if kk == "position": pl[kk] = SI.vec(fb(v[0]), fb(v[1]))
            elif kk in ("luck", "nearbyActiveNPCs"): pl[kk] = SI.F(fb(v), True)
            elif kk == "townNPCs": pl[kk] = int(v)
            elif isinstance(v, bool): pl[kk] = int(v)
            else: pl[kk] = v
        pl["whoAmI"] = 1
        it.player = pl
        it.npc_types = [(i, NETID_TYPE.get(F["f%d.P.n%d.netID" % (k, i)], F["f%d.P.n%d.netID" % (k, i)])) for i in slots if F["f%d.P.n%d.active" % (k, i)]]
        sp = SI.Obj("Spawner")
        it.call_def([rid for rid, _ in it.methods["Spawner::.ctor"]][0], [sp])
        run = [rid for rid, _ in it.methods["Spawner::SpawnNPC"] if SI.sig_info(it.asm.blob_at(it.asm.row(SI.T_METHOD, rid)[4]))[1] == 0][0]
        err = None
        try:
            if not F["f%d.P.st.noSpawnCycle" % k]: it.call_def(run, [sp])
        except SI.Missing as e: err = "Missing: %s" % e
        same = it.rand.seed == b and len(it.draws) == n
        host_new = [dict(slot=i, netID=F["f%d.S.n%d.netID" % (k, i)], x=fb(F["f%d.S.n%d.position" % (k, i)][0]) + F["f%d.S.n%d.width" % (k, i)] / 2,
                         y=fb(F["f%d.S.n%d.position" % (k, i)][1]) + F["f%d.S.n%d.height" % (k, i)])
                    for i in slots if F["f%d.S.n%d.active" % (k, i)] and not F["f%d.P.n%d.active" % (k, i)]]
        npc_same = [(c["type"], c["x"], c["y"]) for c in it.newnpcs] == [(h["netID"], h["x"], h["y"]) for h in host_new]
        ok += same and npc_same
        out.append(dict(frame=k, time=F["f%d.P.st.time" % k], townNPCs=src["townNPCs"], host_draws=n, interp_draws=len(it.draws), table_same=same,
                        npcs_same=npc_same, error=err, draws=[[d["at"], d["call"], d["result"]] for d in it.draws],
                        newnpc=[{kk: c[kk] for kk in ("type", "x", "y", "draws_before")} for c in it.newnpcs], host_new=host_new))
        prev = b; inext = inext2
    outp = [a for a in sys.argv[2:] if a.endswith(".json")]
    json.dump(out, open(outp[0] if outp else path[:-5] + (".interp.json" if only is None else ".interp-frames.json"), "w"))
    if only is not None:
        for o in out:
            print("== frame", o["frame"], "host draws", o["host_draws"], "interp", o["interp_draws"], "same", o["table_same"], o["npcs_same"], o["error"] or "", o["newnpc"], o["host_new"])
            for d in o["draws"]: print("   ", d)
    print("frames %d, identical (table, draw count, spawned NPCs) %d" % (frames, ok))
    for o in out:
        if not (o["table_same"] and o["npcs_same"]) or o["host_draws"] > 2 or o["newnpc"] or o["host_new"]:
            print(o["frame"], "t", o["time"], "town", o["townNPCs"], "draws", o["host_draws"], o["interp_draws"], "same", o["table_same"], o["npcs_same"],
                  o["error"] or "", [c["type"] for c in o["newnpc"]], [h["netID"] for h in o["host_new"]])
main()
