#!/usr/bin/env python3
"""Differential replay generator: ../traces/<scenario>.json (vanilla 1.4.5.8) -> <Out>.lean, which runs
Lean4Terria.OriginalBankProjectiles frame by frame and compares bit patterns with the vanilla snapshots.
Inputs taken from the trace: held keys, mouse pixel, player position/direction (player physics is not part of the
module), the selected item, the item timing on frames whose item is not a summoner, fixtures (disableVoidBag,
timeLeft), and native tile right-clicks on the Void Vault tile (OriginalBanks/Session territory).
usage: gen_replay.py <Out> <scenario> ...   (scenario '@craft' adds the crafting-visibility cases)"""
import json, os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TR = os.path.join(HERE, "..", "traces")
SUMMONERS = {4131, 5325, 3213, 5098}
KIND = {734: ".voidLens", 525: ".moneyTrough", 960: ".chester"}
def fbits(x): return struct.unpack("<I", struct.pack("<f", x))[0]
def lb(b): return "true" if b else "false"
def li(x): return "(%d)" % x
# fixtures in capture_voidlens.py, by (scenario, phase): applied after Player.Update (Session 'extra' hook)
FIX = {("eb_buff_removed", "clear"): dict(clearBuff=True), ("vl_disabled", "rclick"): dict(disable=0), ("vl_expire_while_open", "set_timeleft"): dict(timeLeft=3), ("mt_expire_while_open", "set_timeleft"): dict(timeLeft=3)}

def mouse_px(m):
    if m is None: return (0, 0)
    if m[0] == "px": return (m[1], m[2])
    return (m[0] * 16 + 8, m[1] * 16 + 8)

def scenario(name):
    d = json.load(open(os.path.join(TR, name + ".json")))
    inv0 = {k: t for k, t, n in d["items"]}
    rows, exps = [], []
    disable = -1
    for f in d["frames"]:
        fx = FIX.get((name, f["phase"]), {})
        if "disable" in fx: disable = fx["disable"]
        keys = set(f["keys"]); mx, my = mouse_px(f["mouse"]); pl = f["player"]
        inv = {i: t for i, t, n, p in f["inventory"]}
        sel = inv.get(f["selectedItem"], 0)
        # the item used this frame: the snapshot inventory is after Player.Update (a placed tile is gone); use the
        # starting inventory for a slot emptied by placement
        if sel == 0: sel = inv0.get(f["selectedItem"], 0)
        rows.append("{ left := %s, right := %s, mx := %d, my := %d, px := 0x%08x, py := 0x%08x, vx := 0x%s, vy := 0x%s, dir := %s, sel := %d, anim := %d, time := %d, disable := %s, tileClick := %s, setTimeLeft := %s, clearBuff := %s }" % (
            lb("MouseLeft" in keys), lb("MouseRight" in keys), mx, my, fbits(pl["position"][0]), fbits(pl["position"][1]), pl["velocity_bits"][0], pl["velocity_bits"][1], li(pl["direction"]),
            sel, pl["itemAnimation"], pl["itemTime"], li(disable), lb(f["phase"].startswith("rclick_tile")),
            ("some %d" % fx["timeLeft"]) if "timeLeft" in fx else "none", lb(fx.get("clearBuff", False))))
        slots = []
        for s, p in sorted(f["projectiles"].items(), key=lambda kv: int(kv[0])):
            if p["type"] == 0: continue
            slots.append("(%s, %s, 0x%s, 0x%s, 0x%s, 0x%s, %d, %d, %d, %d, %s, %s)" % (s, lb(p["active"]), *p["position_bits"], *p["velocity_bits"],
                         p["alpha"], p["timeLeft"], p["frame"], p["frameCounter"], li(p["direction"]), li(p["spriteDirection"])))
        extras = ["(%s, 0x%s, 0x%s, 0x%s, 0x%s, %s)" % (s, p["rotation_bits"], p["ai_bits"][0], p["localAI_bits"][0], p["localAI_bits"][1], lb(p["tileCollide"]))
                  for s, p in sorted(f["projectiles"].items(), key=lambda kv: int(kv[0])) if p["type"] == 960]
        exps.append("{ chest := %s, anim := %d, time := %d, inv := %s, slots := #[%s], extras := #[%s] }" % (li(pl["chest"]), pl["itemAnimation"], pl["itemTime"], lb(f["playerInventory"]), ", ".join(slots), ", ".join(extras)))
    interact = "#[%s]" % ", ".join(str(i) for i, _ in d["interact"])
    tile_chest = -2 if name.startswith("mt_") else -5
    inject = False      # Chester runs its own aiStyle 26 now
    tiles = "#[%s]" % ", ".join("(%d, %d, %d, %s, %d)" % (t["x"], t["y"], t["type"], lb(t.get("halfBrick", False)), t.get("slope", 0)) for t in d.get("tiles", []))
    return "{ name := %s, interact := %s, tileChest := %s, inject := %s, tiles := %s,\n    frames := #[\n      %s],\n    expected := #[\n      %s] }" % (
        json.dumps(name), interact, li(tile_chest), lb(inject), tiles, ",\n      ".join(rows), ",\n      ".join(exps))

