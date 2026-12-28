"""Grounding samples from vanilla NPC.checkDead and its three loot stages."""
import json
import struct
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
native = root.parent.parent / "native"
sys.path.insert(0, str(native))
from melee_capture import CStream, FLOOR, PX, STAND, arena, collect_rng, draws_between, run_named, setup_native
from meleelib import npc_reg, regf, regsetf, regval
from voidlib import wi_reg

def fhex(raw):
    return f"0x{raw:08x}"

def money(n):
    return tuple((s["type"], s["stack"]) for s in n if 71 <= s["type"] <= 74)

def npc_call(stream, slot, name, args=(), ret=None):
    npc_reg(stream, slot)
    stream.callm2(name, "reg", name, list(args), ret=ret)

def get_fields(stream, prefix):
    stream.items(prefix + ".items")
    stream.rng_state(prefix)
    for i in range(8):
        def save(field, kind):
            wi_reg(stream, i)
            regf(stream, field)
            regval(stream, f"{prefix}.{i}.{field}", kind)
        for field in ("position", "velocity"):
            save(field, "vec2")
        for field in ("width", "height", "grabDelayTime", "timeSinceItemSpawned"):
            save(field, "i32")
        for field in ("prefix",):
            wi_reg(stream, i)
            stream.callm2("_inner", "reg", "get_inner", [], ret="reg")
            regf(stream, field)
            regval(stream, f"{prefix}.{i}.{field}", "u8")

def sample(stream, slot, name, seed, held, life, mana, damage, mode, tracked):
    stream.clear_items()
    spawn = [
        ("null", None), ("i32", int(PX + 58)), ("i32", FLOOR * 16), ("i32", -3),
        ("i32", slot), ("f32", 0.), ("f32", float(held)), ("f32", 0.), ("f32", 0.), ("i32", 255)
    ]
    low_level = (("NPCLoot_DropItems", "NPCLoot_DropMoney", "NPCLoot_DropHeals")
                 if mode == "parts" else ("checkDead",))
    stream.callm2(name + ".spawn", "static", "NewNPC", spawn, ret="i32", static_type="Terraria.NPC")
    stream.setf("player", "statLife", "i32", life)
    stream.setf("player", "statMana", "i32", mana)
    for key, value in (("life", 0), ("damage", damage)):
        npc_reg(stream, slot); regsetf(stream, key, "i32", value)
    if tracked:
        npc_call(stream, slot, "PlayerInteraction", [("i32", 1)])
    stream.seed(seed)
    stream.rng_state(name + ".start")
    for method in low_level:
        npc_call(stream, slot, method, [("player", None)] if mode == "parts" else [])
        get_fields(stream, name + "." + method)
    if mode == "parts":
        npc_reg(stream, slot); regsetf(stream, "active", "bool", False)

def capture(scenarios, name, mode="check", tracked=False, blood_moon=False):
    stream = CStream()
    setup_native(stream, [(0, 24, 1)], STAND, FLOOR, str(root.parent / "native-arena-base.wld"))
    arena(stream)
    for field in ("xMas", "halloween", "hardMode", "slimeRain"):
        stream.setf("Main", field, "bool", False)
    stream.setf("Main", "bloodMoon", "bool", blood_moon)
    for value, field in ((20, "statManaMax2"), (20, "statManaMax"), (100, "statLifeMax2")):
        stream.setf("player", field, "i32", value)
    for slot, (tag, *args) in enumerate(scenarios):
        sample(stream, slot, tag, *args, mode, tracked)
    decoded, _ = run_named("green_slime_loot_" + name, stream)
    raw = dict(decoded)
    rngs = iter(collect_rng(decoded))
    results = []
    for slot, (case, seed, held, life, mana, damage) in enumerate(scenarios):
        assert raw[case + ".spawn"]["ret"] == slot, (case, raw[case + ".spawn"])
        stages = (("NPCLoot_DropItems", "NPCLoot_DropMoney", "NPCLoot_DropHeals")
                  if mode == "parts" else ("checkDead",))
        last = next(rngs)
        inext = 0
        round_results = []
        for method in stages:
            end = next(rngs)
            draws, inext = draws_between(inext, last, end)
            assert draws is not None, (case, method)
            last = end
            p = case + "." + method
            items = raw[p + ".items"]
            for item in items:
                base = p + f".{item['slot']}."
                for key in ("position", "velocity"):
                    item[key] = [fhex(x) for x in raw[base + key]]
                for key in ("width", "height", "grabDelayTime", "timeSinceItemSpawned", "prefix"):
                    item[key] = raw[base + key]
            round_results.append(dict(stage=method, draws=draws, end_rng=end, items=items))
        results.append(dict(name=case, seed=seed, held=held, life=life, mana=mana, damage=damage,
                            tracked=tracked, bloodMoon=blood_moon, stages=round_results))
    (root / (name + ".json")).write_text(json.dumps(results))
    for result in results[:15]:
        print(result["name"], [(stage["draws"], [(i["type"], i["stack"]) for i in stage["items"]])
                              for stage in result["stages"]], flush=True)
    print(name, len(results), flush=True)
    return results

if __name__ == "__main__":
    capture([(f"rare_{seed}", seed, -1, 60, 10, 6) for seed in
             (6693, 9991, 13289, 40178, 43476, 46774, 73663, 76961, 80259, 107148)],
            "rare", mode="parts")
    capture([(f"parts_{seed}_{held}", seed, held, life, mana, damage)
             for seed in (0, 4, 17, 42, 819)
             for held, life, mana, damage in ((-1, 100, 20, 6), (8, 70, 20, 6), (71, 40, 5, 6),
                                              (539, 100, 20, 6), (3081, 100, 20, 0))],
            "parts", mode="parts")
    capture([(f"check_{seed}", seed, held, life, mana, 6)
             for seed in range(128)
             for held, life, mana in [((-1, 8, 71, 2, 539, 751, 3609, 3081)[seed % 8],
                                      75 if seed % 5 else 100, 20 if seed % 7 else 12)]],
            "check")
    capture([(f"tracked_{seed}", seed, -1, 100, 20, 6)
             for seed in (0, 1, 2, 3, 4, 5, 7, 9)], "tracked", tracked=True)
    capture([(f"body_{item}", 3141 + item, item, 70, 20, 6) for item in
             (2, 3, 8, 9, 11, 12, 13, 14, 58, 71, 72, 73, 150, 166, 290, 292, 296, 539,
              699, 700, 701, 702, 751, 965, 2322, 2350, 3081, 3086, 3609)], "body")
    capture([(f"blood_{seed}", seed, -1, 70, 20, 6) for seed in range(16)],
            "blood-moon", mode="parts", blood_moon=True)
