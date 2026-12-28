#!/usr/bin/env python3
"""Read-only vanilla 1.4.5.8 load of a .plr through Player.LoadPlayer(path, false) (no .bak fallback, file hash checked).
usage: python3 verify_plr.py <file.plr>"""
import sys, os, json
from plrlib import *
path = os.path.abspath(sys.argv[1]); before = sha(path)
s = PlrStream(); host_base(s)
s.callm2("r.load", "static", "LoadPlayer", [("str", path), ("bool", False)], ret="reg", static_type="Terraria.Player")
s.callm2("r.player", "reg", "get_Player", [], ret="player")
snap_player(s, "p")
res, _ = run_named("verify_" + os.path.basename(path).replace(".", "_"), s)
assert sha(path) == before, "file changed by load"
p = collect(res)["p"]
inv = [(i, t, n, pre) for i, (t, n, pre) in enumerate(p["inventory"]) if t]
sp = [(p["spX%d" % i], p["spY%d" % i], p["spI%d" % i]) for i in range(3) if p["spI%d" % i] or p["spX%d" % i]]
print(json.dumps(dict(file=path, sha256=before, loadStatus=p["loadStatus"], name=p["name"], difficulty=p["difficulty"],
                      statLife=p["statLife"], statLifeMax=p["statLifeMax"], statMana=p["statMana"], statManaMax=p["statManaMax"],
                      dead=p["dead"], hair=p["hair"], skinVariant=p["skinVariant"], voiceVariant=p["voiceVariant"],
                      inventory_slot_type_stack_prefix=inv, spawnPoints_x_y_worldId=sp)))
print("VANILLA PLAYER LOAD", "OK" if p["loadStatus"] == 0 else "STATUS %d" % p["loadStatus"])