def craft(prefix, kind, INV):
    S = json.load(open(os.path.join(TR, prefix + "_craft_visibility_summary.json")))
    out = []
    for n, st in S["steps"].items():
        inv = ", ".join("(%d, %d, %d)" % (k, t, c) for k, (t, c) in INV[n].items())
        banks = [c["index"] for c in st["recipe_chests"] if c["bankChest"]]
        out.append("{ name := %s, kind := %s, px := 0x%08x, py := 0x%08x, qx := 0x%08x, qy := 0x%08x, inv := #[%s], banks := #[%s] }" % (
            json.dumps(prefix + "/" + n), kind, fbits(st["player_position"][0]), fbits(st["player_position"][1]),
            fbits(st["portal_position_before_call"][0]), fbits(st["portal_position_before_call"][1]), inv,
            ", ".join(li(b) for b in banks)))
    return out
VL_INV = {"open_bag": {0: (4131, 1)}, "no_bag": {}, "closed_bag_slot0": {0: (5325, 1)}, "closed_bag_slot57": {57: (5325, 1)},
          "closed_bag_stack0_slot0": {0: (5325, 0)}, "closed_and_open_bag": {0: (4131, 1), 1: (5325, 1)}, "no_bag_again": {},
          "edge_right_in": {}, "edge_right_out": {}, "edge_left_in": {}, "edge_left_out": {}, "edge_up_in": {}, "edge_up_out": {},
          "open_bag_far": {0: (4131, 1)}}
MT_INV = {"trough_no_bag": {}, "trough_closed_bag": {0: (5325, 1)}, "trough_open_bag": {0: (4131, 1)}, "trough_edge_right_in": {},
          "trough_edge_right_out": {}, "trough_edge_up_in": {}, "trough_edge_up_out": {}}

out_name, names = sys.argv[1], sys.argv[2:]
scen = [scenario(n) for n in names if n != "@craft"]
crafts = (craft("vl", ".voidLens", VL_INV) + craft("mt", ".moneyTrough", MT_INV)) if "@craft" in names else []
src = open(os.path.join(HERE, "ReplayCore.lean")).read()
defs = "".join("set_option maxRecDepth 100000 in\ndef scenario%d : Scenario :=\n  %s\n\n" % (k, sc) for k, sc in enumerate(scen))
defs += "def scenarios : Array Scenario := #[%s]\n" % ", ".join("scenario%d" % k for k in range(len(scen)))
src = src.replace("/-SCENARIOS-/", defs).replace("/-CRAFT-/", ",\n  ".join(crafts))
open(os.path.join(HERE, out_name + ".lean"), "w").write(src)
print(out_name, len(scen), "scenarios", len(crafts), "craft cases")
