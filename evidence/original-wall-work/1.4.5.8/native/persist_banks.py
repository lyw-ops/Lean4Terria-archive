#!/usr/bin/env python3
"""Bank contents survive furniture removal in the character file (vanilla 1.4.5.8, three processes).
P0 create : new Classic player "RemovalProbe" (Main.rand seeded 1), Copper Pickaxe 3509 in slot 2, fixture contents in
            all four personal banks (vanilla netDefaults / stack / Prefix / favorited), PlayerFileData.CreateAndSave.
P1 remove : world copy work/R_world.wld + copy work/R_played.plr loaded via GetFileData/SetAsActive, player at x 2057 /
            floor 296, the meadow rubble pile cleared; native Player.Update frames remove, one after another, objects
            written as raw tiles at the same spot: Safe (pick its top-right cell), Defender's Forge (pick bottom-left),
            Void Vault (pick the dirt under its middle column), Piggy Bank on a Work Bench (pick the bench's left cell).
            Then Player.SavePlayer(Main.ActivePlayerFileData). The world is not saved.
P2 reload : fresh process, GetFileData(saved .plr): all four banks and the inventory; plrdecode.py on both files.
-> work/persist_banks.json"""
import os, json, shutil
from capture2 import *
import plrdecode
W = os.path.join(HERE, "work"); SRC = os.path.join(HERE, "source", "seed42_small.wld")
P0 = os.path.join(W, "R0_created.plr"); P1 = os.path.join(W, "R_played.plr"); W1 = os.path.join(W, "R_world.wld")
OUT = {}
for f in (P0, P1, W1):
    for ext in ("", ".bak", ".bak2"):
        if os.path.exists(f + ext): os.remove(f + ext)

# ---------- P0
s = CStream(); host_base(s); s.seed(1)
s.new_player(); s.setstr("player", "name", "RemovalProbe"); s.setf("player", "difficulty", "u8", 0); s.register(WHO)
for slot, it in ((0, 3507), (1, 3509), (2, 3506)): s.setinv(slot, it, 1); s.invprefix("start%d" % slot, slot, -1)
s.setinv(2, 3509, 1)
s.newinto("Terraria.Player+SavedPlayerDataWithAnnoyingRules", "player", "savedPerPlayerFieldsThatArentInThePlayerClass")
s.callm2("reset", "sfield", "ResetDataForNewPlayer", [("player", None)], static_type="Terraria.GameContent.Creative.CreativePowerManager", static_field="Instance")
put(s, "bank", 0, 9, 7); put_prefixed(s, "bank", 1, 3507, 1, tag="p1"); put(s, "bank", 2, 2, 25, fav=True)
put(s, "bank2", 0, 9, 5); put(s, "bank2", 39, 23, 11)
put(s, "bank3", 0, 9, 4); put(s, "bank3", 1, 8, 99)
put(s, "bank4", 0, 9, 1); put_prefixed(s, "bank4", 1, 3506, 38, fav=True, tag="p2"); put(s, "bank4", 2, 8, 99)
dump_all(s, "mem0")
s.callm2("create", "static", "CreateAndSave", [("player", None)], ret="reg", static_type="Terraria.IO.PlayerFileData")
s.callm2("path", "reg", "get_Path", [], ret="str")
res, _ = run_named("R0_create", s); r = dict(res)
shutil.copyfile(r["path"]["ret"], P0)
OUT["P0"] = dict(in_memory=parse_all(res, "mem0"), sha256=sha(P0))

# ---------- P1
shutil.copyfile(P0, P1); shutil.copyfile(SRC, W1); os.chmod(W1, 0o644); os.chmod(P1, 0o644)
def loader(s):
    load_plr_as_local(s, W1, P1); teleport(s, 2057, 296)
    for x in range(2057, 2060):
        for y in (294, 295): s.tile(dict(x=x, y=y, type=0, active=False))
f = Session([], None, None, BOX, "R1_remove", chests=True, loader=loader)
STAGES = [("safe", SAFE(2060, 294), (2061, 294)), ("forge", FORGE(2059, 292), (2059, 295)),
          ("vault", VAULT(2059, 293), (2060, 296)), ("piggy_on_bench", BENCH(2060, 295) + PIGGY(2060, 294), (2060, 295))]
def watch(s, p):
    for b in BANKS: item_field(s, b, 0, "stack", p + b)
plan = []
for _ in range(10): f.tick("settle", extra=watch); plan.append("settle")
f.tick("select_pickaxe", {"Hotbar3"}, extra=watch); plan.append("select")
dump_all(f.s, "mem1a")      # banks as loaded from the P0 file, before any removal
for name, cells, target in STAGES:
    for x, y, t, fx, fy in cells: f.s.tile(dict(x=x, y=y, type=t, frameX=fx, frameY=fy))
    if name == "piggy_on_bench":
        f.s.tile(dict(x=2060, y=296, type=0)); f.s.tile(dict(x=2061, y=296, type=0))     # floor back under the bench
    for _ in range(3): f.tick("idle_" + name, extra=watch); plan.append("idle_" + name)
    for _ in range(50): f.tick("pick_" + name, {"MouseLeft"}, target, extra=watch); plan.append("pick_" + name)
    for _ in range(40): f.tick("collect_" + name, (), target, extra=watch); plan.append("collect_" + name)
