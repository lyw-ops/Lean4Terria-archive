#!/usr/bin/env python3
"""Removing personal-storage furniture with the copper pickaxe 3509, native frames on the seed42 copy (spawn meadow;
player moved to x 2057 / floor 296 so the pickaxe (tileBoost -1) reaches x 2052..2062). Per scenario: place the object
at (2060,295) as in bank/caseB.py (piggy bank on a Work Bench), fixture 7 Wood in the matching player bank slot 0,
select the pickaxe (Hotbar3), hold MouseLeft on the target cell up to 150 frames, then 60 idle frames (drop pickup).
-> work/rm_<scenario>.json, work/removal_summary.json"""
import sys
from banklib import *
BANKOF = {87: "bank", 346: "bank2", 3813: "bank3", 4076: "bank4"}
SCN = {"safe_corner_top_right": (346, (2061, 294)), "forge_corner_bottom_left": (3813, (2059, 295)),
       "vault_corner_top_right": (4076, (2061, 293)), "piggy_right_cell": (87, (2061, 294)),
       "piggy_support_bench": (87, (2060, 295)), "safe_support_floor": (346, (2060, 296)), "vault_support_floor": (4076, (2060, 296))}
def run(name, item, target):
    bank = BANKOF[item]
    inv = [(0, item, 1), (2, 3509, 1)] + ([(1, 36, 1)] if item == 87 else [])
    f = Session(inv, 2057, 296, (2056, 289, 2064, 297), "rm_" + name, chests=True, pre=lambda s: put(s, bank, 0, 9, 7))
    def w(s, p):
        item_field(s, bank, 0, "stack", p + "bank0"); s.getf(p + "chest", "player", "chest", "i32")
    for _ in range(10): f.tick("settle", extra=w)
    if item == 87:
        f.tick("select_bench", {"Hotbar2"}, extra=w)
        for _ in range(3): f.tick("idle", extra=w)
        for _ in range(12): f.tick("place_bench", {"MouseLeft"}, (2060, 295), extra=w)
        f.tick("select_piggy", {"Hotbar1"}, extra=w)
        for _ in range(3): f.tick("idle", extra=w)
    for _ in range(15): f.tick("place", {"MouseLeft"}, (2060, 294 if item == 87 else 295), extra=w)
    f.tick("select_pickaxe", {"Hotbar3"}, extra=w)
    for _ in range(3): f.tick("idle", extra=w)
    for _ in range(150): f.tick("pick", {"MouseLeft"}, target, extra=w)
    for _ in range(60): f.tick("collect", (), target, extra=w)
    box0, ticks = f.run()
    for tt in ticks:
        ex = tt.pop("extra"); tt["_b"] = int(ex["bank0"]["ret"])
    out = export(f.name, __doc__, (2056, 289, 2064, 297), box0, ticks, "work/rm_%s.json" % name)
    for t, tt in zip(out["ticks"], ticks): t["bank_slot0_wood"] = tt["_b"]
    json.dump(out, open("work/rm_%s.json" % name, "w"))
    ev = []
    hits = [t["t"] for t in out["ticks"] if t["phase"] == "pick" and t["rng_draws_players_stage"] > 3]
    for i, t in enumerate(out["ticks"]):
        ch = {k: v for k, v in t["tiles_changed"].items() if not (v[0].startswith(("2@", "0@", "3@")) and v[1].startswith(("2@", "0@")))}
        if ch or (i and t["inventory"] != out["ticks"][i - 1]["inventory"]) or (i and t["world_items"] != out["ticks"][i - 1]["world_items"]):
            ev.append(dict(t=t["t"], phase=t["phase"], tiles_changed=ch, inventory=[x[:3] for x in t["inventory"]], world_items=t["world_items"], bank_slot0_wood=t["bank_slot0_wood"]))
    return dict(item=item, bank=bank, target=target, pick_frames_with_extra_rng=hits[:12], events=ev, bank_slot0_wood_end=out["ticks"][-1]["bank_slot0_wood"])
SUM = {}
for n, (it, tg) in SCN.items():
    if len(sys.argv) > 1 and n not in sys.argv[1:]: continue
    SUM[n] = run(n, it, tg); print("==", n)
    for e in SUM[n]["events"]:
        if e["phase"] in ("pick", "collect"): print("   t%-3d %-8s %s inv=%s items=%s bank0=%d" % (e["t"], e["phase"], e["tiles_changed"], e["inventory"], e["world_items"], e["bank_slot0_wood"]))
json.dump(SUM, open("work/removal_summary.json", "w"), indent=1)
