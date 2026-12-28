#!/usr/bin/env python3
"""Case A: personal storage in a vanilla .plr + mixed-source crafting, saved and re-read in separate processes.
P0 create  (no world): new Player "BankProbe", Classic, starter tools (Main.rand seeded 1, Prefix(-1) like the UI);
           fixture contents through vanilla API (netDefaults / stack / Prefix(id) / favorited):
             inventory  3: Void Bag 4131 (open bag)   20: Wood x2 favorited
             bank  (piggy)        0: Wood x1   1: Copper Shortsword 3507 Prefix(PFX_SWORD)   2: Dirt x25 favorited
             bank2 (safe)         0: Wood x5   1: Copper Pickaxe 3509 Prefix(15)
             bank3 (def. forge)   0: Wood x4   1: Gel 23 x7
             bank4 (void vault)   0: Wood x1   1: Copper Axe 3506 Prefix(38) favorited   2: Torch 8 x99
           PlayerFileData.CreateAndSave -> work/A0_created.plr
P1 craft   : world copy work/A_world.wld + copy work/A_played.plr loaded via GetFileData/SetAsActive; dungeon room x 3213 /
           floor 604 (see dungeon.py); world fixtures: piggy bank tile (3223,603) raw write; chest 8 unlocked
           (downedPlantBoss + Chest.Unlock) with Wood x3; dresser 21 Wood x2 (opened by native right-click);
           dresser 24 Wood x2. No safe / forge / void-vault tile anywhere near.
           Native frames: open dresser 21, craft Work Bench (10 wood) in the UI, close the inventory;
           then Player.SavePlayer(Main.ActivePlayerFileData) and WorldFile.SaveWorld.
P2 reload  : fresh process: load the saved world + GetFileData(saved .plr): inventory, all four banks, IsVoidVaultEnabled,
           chests 8/21/24. Independent: plrdecode.py on both .plr, chestcodec.py on the world.  -> work/caseA.json"""
import sys, subprocess
from banklib import *
import chestcodec, plrdecode
W = os.path.join(HERE, "work"); SRC = os.path.join(HERE, "source", "seed42_small.wld")
P0 = os.path.join(W, "A0_created.plr"); P1 = os.path.join(W, "A_played.plr"); W1 = os.path.join(W, "A_world.wld")
PFX_SWORD = 1
OUT = {}

# ---------- P0 create
for f in (P0, P1, W1):
    for ext in ("", ".bak", ".bak2"):
        if os.path.exists(f + ext): os.remove(f + ext)
s = CStream(); host_base(s); s.seed(1)
s.new_player(); s.setstr("player", "name", "BankProbe"); s.setf("player", "difficulty", "u8", 0); s.register(WHO)
for slot, it in ((0, 3507), (1, 3509), (2, 3506)): s.setinv(slot, it, 1); s.invprefix("start%d" % slot, slot, -1)
s.newinto("Terraria.Player+SavedPlayerDataWithAnnoyingRules", "player", "savedPerPlayerFieldsThatArentInThePlayerClass")
s.callm2("reset", "sfield", "ResetDataForNewPlayer", [("player", None)], static_type="Terraria.GameContent.Creative.CreativePowerManager", static_field="Instance")
s.setinv(3, 4131, 1); s.setinv(20, 9, 2)
player_reg(s); regf(s, "inventory"); regidx(s, 20); regsetf(s, "favorited", "bool", True)
put(s, "bank", 0, 9, 1); put_prefixed(s, "bank", 1, 3507, PFX_SWORD, tag="p_sword"); put(s, "bank", 2, 2, 25, fav=True)
put(s, "bank2", 0, 9, 5); put_prefixed(s, "bank2", 1, 3509, 15, tag="p_pick")
put(s, "bank3", 0, 9, 4); put(s, "bank3", 1, 23, 7)
put(s, "bank4", 0, 9, 1); put_prefixed(s, "bank4", 1, 3506, 38, fav=True, tag="p_axe"); put(s, "bank4", 2, 8, 99)
dump_all(s, "mem0")
s.callm2("create", "static", "CreateAndSave", [("player", None)], ret="reg", static_type="Terraria.IO.PlayerFileData")
s.callm2("path", "reg", "get_Path", [], ret="str")
res, _ = run_named("A0_create", s); r = dict(res)
shutil.copyfile(r["path"]["ret"], P0)
OUT["P0"] = dict(prefix_calls={k: r[k]["ret"] for k in ("p_sword", "p_pick", "p_axe")}, starter_prefix_rolls={k: r[k] for k in ("start0", "start1", "start2")},
                 in_memory=parse_all(res, "mem0"), saved_to=r["path"]["ret"], file=os.path.basename(P0), sha256=sha(P0))

