#!/usr/bin/env python3
"""Copper Shortsword (3507) and Wooden Sword (24) normal left-click use, vanilla 1.4.5.8 native Player.Update frames.
Private world copy work/melee_world.wld (seed42_small.wld); local player 1 at x 2057 / floor 296.  Before the first frame
x 2036-2078 / y 278-295 is cleared to air (no walls), rows 296-297 are dirt, and every Main.npc slot is deactivated.  Weapon in hotbar slot 1 (no prefix).
Frame order and recorded fields: meleelib.MeleeSession (player after Update, the melee hitbox, projectile slots 0-2 after
UpdatePlayers and after UpdateProjectiles, the three RNG streams).  Mouse positions are world pixels (screenPosition 0).
usage: melee_capture.py [scenario ...] -> work/melee_<scenario>.json"""
import sys, json, shutil
from meleelib import *
MW = os.path.join(HERE, "work", "melee_world.wld")
STAND, FLOOR = 2057, 296
PX, PY = STAND * 16.0, FLOOR * 16.0 - 42.0
CX, CY = PX + 10, PY + 21           # player center (width 20, height 42)

def arena(s):
    for x in range(2036, 2079):
        for y in range(278, 296): s.tile(dict(x=x, y=y, type=0, active=False))
        s.tile(dict(x=x, y=296, type=0)); s.tile(dict(x=x, y=297, type=0))
    for x in range(2035, 2080):
        for y in range(277, 299): s.setwall(x, y, 0)
    for i in range(200): npc_reg(s, i); regsetf(s, "active", "bool", False)      # the world's town NPCs stay out of the fixture

def ph(label, n, keys=(), mouse=None): return (label, n, set(keys), mouse)
R, L, UP, DN = (CX + 80, CY), (CX - 80, CY), (CX, CY - 80), (CX, CY + 60)
SEL = [ph("select", 1, {"Hotbar1"}, R), ph("idle", 3, (), R)]
def tap(m, idle=30): return [ph("press", 1, {"MouseLeft"}, m), ph("idle", idle, (), m)]
def hold(m, n): return [ph("hold", n, {"MouseLeft"}, m)]
COMMON = {
    "tap_right": SEL + tap(R),
    "tap_left": SEL + tap(L),
    "hold_right": SEL + hold(R, 60) + [ph("idle", 10, (), R)],
    "release_repress": SEL + tap(R, 4) + tap(R, 3) + [ph("press", 1, {"MouseLeft"}, R), ph("idle", 25, (), R)] + hold(R, 3) + [ph("idle", 2, (), R)] + hold(R, 30),
    "aim_up": SEL + tap(UP),
    "aim_down": SEL + tap(DN),
    "aim_diagonals": SEL + tap((CX + 50, CY - 50), 20) + tap((CX - 70, CY + 30), 20) + tap((CX - 3, CY - 90), 20),
    "turn_mid_swing": SEL + [ph("press", 1, {"MouseLeft"}, R), ph("idle", 5, (), L), ph("hold", 3, {"MouseLeft"}, L), ph("idle", 30, (), L)],
    "mouse_on_center": SEL + tap((CX, CY), 20) + tap((CX + 1, CY), 20) + tap((CX - 1, CY), 20),
    "mouse_far": SEL + tap((CX + 2000, CY - 7), 20) + tap((CX - 3000, CY + 1500), 20),
    "walk_attack": SEL + [ph("walk", 10, {"Right"}, R), ph("walk_press", 1, {"Right", "MouseLeft"}, R), ph("walk", 25, {"Right"}, R),
                          ph("walk_turn", 1, {"Left", "MouseLeft"}, L), ph("walk", 25, {"Left"}, L)],
    "jump_attack": SEL + [ph("jump", 1, {"Jump"}, R), ph("jump_press", 1, {"Jump", "MouseLeft"}, R), ph("air", 30, (), R)],
    "key_turn_mid_swing": SEL + [ph("press", 1, {"MouseLeft"}, R), ph("turn_key", 10, {"Left"}, R), ph("idle", 25, (), R)],
    "hold_autoreuse_setting": SEL + hold(R, 60) + [ph("idle", 10, (), R)],
}
# scenarios that also change a vanilla setting before the first frame: Main.SettingsEnabled_AutoReuseAllItems = true
# (the client's "auto reuse all items" option; the default captured everywhere else is false)
PRE = {"hold_autoreuse_setting": lambda s: sets(s, "Terraria.Main", "SettingsEnabled_AutoReuseAllItems", "bool", True)}
WEAPONS = {"shortsword": 3507, "woodsword": 24}

