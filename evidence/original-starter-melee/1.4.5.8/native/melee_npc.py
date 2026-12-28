#!/usr/bin/env python3
"""Starter weapons against a fixture NPC, vanilla 1.4.5.8 native frames (same arena and frame order as melee_capture.py).
A Blue Slime (NPC 1: lifeMax 25 / defense 2 / knockBackResist 1 from SetDefaults) is spawned with NPC.NewNPC(null, x, 4736, 1)
standing on the floor (row 296) at the scenario's center x.  Overrides: True / "kb0" -> life = lifeMax = 1000; "kb0" also
knockBackResist = 0 (stays in reach); "kb0_natural" -> knockBackResist 0, natural life 25 (killed); "kb0_marathon" ->
life = lifeMax = 1000000, knockBackResist 0; "harmless" -> also contact damage 0 (the player survives 4000 frames of
auto-reuse: enough hits for the 4 % crits); "harmless_natural" -> knockBackResist 0, damage 0, natural life (killed).  The slime runs its own AI in UpdateWorld_NPCs (it may hop and touch the player).
Per stage the NPC slot fields (life, position / velocity bits, immune[1], ...) and the player's meleeNPCHitCooldown are recorded.
usage: melee_npc.py [scenario ...] -> work/npc_<scenario>.json"""
import sys, json, shutil
from melee_capture import *

def slime_fixture(x, tough):
    """tough: True -> life = lifeMax = 1000; "kb0" -> also knockBackResist = 0 (the slime stays in reach)"""
    def pre(s):
        arena(s)
        spawn_npc(s, "spawn", int(x), 296 * 16, 1)
        if tough in (True, "kb0"):
            npc_reg(s, 0); regsetf(s, "lifeMax", "i32", 1000); npc_reg(s, 0); regsetf(s, "life", "i32", 1000)
        if tough == "kb0":
            npc_reg(s, 0); regsetf(s, "knockBackResist", "f32", 0.0)
        if tough == "kb0_marathon":
            npc_reg(s, 0); regsetf(s, "lifeMax", "i32", 1000000); npc_reg(s, 0); regsetf(s, "life", "i32", 1000000)
            npc_reg(s, 0); regsetf(s, "knockBackResist", "f32", 0.0)
        if tough in ("harmless", "harmless_natural"):
            # fixture-only: contact damage 0 (the player survives thousands of frames) and no knockback; the slime
            # keeps its vanilla AI and hops around the player, so long auto-reuse runs give enough hits for crits
            if tough == "harmless":
                npc_reg(s, 0); regsetf(s, "lifeMax", "i32", 1000000); npc_reg(s, 0); regsetf(s, "life", "i32", 1000000)
            npc_reg(s, 0); regsetf(s, "knockBackResist", "f32", 0.0); npc_reg(s, 0); regsetf(s, "damage", "i32", 0)
        if tough == "kb0_natural":
            npc_reg(s, 0); regsetf(s, "knockBackResist", "f32", 0.0)
    return pre

def walls(cells):
    def pre(s):
        for (x, y) in cells: s.tile(dict(x=x, y=y, type=1))
    return pre

