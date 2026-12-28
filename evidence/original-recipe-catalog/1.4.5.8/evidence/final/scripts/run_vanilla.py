"""usage: run_vanilla.py [name ...] -> out/vanilla/NAME.json"""
import sys, time
from findrecipes import run
from scenarios import SCENARIOS
for n in sys.argv[1:] or list(SCENARIOS):
    t = time.time(); o = run(SCENARIOS[n])
    print("%-24s %4d available  owned %3d  chests %d  adjTile %s  %.1fs" % (n, o["numAvailableRecipes"], len(o["owned"]),
          len(o["recipeChests"]), o["adjTile"][:12], time.time() - t), flush=True)