# ---------- P1 craft + save
shutil.copyfile(P0, P1); shutil.copyfile(SRC, W1); os.chmod(W1, 0o644); os.chmod(P1, 0o644)
def fixtures(s):
    raw_piggy(s, 3223, 603)
    sets(s, "Terraria.NPC", "downedPlantBoss", "bool", True); unlock(s, 8, "unlock8"); put(s, 8, 10, 9, 3)
    put(s, 21, 4, 9, 2); put(s, 24, 0, 9, 2)
def loader(s):
    load_plr_as_local(s, W1, P1); teleport(s, 3213, 604)
WATCH = [("inv20", "inventory", 20), ("bank_0", "bank", 0), ("bank2_0", "bank2", 0), ("bank3_0", "bank3", 0), ("bank4_0", "bank4", 0),
         ("d21_4", 21, 4), ("c8_10", 8, 10), ("d24_0", 24, 0)]
def watch(s, p):
    for tag, holder, slot in WATCH:
        if isinstance(holder, int): chest_item_reg(s, holder, slot); regf(s, "stack"); s.callm2(p + tag, "reg", "ToString", [], ret="str")
        else: item_field(s, holder, slot, "stack", p + tag)
    s.getf(p + "chest", "player", "chest", "i32"); recipe_chests(s, p + "rc", collect=False)

def build(idx):
    f = Session([], None, None, (3196, 598, 3228, 606), "A1_craft", chests=True, pre=fixtures, loader=loader)
    for _ in range(10): f.tick("settle", extra=watch)
    f.tick("hover_dresser", (), (3218, 602), extra=watch); f.tick("right_click_dresser", {"MouseRight"}, (3218, 602), extra=watch)
    for _ in range(4): f.tick("chest_open", (), (3218, 602), inventory_ui=True, extra=watch)
    first = len(f.plan) + 1
    for _ in range(2): f.tick("hover_1014", (), craft_hover=idx, inventory_ui=True, extra=watch)
    f.tick("click_1014", {"MouseLeft"}, craft_hover=idx, inventory_ui=True, extra=watch)
    for _ in range(3): f.tick("release", (), craft_hover=idx, inventory_ui=True, extra=watch)
    f.tick("click_1014", {"MouseLeft"}, craft_hover=idx, inventory_ui=True, extra=watch)
    for _ in range(3): f.tick("release", (), craft_hover=idx, inventory_ui=True, extra=watch)
    f.tick("close_inventory", {"Inventory"}, extra=watch)
    for _ in range(4): f.tick("closed", extra=watch)
    dump_all(f.s, "mem1"); save_active_player(f.s); save_world(f.s)
    return f, first
idx = 0
for _ in range(3):
    shutil.copyfile(P0, P1); shutil.copyfile(SRC, W1)
    for ext in (".bak", ".bak2"):
        for b in (P1, W1):
            if os.path.exists(b + ext): os.remove(b + ext)
    f, first = build(idx); box0, ticks = f.run()
    avail = ticks[first - 2]["availableRecipe"]; new = avail.index(1014) if 1014 in avail else None
    if new == idx: break
    idx = new
out = export(f.name, __doc__, (3196, 598, 3228, 606), box0, [dict(t, extra={}) for t in ticks], os.path.join(W, "caseA_frames.json"))
for t, tt in zip(out["ticks"], ticks):
    ex = tt["extra"]; t["sources"] = {k: int(ex[k]["ret"]) for k, _, _ in WATCH}; t["player_chest"] = ex["chest"]; t["recipe_chests"] = [c["index"] for c in ex["rc"]]
    del t["extra"]
