#!/usr/bin/env python3
"""Write the full interpreted path of one captured attempt: every UnifiedRandom draw (caller, IL offset, arguments,
result), every Spawner.* call with arguments and results, and the executed IL of the spawn methods in order.
usage: trace.py work/<scenario>.json SEED [OUT]"""
import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
import spawninterp as SI
from replay_py import EXE, attempt, fb
d = json.load(open(sys.argv[1])); seed = int(sys.argv[2])
out = sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), "..", "..", "traces", "%s-%d.txt" % (d["scenario"], seed))
os.makedirs(os.path.dirname(out), exist_ok=True)
a = [x for x in d["attempts"] if x["seed"] == seed][0]
it = SI.Interp(EXE, d); it.exec_log = []
res, sp = attempt(it, d, seed)
QUIET = {"Spawner::CanSpawnEnemiesNear", "Spawner::CanSpawnInTile", "Spawner::CanSpawnInTiles", "Terraria.WorldGen::InWorld", "Terraria.WorldGen::SolidTile3", "Terraria.WorldGen::SolidTile", "Terraria.NPC::FindCattailTop", "Terraria.Utils::ToTileCoordinates", "Terraria.Utils::CenteredRectangle", "Terraria.WorldBuilding.WorldUtils::ClampToWorld"}
L = []
L.append("# scenario %s, Main.rand = new UnifiedRandom(%d), one NPC.SpawnNPC() (Spawner..ctor + Spawner.SpawnNPC())" % (d["scenario"], seed))
L.append("# interpreted from TerrariaServer.exe IL by probe/tools/spawninterp.py; host: %d draws, interpreter: %d draws, final SeedArray %s" %
         (a["draws"], len(it.draws), "identical" if it.rand.seed == a["rng_after"] else "DIFFERENT"))
L.append("# host spawned: %s" % [(z["netID"], fb(z["position"][0]), fb(z["position"][1])) for z in a["spawned"]])
L.append("# interpreter reached NPC.NewNPC: %s" % (res and res["NewNPC"]))
L.append("")
L.append("## random draws (Main.rand = the SpawnNPC stream)")
for k, dr in enumerate(it.draws, 1): L.append("%3d  %-52s %-18s -> %s" % (k, dr["at"], dr["call"], dr["result"]))
L.append("")
L.append("## Spawner calls (arguments after the call: ref/out values are the written results)")
for e in it.events:
    if e["call"] in ("Spawner::CanSpawnEnemiesNear", "Spawner::CanSpawnInTile") and e["result"] in (0, 1) and e["call"] != "Spawner::CanSpawnEnemiesNear" or (e["call"] == "Spawner::CanSpawnEnemiesNear" and e["result"] == 0): continue
    L.append("after draw %3d  %s(%s) = %s    [%s]" % (e["draws_after"], e["call"], ", ".join(map(str, e["args"])), e["result"], e["at"]))
L.append("")
L.append("## executed IL (depth, method, offset, opcode, operand; [draws so far]); bodies of small helpers omitted: " + ", ".join(sorted(QUIET)))
for dep, name, o, op, v, kind, nd in it.exec_log:
    if name in QUIET: continue
    tok = it.asm.token(v) if kind == "tok" else ("IL_%04x" % v if kind == "br" else ("" if v is None else v))
    L.append("%s%-28s IL_%04x %-10s %s   [%d]" % ("  " * dep, name, o, op, tok, nd))
open(out, "w").write("\n".join(L) + "\n")
print("wrote", out, len(L), "lines")