TAPS = lambda m, n, gap: sum([tap(m, gap) for _ in range(n)], [])
SCN = {   # name: (weapon, slime center x px, tough, extra pre, phases)
    "ws_close_taps": (24, CX + 40, True, None, SEL + TAPS(R, 4, 22)),
    "ws_close_hold": (24, CX + 40, True, None, SEL + hold(R, 70)),
    "ws_behind": (24, CX - 30, True, None, SEL + TAPS(R, 2, 22)),
    "ws_reach_58": (24, CX + 58, True, None, SEL + TAPS(R, 2, 22)),
    "ws_reach_66": (24, CX + 66, True, None, SEL + TAPS(R, 2, 22)),
    "ws_reach_74": (24, CX + 74, True, None, SEL + TAPS(R, 2, 22)),
    "ws_kill": (24, CX + 40, False, None, SEL + TAPS(R, 6, 22)),
    "ws_kb0_taps": (24, CX + 40, "kb0", None, SEL + TAPS(R, 8, 22)),
    "ws_kb0_hold_setting": (24, CX + 40, "kb0", "autoreuse", SEL + hold(R, 130)),
    "ws_kill_kb0": (24, CX + 40, "kb0_natural", "autoreuse", SEL + hold(R, 200)),
    "ws_marathon_kb0": (24, CX + 40, "kb0_marathon", "autoreuse", SEL + hold(R, 2000)),
    "ws_crit_harmless": (24, CX + 40, "harmless", "autoreuse", SEL + hold(R, 4000)),
    "ss_close_taps": (3507, CX + 30, True, None, SEL + TAPS(R, 4, 16)),
    "ss_close_hold": (3507, CX + 30, True, None, SEL + hold(R, 60)),
    "ss_reach_40": (3507, CX + 40, True, None, SEL + TAPS(R, 2, 16)),
    "ss_reach_48": (3507, CX + 48, True, None, SEL + TAPS(R, 2, 16)),
    "ss_reach_56": (3507, CX + 56, True, None, SEL + TAPS(R, 2, 16)),
    "ss_behind_aimed": (3507, CX - 30, True, None, SEL + TAPS(L, 3, 16)),
    "ss_wall_between": (3507, CX + 40, True, walls([(2059, y) for y in range(290, 296)]), SEL + TAPS(R, 2, 16)),
    "ss_kill": (3507, CX + 30, False, None, SEL + TAPS(R, 8, 16)),
    "ss_reach_64": (3507, CX + 64, True, None, SEL + TAPS(R, 2, 16)),
    "ss_reach_72": (3507, CX + 72, True, None, SEL + TAPS(R, 2, 16)),
    "ss_reach_up_44": (3507, CX + 10, True, None, SEL + TAPS((CX + 10, CY - 60), 2, 16)),
    "ss_kill_kb0": (3507, CX + 30, "kb0_natural", None, SEL + hold(R, 200)),
    "ss_kill_harmless": (3507, CX + 30, "harmless_natural", "autoreuse", SEL + hold(R, 400)),
    "ss_crit_harmless": (3507, CX + 30, "harmless", "autoreuse", SEL + hold(R, 4000)),
    "ss_marathon_kb0": (3507, CX + 30, "kb0_marathon", "autoreuse", SEL + hold(R, 2000)),
    "ss_kb0_taps": (3507, CX + 30, "kb0", None, SEL + TAPS(R, 10, 14) + TAPS(R, 6, 1)),
    "ss_kb0_hold_setting": (3507, CX + 30, "kb0", "autoreuse", SEL + hold(R, 120)),
}

def scenario(name, weapon, x, tough, extra, phases):
    shutil.copyfile(os.path.join(HERE, "source", "seed42_small.wld"), MW); os.chmod(MW, 0o644)
    fx = slime_fixture(x, tough)
    if extra == "autoreuse": extra = lambda s: sets(s, "Terraria.Main", "SettingsEnabled_AutoReuseAllItems", "bool", True)
    pre = (lambda s: (fx(s), extra(s))) if extra else fx
    f = MeleeSession([(0, weapon, 1)], STAND, FLOOR, "npc_" + name, pre=pre, world=MW, npc=npc_fields(0))
    for _ in range(10): f.tick("settle", (), R)
    for label, n, keys, mouse in phases:
        for _ in range(n): f.tick(label, keys, mouse)
    head, ticks = f.run()
    spawn = dict(f.res)["spawn"]
    out = dict(scenario=name, item=weapon, slime_x=x, tough=tough, npc_slot=spawn["ret"], doc=__doc__, frame_order=MeleeSession.__doc__,
               source="vanilla 1.4.5.8 TerrariaServer.exe (client held-item / hitbox path, tools/patch_drawhitbox.py), native frames",
               world_seed=head["seed"], rng_start={k[5:]: v for k, v in head.items() if k.startswith("rng0_")}, ticks=[])
    for i, t in enumerate(ticks, 1):
        out["ticks"].append(dict(t=i, phase=t["phase"], keys=t["keys"], mouse_px=t["mouse_px"], P=t["P"], N=t["N"], J=t["J"],
                                 rng_after={k: t["rng_" + k] for k in "PNJ"}))
    json.dump(out, open("work/npc_%s.json" % name, "w"))
    return out

def fv(v): return [round(f32(int(b, 16)), 3) for b in v]
if __name__ == "__main__":
    want = sys.argv[1:]
    for n, (w, x, tough, extra, phases) in SCN.items():
        if want and n not in want: continue
        o = scenario(n, w, x, tough, extra, phases)
        print("==", n, "slot", o["npc_slot"])
        prev = None
        for t in o["ticks"]:
            for st in "PNJ":
                d = t[st]
                if "npc.life" not in d: continue
                key = (d["npc.life"], d["npc.immune1"], d["npc.meleeNPCHitCooldown"], d["npc.active"])
                if key != prev:
                    print("  t%-3d %s %-6s life=%4d imm=%2d cd=%2d act=%d pos=%s vel=%s anim=%d draws=%s" % (t["t"], st, t["phase"], d["npc.life"], d["npc.immune1"],
                          d["npc.meleeNPCHitCooldown"], d["npc.active"], fv(d["npc.position"]), fv(d["npc.velocity"]), t["P"]["pl.itemAnimation"], d.get("rng_draws")))
                prev = key