def scenario(wname, sname, phases):
    item = WEAPONS[wname]
    shutil.copyfile(os.path.join(HERE, "source", "seed42_small.wld"), MW); os.chmod(MW, 0o644)
    extra = PRE.get(sname)
    f = MeleeSession([(0, item, 1)], STAND, FLOOR, "melee_%s_%s" % (wname, sname), pre=(lambda s: (arena(s), extra(s))) if extra else arena, world=MW)
    for _ in range(10): f.tick("settle", (), R)
    for label, n, keys, mouse in phases:
        for _ in range(n): f.tick(label, keys, mouse)
    head, ticks = f.run()
    out = dict(weapon=wname, item=item, scenario=sname, source="vanilla 1.4.5.8 TerrariaServer.exe (GetDrawHitbox frame stub 32x32), native Player.Update",
               doc=__doc__, frame_order=MeleeSession.__doc__, world_seed=head["seed"], autoReuseAllItems_setting=head["autoReuseAll"],
               rng_start={k[5:]: v for k, v in head.items() if k.startswith("rng0_")}, ticks=[])
    for i, t in enumerate(ticks, 1):
        out["ticks"].append(dict(t=i, phase=t["phase"], keys=t["keys"], mouse_px=t["mouse_px"], P=t["P"], N=t["N"], J=t["J"],
                                 rng_after={k: t["rng_" + k] for k in "PNJ"}))
    json.dump(out, open("work/melee_%s_%s.json" % (wname, sname), "w"))
    return out

def line(t):
    P = t["P"]; J = t["J"]
    pr = [(i, J["pr%d.type" % i], J["pr%d.timeLeft" % i], [round(f32(int(b, 16)), 3) for b in J["pr%d.position" % i]], [round(f32(int(b, 16)), 3) for b in J["pr%d.velocity" % i]])
          for i in range(3) if J["pr%d.active" % i]]
    loc = [round(f32(int(b, 16)), 2) for b in P["pl.itemLocation"]]
    b = P["meleeHitbox"]
    return "t%-3d %-8s dir=%2d anim=%2d/%2d time=%2d/%2d rot=%7.3f loc=%s box=%s heldProj=%d draws=%s pr=%s" % (
        t["t"], t["phase"], P["pl.direction"], P["pl.itemAnimation"], P["pl.itemAnimationMax"], P["pl.itemTime"], P["pl.itemTimeMax"],
        f32(int(P["pl.itemRotation"], 16)), loc, (int(b["dontAttack"]), b["x"], b["y"], b["w"], b["h"]), P["pl.heldProj"],
        (P["rng_draws"], t["N"]["rng_draws"], J["rng_draws"]), pr)

if __name__ == "__main__":
    want = sys.argv[1:]
    for w in WEAPONS:
        for n, phases in COMMON.items():
            if want and n not in want and "%s_%s" % (w, n) not in want and w not in want: continue
            o = scenario(w, n, phases)
            print("==", w, n, "autoReuseAll setting", o["autoReuseAllItems_setting"])
            for t in o["ticks"][9:]:
                if t["P"]["pl.itemAnimation"] or t["J"]["pr0.active"] or t["phase"] not in ("idle", "settle"): print("  " + line(t))