dump_all(f.s, "mem1"); save_active_player(f.s)
box0, ticks = f.run()
events = []
for t in ticks:
    if t["phase"].startswith("pick") and (t["items_after_players"] or any(v for v in [])):
        pass
prev_items = []
for i, t in enumerate(ticks):
    it = [(d["slot"], d["type"], d["stack"]) for d in t["items_after_players"]]
    if it != prev_items: events.append(dict(t=i + 1, phase=t["phase"], world_items=it, inventory=[x[:3] for x in t["inv"]]))
    prev_items = it
OUT["P1"] = dict(events=events, in_memory_before=parse_all(f.res, "mem1a"), in_memory_after=parse_all(f.res, "mem1"), plr_sha256=sha(P1),
                 bank_slot0_per_stage={st: [int(t["extra"]["%s" % b]["ret"]) for b in BANKS] for st in ("safe", "forge", "vault", "piggy_on_bench")
                                       for t in [next(tt for tt in ticks if tt["phase"] == "collect_" + st)]})

# ---------- P2
s = CStream(); host_base(s, W1)
s.callm2("gf", "static", "GetFileData", [("str", P1), ("bool", False)], ret="reg", static_type="Terraria.Player")
s.callm2("lp", "reg", "get_Player", [], ret="player"); s.register(WHO)
dump_all(s, "re")
res, _ = run_named("R2_reload", s)
OUT["P2"] = dict(reloaded=parse_all(res, "re"))
for k, p in (("P0", P0), ("P1", P1)):
    o = plrdecode.parse(plrdecode.decrypt(p))
    OUT["decode_" + k] = {b: [dict(slot=i, **x) for i, x in enumerate(o[b]) if x["type"]] for b in BANKS}
OUT["banks_equal_P1_before_after_removal"] = {b: OUT["P1"]["in_memory_before"][b] == OUT["P1"]["in_memory_after"][b] for b in BANKS}
OUT["banks_equal_P1_after_P2_reload"] = {b: OUT["P1"]["in_memory_after"][b] == OUT["P2"]["reloaded"][b] for b in BANKS}
OUT["banks_equal_P0_P2"] = {b: OUT["P0"]["in_memory"][b] == OUT["P2"]["reloaded"][b] for b in BANKS}
# vanilla Player.Serialize writes favorites only for bank4 (banks round); compare bank..bank3 without the flag
nofav = lambda v: [{k: x for k, x in e.items() if k != "favorited"} for e in v]
OUT["banks_equal_P0_P2_ignoring_unsaved_favorites"] = {b: (nofav(OUT["P0"]["in_memory"][b]) == nofav(OUT["P2"]["reloaded"][b])) if b != "bank4"
                                                       else OUT["P0"]["in_memory"][b] == OUT["P2"]["reloaded"][b] for b in BANKS}
OUT["bank_diff_P0_P2"] = [[a, c] for a, c in zip(OUT["P0"]["in_memory"]["bank"], OUT["P2"]["reloaded"]["bank"]) if a != c]
OUT["banks_equal_decode_P0_P1"] = {b: OUT["decode_P0"][b] == OUT["decode_P1"][b] for b in BANKS}
OUT["removed_items_in_inventory_after"] = [x for x in OUT["P2"]["reloaded"]["inventory"] if x["type"] in (346, 3813, 4076, 87, 36, 2)]
json.dump(OUT, open(os.path.join(W, "persist_banks.json"), "w"), indent=1, default=str)
for e in OUT["P1"]["events"]: print("  t%-3d %-22s items=%s inv=%s" % (e["t"], e["phase"], e["world_items"], e["inventory"]))
print("bank slot 0 stacks per stage", OUT["P1"]["bank_slot0_per_stage"])
print("P1 banks before == after removal (in memory):", OUT["banks_equal_P1_before_after_removal"])
print("P1 after removal == P2 vanilla reload of the saved file:", OUT["banks_equal_P1_after_P2_reload"])
print("P0 == P2 (vanilla reload):", OUT["banks_equal_P0_P2"], "diff", OUT["bank_diff_P0_P2"])
print("P0 == P2 ignoring the favorites vanilla does not save for bank..bank3:", OUT["banks_equal_P0_P2_ignoring_unsaved_favorites"])
print("P0 == P1 (plrdecode):", OUT["banks_equal_decode_P0_P1"])
print("removed furniture items now in the inventory:", [(x["slot"], x["type"], x["stack"]) for x in OUT["removed_items_in_inventory_after"]])
