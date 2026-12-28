#!/usr/bin/env python3
"""Run ItemSorting cases on vanilla 1.4.5.8 and record every slot before and after.
usage: sort_cases.py <cases.json> <results.json>
A case: {"name", "kind": "chest"|"inventory", "holder": "bank".."bank4" or a Main.chest index (chest kind),
         "multipliers": [melee, ranged, magic, minion], "slots": [[slot, type, stack, prefix, favorite], ...]}
prefix -1 asks Item.Prefix(-1) for a random valid prefix; the recorded "before" holds what the game applied.
chest: player.chest = holder code (bank -2, bank2 -3, bank3 -4, bank4 -5, or the chest index), then
       ItemSorting.SortChest() (the Sort Items button's handler, ChestUI button 4).
inventory: player.inventory slots 0-57 set, then ItemSorting.SortInventory() (the inventory Sort button)."""
import sys, json, struct
from sortlib import *
CODE = {"bank": -2, "bank2": -3, "bank3": -4, "bank4": -5}

def slot_reg(s, holder, k):
    if holder == "inventory": player_reg(s); regf(s, "inventory"); regidx(s, k)
    elif isinstance(holder, int): chest_item_reg(s, holder, k)
    else: player_reg(s); regf(s, holder); regf(s, "item"); regidx(s, k)

def put_slot(s, holder, k, typ, stack, prefix, fav):
    slot_reg(s, holder, k); s.callm2("_nd", "reg", "netDefaults", [("i32", typ)])
    if prefix: slot_reg(s, holder, k); s.callm2("_pf", "reg", "Prefix", [("i32", prefix)], ret="bool")
    slot_reg(s, holder, k); regsetf(s, "stack", "i32", stack)
    slot_reg(s, holder, k); regsetf(s, "favorited", "bool", bool(fav))

def dump(s, tag, holder, n):
    for k in range(n):
        for f in ("type", "stack", "prefix", "favorited"):
            slot_reg(s, holder, k); regf(s, f); s.callm2("%s.%d.%s" % (tag, k, f), "reg", "ToString", [], ret="str")

def parse(r, tag, n):
    out = []
    for k in range(n):
        g = lambda f: r["%s.%d.%s" % (tag, k, f)]["ret"]
        t, st, pre, fav = int(g("type")), int(g("stack")), int(g("prefix")), g("favorited") == "True"
        if t or st: out.append([k, t, st, pre, int(fav)])
    return out

def run_batch(name, cases):
    s = base()
    for i, c in enumerate(cases):
        m = c.get("multipliers") or [1.0, 1.0, 1.0, 1.0]
        for f, v in zip(("meleeDamage", "rangedDamage", "magicDamage", "minionDamage"), m): s.setf("player", f, "f32", float(v))
        holder = "inventory" if c["kind"] == "inventory" else c["holder"]
        n = 58 if c["kind"] == "inventory" else 40
        filled = {a[0]: a for a in c["slots"]}
        for k in range(n):
            a = filled.get(k)
            put_slot(s, holder, k, *(a[1:5] if a else (0, 0, 0, False)))
        if c["kind"] == "inventory": s.setinv(58, 0, 0)
        s.clear_items()
        dump(s, "c%d.before" % i, holder, n)
        if c["kind"] == "inventory":
            s.setf("player", "chest", "i32", -1)
            s.callm2("c%d.call" % i, "static", "SortInventory", [], static_type="Terraria.UI.ItemSorting")
        else:
            s.setf("player", "chest", "i32", CODE.get(holder, holder))
            s.callm2("c%d.call" % i, "static", "SortChest", [], static_type="Terraria.UI.ItemSorting")
        dump(s, "c%d.after" % i, holder, n)
        if c["kind"] == "inventory": s.items("c%d.drops" % i)
    res, log = run(name, s); r = dict(res)
    out = []
    for i, c in enumerate(cases):
        n = 58 if c["kind"] == "inventory" else 40
        o = dict(name=c["name"], kind=c["kind"], holder=c.get("holder"), multipliers=c.get("multipliers") or [1.0, 1.0, 1.0, 1.0],
                 size=n, before=parse(r, "c%d.before" % i, n), after=parse(r, "c%d.after" % i, n))
        if c["kind"] == "inventory": o["drops"] = [[x["type"], x["stack"]] for x in r["c%d.drops" % i]]
        out.append(o)
    return out

if __name__ == "__main__":
    cases = json.load(open(sys.argv[1])); out = []
    B = int(os.environ.get("BATCH", "120"))
    for b in range(0, len(cases), B):
        out += run_batch("sort_%s_%d" % (os.path.splitext(os.path.basename(sys.argv[1]))[0], b // B), cases[b:b + B])
        print("batch", b // B, "done", len(out), flush=True)
    json.dump(out, open(sys.argv[2], "w"), indent=0)
    print("cases", len(out))
