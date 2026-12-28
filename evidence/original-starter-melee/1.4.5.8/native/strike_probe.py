#!/usr/bin/env python3
"""How many Main.rand draws NPC.StrikeNPC makes on this host for the fixture slime (no crit / crit, survive / die),
and Main.DamageVar(dmg, 0).  Each call starts from Main.rand = new UnifiedRandom(seed) (op 57).
usage: strike_probe.py -> work/strike_probe.json"""
import json
from meleelib import *
from melee_capture import arena
CASES = [("strike", 7, 5.0, 1, False, 1000), ("strike", 7, 5.0, 1, True, 1000), ("strike", 3, 4.0, -1, False, 1000),
         ("strike", 30, 5.0, 1, False, 25), ("strike", 7, 5.0, 1, False, 25), ("damagevar", 7, 0, 0, False, 0), ("damagevar", 5, 0, 0, False, 0)]
out = []
for i, (kind, dmg, kb, d, crit, life) in enumerate(CASES):
    s = CStream(); setup_native(s, [(0, 24, 1)], 2057, 296); arena(s)
    spawn_npc(s, "sp%d" % i, 2061 * 16, 296 * 16, 1)
    if life != 25: npc_reg(s, 0); regsetf(s, "lifeMax", "i32", life); npc_reg(s, 0); regsetf(s, "life", "i32", life)
    s.seed(1234); s.rng_state("a%d" % i)
    if kind == "strike":
        npc_reg(s, 0); s.callm2("r%d" % i, "reg", "StrikeNPC", [("i32", dmg), ("f32", kb), ("i32", d), ("bool", crit), ("bool", False), ("i32", 1)], ret="i32")
    else:
        s.callm2("r%d" % i, "static", "DamageVar", [("f32", float(dmg)), ("f32", 0.0)], ret="i32", static_type="Terraria.Main")
    s.rng_state("b%d" % i)
    npc_fields(0)(s, "n%d." % i)
    res, _ = run_named("strike_probe", s)
    r = dict(res); states = collect_rng(res); c = CASES[i]
    a, b = states[0], states[1]
    n, _ = draws_between(0, a, b)
    out.append(dict(case=c, ret=r["r%d" % i]["ret"], draws=n, life=r["n%d.npc.life" % i], vel=[f32(x) for x in r["n%d.npc.velocity" % i]], active=r["n%d.npc.active" % i]))
    print(out[-1])
json.dump(out, open("work/strike_probe.json", "w"), indent=1)
