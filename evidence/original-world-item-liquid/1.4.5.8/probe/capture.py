#!/usr/bin/env python3
"""Native input traces for the bank projectiles (vanilla 1.4.5.8, seed42 copy, spawn meadow, player 1 at x 2055 /
floor 296, independent HOME). Per frame (vanilla order): UpdatePlayers (Player.Update: ItemCheck -> ItemCheck_Shoot ->
Projectile.NewProjectile; HandleBeingInChestRange) -> UpdateProjectiles (Main.UpdateWorld_Projectiles) -> UpdateItems
-> draw (DoDraw: mouseInterface/lastMouseInterface = false, Main.mouseRight/mouseRightRelease, DrawProjDirect ->
Main.TryInteractingWithVoidLens / TryInteractingWithMoneyTrough for the projectile slots in Session.interact).
Client stand-ins: MapHelper, BestiaryUI placeholder, Lighting.Initialize (AddLight/VoidLensHelper), interface logic 3.
usage: capture.py <scenario> ...   -> ../traces/<scenario>.json"""
import sys, os, json
from projlib import *
TR = os.path.join(HERE, "..", "traces"); os.makedirs(TR, exist_ok=True)
PL = [("position", "vec2"), ("velocity", "vec2"), ("direction", "i32"), ("chest", "i32"), ("chestX", "i32"), ("chestY", "i32"),
      ("itemAnimation", "i32"), ("itemTime", "i32"), ("disableVoidBag", "i32")]
def snapshot(slots):
    def f(s, p):
        for i in slots: proj_snap(s, "%sp%d" % (p, i), i)
        for name, kind in PL:
            s.getf(p + "pl." + name, "player", name, kind)
        s.gets(p + "pinv", "Terraria.Main", "playerInventory", "bool")
        s.callm2(p + "vv", "player", "get_IsVoidVaultEnabled", [], ret="bool")
    return f

def run(name, items, script, slots=(0, 1), interact=(), stand=2055, floor=296, pre=None, doc="", meta=None):
    f = Session(items, stand, floor, (2050, 286, 2064, 297), "cap_" + name, chests=True, pre=pre)
    f.proj_update = True; f.interact = list(interact)
    snap = snapshot(slots)
    for step in script:
        phase, keys, mouse, n = step[:4]
        hook = step[4] if len(step) > 4 else None
        for _ in range(n):
            f.tick(phase, keys, mouse, after_proj=snap, extra=hook)
    box0, ticks = f.run()
    frames = []
    for k, t in enumerate(ticks):
        a = t.get("after_proj", {})
        fr = dict(t=k + 1, phase=t["phase"], keys=t["keys"], mouse=t["mouse_tile"], inventory=t["inv"], selectedItem=t["selectedItem"],
                  player={n: (list(a["pl." + n]) if isinstance(a["pl." + n], tuple) else a["pl." + n]) for n, _ in PL},
                  playerInventory=a["pinv"], voidVaultEnabled=a["vv"]["ret"], draw_try=t.get("draw", {}),
                  rng_draws_players_stage=t["rng_draws_players_stage"])
        if "extra" in t: fr["direct_calls"] = {k: (list(v) if isinstance(v, tuple) else v) for k, v in t["extra"].items()}
        fr["player"]["position_bits"] = ["%08x" % bits(x) for x in fr["player"]["position"]]
        fr["player"]["velocity_bits"] = ["%08x" % bits(x) for x in fr["player"]["velocity"]]
        fr["projectiles"] = {str(i): parse_proj(a, "p%d" % i) for i in slots}
        frames.append(fr)
    out = dict(format="lean4terria-bank-projectile-trace-v1", scenario=name, doc=doc, items=items, stand=[stand, floor],
               interact=list(interact), frame_order=__doc__, frames=frames, **(meta or {}))
    json.dump(out, open(os.path.join(TR, name + ".json"), "w"))
    return out

def show(out, every=1, slot="0"):
    print("==", out["scenario"], len(out["frames"]), "frames")
    prev = None
    for fr in out["frames"]:
        p = fr["projectiles"][slot]; pl = fr["player"]
        key = (p["active"], p["type"], fr["player"]["chest"], fr["playerInventory"], json.dumps(fr["draw_try"]), fr["phase"])
        if key != prev or fr["t"] % every == 0:
            print("  t%-3d %-12s proj(%s %d pos=%s vel=%s a=%d tl=%d fr=%d/%d ai=%s) chest=%d inv=%s try=%s pl=%s" % (
                fr["t"], fr["phase"], p["active"], p["type"], [round(v, 3) for v in p["position"]], [round(v, 4) for v in p["velocity"]],
                p["alpha"], p["timeLeft"], p["frame"], p["frameCounter"], [round(v, 3) for v in p["ai"][:2]], pl["chest"], fr["playerInventory"], fr["draw_try"], [round(v, 2) for v in pl["position"]]))
        prev = key
