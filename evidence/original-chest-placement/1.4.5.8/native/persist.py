#!/usr/bin/env python3
"""Persistence of an unlock. P1: fresh copy work/P_world.wld; native right-click unlock of gold chest 13 (3242,629)
with 3 Golden Keys in main slot 20 (fixture), second right-click opens it, close the inventory; then
WorldFile.SaveWorld and PlayerFileData.CreateAndSave(player) (test character "LockProbe" -> work/P_player.plr).
P2 (fresh process): load the saved world: chest 13 cells/frames, Chest.IsLocked, contents, FindChest; load the .plr:
slot 20.  Independent: chestcodec.py (contents) + plrdecode.py (slot 20); source vs saved chest record.  -> work/persist.json"""
import subprocess
from locks import *
import chestcodec, plrdecode
SRC = os.path.join(HERE, "source", "seed42_small.wld"); WP = os.path.join(HERE, "work", "P_world.wld"); PP = os.path.join(HERE, "work", "P_player.plr")
for f in (WP, PP):
    for e in ("", ".bak"):
        if os.path.exists(f + e): os.remove(f + e)
shutil.copyfile(SRC, WP); os.chmod(WP, 0o644)
spec = dict(SC["gold_stack3_main"]); spec["doc"] = "persistence: " + spec["doc"]
f, cxy, w, ui = run("persist_unlock", spec, world=WP)
s = f.s
for _ in range(5): f.tick("idle1", (), cxy, extra=w)
f.tick("rclick2", {"MouseRight"}, cxy, extra=w)
for _ in range(3): f.tick("open", (), cxy, extra=w)
f.tick("close_inventory", {"Inventory"}, extra=w)
for _ in range(3): f.tick("closed", extra=w)
s.setstr("player", "name", "LockProbe")
s.callm2("save_world", "static", "SaveWorld", [("bool", False), ("bool", False), ("bool", False)], static_type="Terraria.IO.WorldFile")
s.newinto("Terraria.Player+SavedPlayerDataWithAnnoyingRules", "player", "savedPerPlayerFieldsThatArentInThePlayerClass")
s.callm2("create", "static", "CreateAndSave", [("player", None)], ret="reg", static_type="Terraria.IO.PlayerFileData")
s.callm2("path", "reg", "get_Path", [], ret="str")
box0, ticks = f.run(); r1 = dict(f.res)
shutil.copyfile(r1["path"]["ret"], PP)
ev = []
for tt in ticks:
    ex = tt["extra"]; c = cells2(ex["cells"], 3242, 629, 3243, 630)
    ev.append(dict(phase=tt["phase"], chest=ex["chest"], cells={"%d,%d" % k: "%d@%d,%d" % (v["type"], v["frameX"], v["frameY"]) for k, v in sorted(c.items())}, key20=int(ex["inv20"]["ret"])))
s2 = CStream(); host_base(s2, WP)
s2.gets("fail", "Terraria.WorldGen", "loadFailed", "bool"); s2.dump2("cells", 3242, 629, 3243, 630)
s2.callm2("locked", "static", "IsLocked", [("i32", 3242), ("i32", 629)], ret="bool", static_type="Terraria.Chest")
s2.callm2("find", "static", "FindChest", [("i32", 3242), ("i32", 629)], ret="i32", static_type="Terraria.Chest")
chest_dump(s2, "c13", 13)
s2.callm2("gf", "static", "GetFileData", [("str", PP), ("bool", False)], ret="reg", static_type="Terraria.Player")
s2.callm2("gp", "reg", "get_Player", [], ret="player"); s2.register(WHO); item_field(s2, "inventory", 20, "type", "t20"); item_field(s2, "inventory", 20, "stack", "s20")
res2, _ = run_named("persist_reload", s2); r2 = dict(res2)
c = cells2(r2["cells"], 3242, 629, 3243, 630)
src = [x for x in chestcodec.decode_file(SRC)[0]["chests"] if x["file_index"] == 13][0]; out = [x for x in chestcodec.decode_file(WP)[0]["chests"] if x["file_index"] == 13][0]
pd = plrdecode.parse(plrdecode.decrypt(PP))
R = dict(note=__doc__, frames=[e for i, e in enumerate(ev) if i == 0 or e != ev[i - 1]],
         reload=dict(loadFailed=r2["fail"], cells={"%d,%d" % k: "%d@%d,%d" % (v["type"], v["frameX"], v["frameY"]) for k, v in sorted(c.items())},
                     IsLocked=r2["locked"]["ret"], FindChest=r2["find"]["ret"], contents=parse_chest(res2, "c13")["items"],
                     player_slot20=[int(r2["t20"]["ret"]), int(r2["s20"]["ret"])]),
         codec=dict(chest13_source=src, chest13_saved=out, identical_record=src == out), plrdecode_slot20=pd["inventory"][20],
         world_sha256=sha(WP), bak_equals_source=sha(WP + ".bak") == sha(SRC))
json.dump(R, open("work/persist.json", "w"), indent=1)
for e in R["frames"]: print(e)
print("reload", R["reload"]["cells"], "locked", R["reload"]["IsLocked"], "find", R["reload"]["FindChest"], "slot20", R["reload"]["player_slot20"], "items", len(R["reload"]["contents"]))
print("codec identical chest record:", R["codec"]["identical_record"], "plrdecode slot 20:", R["plrdecode_slot20"], "bak==src", R["bak_equals_source"])
