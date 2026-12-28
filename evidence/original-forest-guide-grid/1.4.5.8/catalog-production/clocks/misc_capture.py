#!/usr/bin/env python3
"""LocalPlayer.miscCounter through the real Player.Update(myPlayer) in the grid round's private Mono host (server-mode
setup of the crafting rounds, craftlib.setup_native: seed-42 world copy, the local player spawned): 400 updates alive, then `dead = true` with a long respawnTimer for 400 updates.
Records miscCounter, dead and respawnTimer after each update. -> ../work/misc.json, ../cases/clocks-misc.txt"""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
CP = os.path.normpath(os.path.join(HERE, ".."))
GRID_PROBE = os.path.normpath(os.path.join(CP, "..", "probe"))
sys.path.insert(0, os.path.join(CP, "probe")); sys.path.insert(0, GRID_PROBE); os.chdir(GRID_PROBE)
import shutil
import craftlib
from craftlib import CStream, setup_native, sf2reg, regf
from cllib import *  # noqa: F401,F403
from meleelib import regval
from plrlib import run_named
from craftlib import regidx
def player_reg(s): sf2reg(s, "Terraria.Main", "player"); regidx(s, craftlib.WHO)
from gg_capture import toint, WORK
from capture import SOURCE
N = 400
s = CStream()
world = os.path.join(WORK, "cpm.wld"); shutil.copyfile(SOURCE, world); os.chmod(world, 0o644)
setup_native(s, [], world=world)
def read(p):
    player_reg(s); regf(s, "miscCounter"); toint(s, p + "misc")
    player_reg(s); regf(s, "dead"); regval(s, p + "dead", "bool")
    player_reg(s); regf(s, "respawnTimer"); toint(s, p + "respawn")
read("start.")
for k in range(N):
    s.calli("Update", craftlib.WHO); read("a%d." % k)
s.setf("player", "dead", "bool", True); s.setf("player", "respawnTimer", "i32", 100000)
for k in range(N):
    s.calli("Update", craftlib.WHO); read("d%d." % k)
res, log = run_named("cpm", s); os.remove(world)
r = dict((t, v["ret"] if isinstance(v, dict) and "ret" in v else v) for t, v in res)
json.dump(r, open(os.path.join(CP, "work", "misc.json"), "w"))
L = ["start %d" % r["start.misc"]]
L += ["u alive %d %d %d %d" % (k, r["a%d.misc" % k], int(r["a%d.dead" % k]), r["a%d.respawn" % k]) for k in range(N)]
L += ["u dead %d %d %d %d" % (k, r["d%d.misc" % k], int(r["d%d.dead" % k]), r["d%d.respawn" % k]) for k in range(N)]
open(os.path.join(CP, "cases", "clocks-misc.txt"), "w").write("\n".join(L) + "\n")
print("start", r["start.misc"], "alive end", r["a%d.misc" % (N - 1)], "dead end", r["d%d.misc" % (N - 1)],
      "dead flags", sum(1 for k in range(N) if r["d%d.dead" % k]))
