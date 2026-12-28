"""Grounding samples from vanilla NPC.checkDead and its three loot stages."""
import json
import struct
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
melee = root.parent.parent / "original-starter-melee/1.4.5.8"
native = melee / "native"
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
        ("null", None), ("i32", int(PX + 58)), ("i32", FLOOR * 16), ("i32", 316),
        ("i32", slot), ("f32", 0.), ("f32", float(held)), ("f32", 0.), ("f32", 0.), ("i32", 255)
    ]
    low_level = (("NPCLoot_DropItems", "NPCLoot_DropMoney", "NPCLoot_DropHeals")
                 if mode == "parts" else ("checkDead",))
    stream.callm2(name + ".spawn", "static", "NewNPC", spawn, ret="i32", static_type="Terraria.NPC")
    stream.setf("player", "statLife", "i32", life)
    stream.setf("player", "statMana", "i32", mana)
    for key, value in (("life", 0), ("damage", damage)):
        npc_reg(stream, slot); regsetf(stream, key, "i32", value)
    npc_reg(stream, slot); regf(stream, "value"); regval(stream, name + ".value", "f32")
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
    setup_native(stream, [(0, 24, 1)], STAND, FLOOR, str(melee / "integrated/native-arena-base.wld"))
    arena(stream)
    for field in ("xMas", "halloween", "hardMode", "slimeRain"):
        stream.setf("Main", field, "bool", False)
    stream.setf("Main", "bloodMoon", "bool", blood_moon)
    for value, field in ((20, "statManaMax2"), (20, "statManaMax"), (100, "statLifeMax2")):
        stream.setf("player", field, "i32", value)
    for slot, (tag, *args) in enumerate(scenarios):
        sample(stream, slot, tag, *args, mode, tracked)
    decoded, _ = run_named("tombstone_ghost_loot_" + name, stream)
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
                            tracked=tracked, bloodMoon=blood_moon, value=raw[case + ".value"], stages=round_results))
    (root / (name + ".json")).write_text(json.dumps(results))
    for result in results[:15]:
        print(result["name"], [(stage["draws"], [(i["type"], i["stack"]) for i in stage["items"]])
                              for stage in result["stages"]], flush=True)
    print(name, len(results), flush=True)
    return results

if __name__ == "__main__":
    for mode, n in (("parts", 32), ("check", 160)):
        capture([(f"{mode}_{seed}", seed, 0, 100 if seed % 2 else 60, 20 if seed % 3 else 10, 15)
                 for seed in range(n)], "ghost-" + mode, mode=mode)
