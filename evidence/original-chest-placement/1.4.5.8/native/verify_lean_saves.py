#!/usr/bin/env python3
"""Vanilla 1.4.5.8 loads the worlds Lean wrote (lean/SaveCheck.lean): work/lean_add.wld and work/lean_delete.wld, each in a
fresh process (WorldGen.serverLoadWorldCallBack on a private copy). Reads loadFailed, FindChest at (2060,294) and (2053,294),
FindEmptyChest, and the filled chest's slots 0-3; compares with work/lean_save_expect.json -> work/lean_save_verify.json"""
import json, shutil
from chest_capture import *
exp = json.load(open("work/lean_save_expect.json")); out = {}; ok = True
for fn in ("lean_add.wld", "lean_delete.wld"):
    src = os.path.join(HERE, "work", fn); cp = os.path.join(HERE, "work", "verify_" + fn); shutil.copyfile(src, cp)
    s = CStream(); host_base(s, cp)
    s.gets("wfail", "Terraria.WorldGen", "loadFailed", "bool")
    s.callm2("fa", "static", "FindChest", [("i32", 2060), ("i32", 294)], ret="i32", static_type="Terraria.Chest")
    s.callm2("fb", "static", "FindChest", [("i32", 2053), ("i32", 294)], ret="i32", static_type="Terraria.Chest")
    s.callm2("free", "static", "FindEmptyChest", [("i32", 1), ("i32", 1), ("i32", 21), ("i32", 0), ("i32", 1), ("i32", 0)], ret="i32", static_type="Terraria.Chest")
    chest_dump(s, "B", 174, range(4))
    res, _ = run_named("verify_" + fn[:-4], s); r = dict(res)
    got = dict(loadFailed=r["wfail"], filled_slot=r["fb"]["ret"], new_slot=r["fa"]["ret"], first_free=r["free"]["ret"],
               slot174=parse_chest(res, "B"))
    e = exp[fn]
    items = [[x["slot"], x["type"], x["stack"], x["prefix"]] for x in got["slot174"]["items"]]
    good = (not got["loadFailed"]) and got["filled_slot"] == e["filled_slot"] and got["new_slot"] == e["new_slot"] and \
           got["first_free"] == e["first_free"] and items == exp["filled_items"]
    ok &= good; out[fn] = dict(got, expected=e, ok=good)
    print(fn, "OK" if good else "MISMATCH", got["filled_slot"], got["new_slot"], got["first_free"], items)
json.dump(out, open("work/lean_save_verify.json", "w"), indent=1)
print("vanilla reload of Lean-written worlds:", "OK" if ok else "FAILED")
