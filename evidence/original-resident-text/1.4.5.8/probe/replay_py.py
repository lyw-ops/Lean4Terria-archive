#!/usr/bin/env python3
"""Replay every captured attempt with the CIL interpreter (tools/spawninterp.py) and compare with the host.
usage: replay_py.py work/<scenario>.json [--trace SEED]"""
import sys, json, os, struct
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
import spawninterp as SI
EXE = os.path.expanduser("~/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app/Contents/Resources/TerrariaServer.exe")
def fb(b): return struct.unpack("<f", struct.pack("<I", b & 0xFFFFFFFF))[0]

def player_obj(d):
    p = d["player"]; o = SI.Obj("Player")
    for k, v in p.items():
        if k == "position": o[k] = SI.vec(fb(v[0]), fb(v[1]))
        elif k in ("luck", "nearbyActiveNPCs"): o[k] = SI.F(fb(v), True)
        elif k == "townNPCs": o[k] = SI.F(float(v), True)
        elif isinstance(v, bool): o[k] = int(v)
        else: o[k] = v
    return o

def attempt(it, d, seed):
    it.rand = SI.uni.UnifiedRandom(seed); it.draws = []; it.events = []; it.statics_written = {}; it.newnpcs = []; it.continue_newnpc = True
    it.player = player_obj(d)
    assert not it.static("Terraria.NPC::noSpawnCycle")
    sp = SI.Obj("Spawner")
    ctor = [rid for rid, rva in it.methods["Spawner::.ctor"]][0]
    it.call_def(ctor, [sp])
    run = [rid for rid, rva in it.methods["Spawner::SpawnNPC"] if SI.sig_info(it.asm.blob_at(it.asm.row(SI.T_METHOD, rid)[4]))[1] == 0][0]
    try:
        it.call_def(run, [sp]); res = None
    except SI.Stop as e: res = e.what
    return res, sp

def main():
    d = json.load(open(sys.argv[1]))
    tr = int(sys.argv[sys.argv.index("--trace") + 1]) if "--trace" in sys.argv else None
    it = SI.Interp(EXE, d, log_calls=tr is not None)
    ok = 0; first_only = 0
    for a in d["attempts"]:
        if tr is not None and a["seed"] != tr: continue
        res, sp = attempt(it, d, a["seed"])
        same_rng = it.rand.seed == a["rng_after"]
        sp_host = [(z["netID"], fb(z["position"][0]), fb(z["position"][1]), z["width"], z["height"]) for z in a["spawned"]]
        line = "seed %5d draws host %3d interp %3d rng %s  NewNPC %s  host spawned %s" % (a["seed"], a["draws"], len(it.draws), "same" if same_rng else "DIFF", res and res["NewNPC"], sp_host)
        print(line)
        if tr is not None:
            for k, dr in enumerate(it.draws): print("   %3d %-60s %-16s -> %s" % (k + 1, dr["at"], dr["call"], dr["result"]))
            for e in it.events:
                if e["call"] == "Spawner::CanSpawnEnemiesNear" and e["result"] == 0: continue
                print("   ev after draw %3d: %s(%s) = %s   [from %s]" % (e["draws_after"], e["call"], e["args"], e["result"], e["at"]))
        lean_new = [(c["type"], c["x"], c["y"]) for c in it.newnpcs]
        res = {"NewNPC": it.newnpcs[0]} if it.newnpcs else None
        host_new = sorted((z["netID"], fb(z["position"][0]) + z["width"] / 2, fb(z["position"][1]) + z["height"]) for z in a["spawned"])
        full = same_rng and len(it.draws) == a["draws"] and sorted(lean_new) == host_new
        ok += full
        if not full and res and a["spawned"]:
            z = a["spawned"][0]; nx = res["NewNPC"]
            if z["netID"] == nx["type"] and fb(z["position"][0]) + z["width"] / 2 == nx["x"] and fb(z["position"][1]) + z["height"] == nx["y"] and nx["type"] not in (1, -3, -4, -7, -10):
                first_only += 1
    print("attempts matching the host: %d / %d" % (ok, len(d["attempts"]) if tr is None else 1))
    if tr is None:
        print("of the others, non-slime NPCs whose first NPC.NewNPC (type, x, y) matches but whose NewNPC / group spawn draws further: %d" % first_only)
if __name__ == "__main__": main()
