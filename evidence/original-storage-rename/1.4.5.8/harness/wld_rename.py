#!/usr/bin/env python3
"""Every chest (tile 21, 54 styles), every second-chest style (tile 467, 38) and every dresser (tile 88, 65) on a
read-only-source seed42 copy: placed by WorldGen.PlaceObject on a stone floor in the sky, registered with
Chest.CreateChest at the top-left tile, renamed with ChestUI.RenameChestSubmit (player.chest / chestX / chestY set,
Main.defaultChestName = the Lang entry the game reads for that tile), saved by WorldFile.SaveWorld and reopened in a
fresh process.
  phase A  place, dump the frames                         -> ../results/wld_layout.json
  phase B  place, create, rename, save                    -> work/rename_all.wld, ../results/wld_saved.json
  phase C  fresh process loads the saved world, reads every chest name
  phase D  (after Lean rewrote names) fresh process loads ../results/lean_written.wld, reads every chest name
usage: wld_rename.py abc | d"""
import json, shutil, sys
from sortlib import *
from uilib import gets_str
from dungeon import place_object, chest_reg
LANG = json.load(open(os.path.join(HERE, "..", "data", "lang.json")))
ROWS = [(21, 54, 2, 120), (467, 38, 2, 140), (88, 65, 3, 160)]     # type, styles, width, top row y (floor at y+2)
X0 = 300

EXTRA = (467, 4, 2, 180, 3)          # three more Dead Man's Chests (style 4) for the Lang.chestType2[4] check

def positions():
    out = []
    for typ, n, w, y in ROWS:
        for st in range(n):
            out.append(dict(type=typ, style=st, x=X0 + st * (w + 2), y=y + 1, width=w))   # placement point: bottom row
    typ, st, w, y, n = EXTRA
    for k in range(n): out.append(dict(type=typ, style=st, x=X0 + k * (w + 2), y=y + 1, width=w))
    return out

def prepare(s):
    for typ, n, w, y in ROWS + [(EXTRA[0], EXTRA[4], EXTRA[2], EXTRA[3])]:
        x1 = X0 + n * (w + 2) + 4
        s.fill(X0 - 4, y - 4, x1, y + 2)
        for x in range(X0 - 4, x1 + 1): s.tile(dict(x=x, y=y + 2, type=1))
    for p in positions():
        place_object(s, p["x"], p["y"], p["type"], "place.%d.%d" % (p["type"], p["style"]), p["style"])

NAMES = ["", "<default>", "Ore", "  spaced  ", "Ñandú über Straße", "测试箱子", "Lean测试🙂箱", "ABCDEFGHIJKLMNOPQR🙂",
         "ABCDEFGHIJKLMNOPQRST", "<default> ", "[i:23] loot", "日本語のチェスト"]

