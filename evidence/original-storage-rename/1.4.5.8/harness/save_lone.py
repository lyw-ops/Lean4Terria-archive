#!/usr/bin/env python3
"""Lone surrogate in a chest name: Main.InputTextChest() (KeyboardContext -1, so the legacy path runs) with the key
queue [U+D83D alone, Enter] on dresser 21; RenameChestSubmit stores "Box\\uD83D". Then WorldFile.SaveWorld and a fresh
reload. -> ../results/lone_surrogate_save.json"""
import json, shutil
from sortlib import *
from text_rules import queue
from dungeon import chest_reg
s = base()
s.setf("Main", "dedServ", "bool", False); sets(s, "Terraria.FocusHelper", "IsSelectedApplication", "bool", True)
s.setf("player", "chest", "i32", 21); s.setstr("Main", "npcChatText", "Box"); s.setstr("Main", "defaultChestName", "Dresser")
s.setf("Main", "editChest", "bool", True)
queue(s, [[0xD83D, ["🙂", 0]], [13, "\r"]])
s.callm2("itc", "static", "InputTextChest", [], static_type="Terraria.Main")
chest_reg(s, 21); regf(s, "name"); s.callm2("len", "reg", "get_Length", [], ret="i32")
for j in range(4):
    chest_reg(s, 21); regf(s, "name"); s.callm2("_c", "reg", "get_Chars", [("i32", j)], ret="reg"); s.callm2("u%d" % j, "reg", "GetHashCode", [], ret="i32")
s.gets("edit", "Terraria.Main", "editChest", "bool")
s.setf("player", "chest", "i32", -1)
s.callm2("savewld", "static", "SaveWorld", [("bool", False), ("bool", False), ("bool", False)], static_type="Terraria.IO.WorldFile")
s.gets("after_save", "Terraria.Main", "editChest", "bool")
data, log, ok = run_host(HOST, OSX, HERE, "save_lone", s.end(), check=False)
out = dict(host_ok=ok)
try:
    r = dict(s.decode(data)) if ok else {}
except Exception as e:
    r = {}; out["decode_error"] = str(e)
if r:
    out.update(name_units=[r["u%d" % j]["ret"] & 0xFFFF for j in range(r["len"]["ret"])], editChest=r["edit"])
out["log_tail"] = [l for l in log.splitlines() if "Exception" in l or "at " in l][:12]
if ok:
    w = os.path.join(WORKDIR, "lone_saved.wld"); shutil.copyfile(WLD, w)
    s2 = CStream(); setup_native(s2, [], stand=2055, floor=296, world=w)
    chest_reg(s2, 21); regf(s2, "name"); s2.callm2("len", "reg", "get_Length", [], ret="i32")
    for j in range(4):
        chest_reg(s2, 21); regf(s2, "name"); s2.callm2("_c", "reg", "get_Chars", [("i32", j)], ret="reg"); s2.callm2("u%d" % j, "reg", "GetHashCode", [], ret="i32")
    res, _ = run("save_lone_reload", s2); r2 = dict(res)
    out["reloaded_units"] = [r2["u%d" % j]["ret"] & 0xFFFF for j in range(r2["len"]["ret"])]
    raw = open(w, "rb").read(); i = raw.find(b"Box"); out["saved_bytes_after_Box"] = raw[i:i + 8].hex()
json.dump(out, open(os.path.join(HERE, "..", "results", "lone_surrogate_save.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