bad = [t["t"] for t, pl in zip(out["ticks"], f.plan) if pl["inventory_ui"] and not t["playerInventory"]]
assert not bad, bad
json.dump(out, open(os.path.join(W, "caseA_frames.json"), "w"))
OUT["P1"] = dict(list_index_of_1014=idx, in_memory_after_craft=parse_all(f.res, "mem1"),
                 frames=[dict(t=t["t"], phase=t["phase"], chest=t["player_chest"], recipe_chests=t["recipe_chests"], sources=t["sources"], mouse=t["mouseItem_after_draw"])
                         for i, t in enumerate(out["ticks"]) if i == 0 or t["sources"] != out["ticks"][i - 1]["sources"] or t["player_chest"] != out["ticks"][i - 1]["player_chest"]],
                 plr_sha256=sha(P1), world_sha256=sha(W1), plr_bak_equals_P0=sha(P1 + ".bak") == sha(P0) if os.path.exists(P1 + ".bak") else None)

# ---------- P2 reload in a fresh process
s = CStream(); host_base(s, W1)
s.gets("wfail", "Terraria.WorldGen", "loadFailed", "bool")
s.callm2("gf", "static", "GetFileData", [("str", P1), ("bool", False)], ret="reg", static_type="Terraria.Player")
s.callm2("st", "reg", "get_Path", [], ret="str")
s.callm2("lp", "reg", "get_Player", [], ret="player"); s.register(WHO)
dump_all(s, "re")
for cid in (8, 21, 24): chest_dump(s, "ch%d" % cid, cid)
res, _ = run_named("A2_reload", s); r = dict(res)
OUT["P2"] = dict(world_loadFailed=r["wfail"], player_file=r["st"]["ret"], reloaded=parse_all(res, "re"),
                 chests={cid: parse_chest(res, "ch%d" % cid) for cid in (8, 21, 24)})

# ---------- independent decoders
for k, p in (("P0", P0), ("P1", P1)):
    o = plrdecode.parse(plrdecode.decrypt(p))
    OUT["decode_" + k] = dict(offsets=o["offsets"], voidVaultInfo=o["voidVaultInfo"],
                              inventory=[dict(slot=i, **x) for i, x in enumerate(o["inventory"]) if x["type"]],
                              **{b: [dict(slot=i, **x) for i, x in enumerate(o[b]) if x["type"]] for b in BANKS})
wj, _ = chestcodec.decode_file(W1)
OUT["decode_world_chests"] = {c["file_index"]: c["items"] for c in wj["chests"] if c["file_index"] in (8, 21, 24)}
json.dump(OUT, open(os.path.join(W, "caseA.json"), "w"), indent=1, default=str)

def short(o): return {k: [(x["slot"], x["type"], x["stack"], x["prefix"], int(x.get("favorited", False))) for x in v] if isinstance(v, list) else v for k, v in o.items()}
print("P0 prefix calls", OUT["P0"]["prefix_calls"]); print("P0 mem", short(OUT["P0"]["in_memory"]))
print("P0 decoded", short({k: v for k, v in OUT["decode_P0"].items() if k in BANKS or k in ("inventory", "voidVaultInfo")}))
for fr in OUT["P1"]["frames"]: print("  t%-3d %-18s chest=%d rc=%s %s mouse=%s" % (fr["t"], fr["phase"], fr["chest"], fr["recipe_chests"], fr["sources"], fr["mouse"]))
print("P1 mem", short(OUT["P1"]["in_memory_after_craft"]))
print("P2 reloaded", short(OUT["P2"]["reloaded"]))
print("P1 decoded", short({k: v for k, v in OUT["decode_P1"].items() if k in BANKS or k in ("inventory", "voidVaultInfo")}))
print("P2 chests", {k: [(x["slot"], x["type"], x["stack"]) for x in v["items"]] for k, v in OUT["P2"]["chests"].items()})
print("world codec", {k: [(x["slot"], x["type"], x["stack"]) for x in v] for k, v in OUT["decode_world_chests"].items()})
print("bak==P0", OUT["P1"]["plr_bak_equals_P0"], "world loadFailed", OUT["P2"]["world_loadFailed"])