def default_name(p):
    fx = p["frameX"]
    if p["type"] == 21: return LANG["chestType"][fx // 36]["value"]
    if p["type"] == 467: return LANG["items"]["3988"] if fx // 36 == 4 else LANG["chestType2"][fx // 36]["value"]
    return LANG["dresserType"][fx // 54]["value"]

DEADMAN = [0]
def typed_for(p, k):
    if p["type"] == 467 and p["style"] == 4:                       # Lang.chestType2[4] is "Gold Chest"; the game uses item 3988
        DEADMAN[0] += 1
        return ["Gold Chest", "Dead Man's Chest", "Gold Chest ", "<default>"][DEADMAN[0] % 4].replace("<default>", default_name(p))
    t = NAMES[k % len(NAMES)]
    return t.replace("<default>", default_name(p))

def phase_a():
    s = base(); prepare(s)
    for typ, n, w, y in ROWS + [(EXTRA[0], EXTRA[4], EXTRA[2], EXTRA[3])]:
        s.dump_tiles("row.%d.%d" % (typ, y), X0 - 4, y - 1, X0 + n * (w + 2), y + 1)
    res, _ = run("wld_layout", s); r = dict(res)
    from minelib import tiles_decode
    out = []
    for p in positions():
        typ, n, w, y = [row for row in ROWS + [(EXTRA[0], EXTRA[4], EXTRA[2], EXTRA[3])] if row[0] == p["type"] and row[3] == p["y"] - 1][0]
        cells = tiles_decode(r["row.%d.%d" % (typ, y)], X0 - 4, y - 1, X0 + n * (w + 2), y + 1)
        c = cells[(p["x"], p["y"])]
        ok = r["place.%d.%d" % (p["type"], p["style"])]["ret"]
        if not (ok and c["active"] and c["type"] == p["type"]):
            out.append(dict(p, placed=False)); continue
        tlx = p["x"] - (c["frameX"] // 18) % w; tly = p["y"] - (c["frameY"] // 18) % 2
        top = cells[(tlx, tly)]
        out.append(dict(p, placed=True, left=tlx, top=tly, frameX=top["frameX"], frameY=top["frameY"]))
    json.dump(out, open(os.path.join(HERE, "..", "results", "wld_layout.json"), "w"), indent=0)
    print("placed", sum(o["placed"] for o in out), "of", len(out))
    return out

def phase_bc(layout):
    world = os.path.join(WORKDIR, "rename_all.wld")
    s = base(); prepare(s)
    placed = [p for p in layout if p["placed"]]
    for k, p in enumerate(placed):
        s.callm2("idx.%d" % k, "static", "CreateChest", [("i32", p["left"]), ("i32", p["top"]), ("i32", -1)], ret="i32", static_type="Terraria.Chest")
    res, _ = run("wld_create", s); r = dict(res)
    for k, p in enumerate(placed): p["chest"] = r["idx.%d" % k]["ret"]
    # same world again: create (same indices), rename, save
    s = base(); prepare(s)
    for k, p in enumerate(placed):
        s.callm2("idx.%d" % k, "static", "CreateChest", [("i32", p["left"]), ("i32", p["top"]), ("i32", -1)], ret="i32", static_type="Terraria.Chest")
        arr = {21: "chestType", 467: "chestType2", 88: "dresserType"}[p["type"]]
        sf2reg(s, "Terraria.Lang", arr); regidx(s, p["frameX"] // (54 if p["type"] == 88 else 36))
        s.callm2("lang.%d" % k, "reg", "get_Value", [], ret="str")
        p["default"] = default_name(p); p["typed"] = typed_for(p, k)
        s.setf("player", "chest", "i32", p["chest"]); s.setf("player", "chestX", "i32", p["left"]); s.setf("player", "chestY", "i32", p["top"])
        s.setstr("Main", "npcChatText", p["typed"]); s.setstr("Main", "defaultChestName", p["default"]); s.setf("Main", "editChest", "bool", True)
        s.callm2("_sub", "static", "RenameChestSubmit", [("player", None)], static_type="Terraria.UI.ChestUI")
        chest_reg(s, p["chest"]); regf(s, "name"); s.callm2("name.%d" % k, "reg", "ToString", [], ret="str")
    s.setf("player", "chest", "i32", -1)
    s.callm2("savewld", "static", "SaveWorld", [("bool", False), ("bool", False), ("bool", False)], static_type="Terraria.IO.WorldFile")
    res, _ = run("wld_rename", s); r = dict(res)
    for k, p in enumerate(placed):
        assert r["idx.%d" % k]["ret"] == p["chest"], "chest index changed between runs"
        p["langValue"] = r["lang.%d" % k]["ret"]; p["nameAfterSubmit"] = r["name.%d" % k]["ret"]
    shutil.copyfile(WLD, world)
    # phase C: fresh process loads the saved copy
    names = reload_names(world, placed, "wld_reload")
    for p in placed: p["nameAfterReload"] = names[p["chest"]]
    json.dump(dict(world=os.path.relpath(world, os.path.join(HERE, "..")), containers=placed),
              open(os.path.join(HERE, "..", "results", "wld_saved.json"), "w"), indent=0, ensure_ascii=False)
    shutil.copyfile(world, os.path.join(HERE, "..", "results", "original_saved.wld"))
    bad = [p for p in placed if not (p["nameAfterSubmit"] == p["nameAfterReload"])]
    print("containers", len(placed), "reload mismatches", len(bad))

def reload_names(world, placed, tag):
    s = CStream(); setup_native(s, [], stand=2055, floor=296, world=world)
    for p in placed:
        chest_reg(s, p["chest"]); regf(s, "name"); s.callm2("n.%d" % p["chest"], "reg", "ToString", [], ret="str")
        chest_reg(s, p["chest"]); regf(s, "x"); s.callm2("x.%d" % p["chest"], "reg", "ToString", [], ret="str")
        chest_reg(s, p["chest"]); regf(s, "y"); s.callm2("y.%d" % p["chest"], "reg", "ToString", [], ret="str")
    res, _ = run(tag, s); r = dict(res)
    for p in placed:
        assert (int(r["x.%d" % p["chest"]]["ret"]), int(r["y.%d" % p["chest"]]["ret"])) == (p["left"], p["top"])
    return {p["chest"]: r["n.%d" % p["chest"]]["ret"] for p in placed}

def phase_d():
    saved = json.load(open(os.path.join(HERE, "..", "results", "wld_saved.json")))
    lean = json.load(open(os.path.join(HERE, "..", "results", "lean_written.json")))
    world = os.path.join(WORKDIR, "lean_written.wld")
    shutil.copyfile(os.path.join(HERE, "..", "results", "lean_written.wld"), world)
    names = reload_names(world, saved["containers"], "wld_lean_reload")
    out = [dict(chest=c["chest"], expected=lean["names"][str(c["chest"])], original=names[c["chest"]]) for c in saved["containers"]]
    json.dump(out, open(os.path.join(HERE, "..", "results", "lean_written_reload.json"), "w"), indent=0, ensure_ascii=False)
    print("lean-written names read back by the original:", sum(o["expected"] == o["original"] for o in out), "/", len(out))

if __name__ == "__main__":
    if sys.argv[1] == "abc": phase_bc(phase_a())
    else: phase_d()
