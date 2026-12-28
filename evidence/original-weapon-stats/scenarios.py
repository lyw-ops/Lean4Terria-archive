"""Deterministic declared inputs for the three native capture modes (prefix, stats, sweep).
usage: scenarios.py SURVEY_NATIVE_JSON  -> writes prefix-scenarios.json, stats-scenarios.json, sweep-scenarios.json"""
import json, random, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def f32(x):
    return struct.unpack("<f", struct.pack("<f", x))[0]


def bits(x):
    return struct.unpack("<I", struct.pack("<f", x))[0]


def nudge(x, k):
    """k float32 ulps from x (positive x)."""
    return struct.unpack("<f", struct.pack("<I", bits(x) + k))[0]


def main(survey):
    d = json.loads(Path(survey).read_text())
    items = {x["id"]: x for x in d["items"]}
    pooled = sorted(i for i, x in items.items() if x["pool"] >= 0)
    # ---------------- prefix ----------------
    timelines = []
    pres = list(range(1, 100)) + [0, -3, 255, 256, 257, 300]
    for t in pooled:                                # every item that can have prefixes: all explicit ids on one stream
        steps = [dict(type=t, pre=p, set={}) for p in pres]
        timelines.append(dict(name=f"all-prefixes-{t}", seed=t, steps=steps))
    for t in (1, 3, 5, 40, 2, 9):                   # items that cannot have prefixes (dirt, stone, ammo, blocks)
        timelines.append(dict(name=f"no-prefix-{t}", seed=1000 + t, steps=[dict(type=t, pre=p, set={}) for p in (1, 5, 60, 0, -3)]))
    # synthetic rounding boundaries: declared field values on one representative per pool
    reps = {}
    for t in pooled:
        reps.setdefault(items[t]["pool"], t)
    rng = random.Random(20261119)
    for pool, t in sorted(reps.items()):
        steps = []
        for k in range(120):
            kb = [0.0, 0.5, 1.5, 3.0, 4.5, 6.0, 7.5, 9.0, 10.5][k % 9]
            over = dict(damage=k % 300 + 1, useAnimation=(k * 7) % 120 + 1, useTime=(k * 5) % 120 + 1,
                        reuseDelay=(k * 11) % 60, mana=(k * 3) % 80, knockBack=bits(f32(kb)),
                        value=(k * 37) % 100000, rare=(k % 25) - 12, crit=k % 7, bonusTagDamage=k % 5, armorPenetration=k % 11)
            for p in range(1, 100):
                steps.append(dict(type=t, pre=p, set=over))
        timelines.append(dict(name=f"synthetic-pool-{pool}", seed=77 + pool, steps=steps))
    # random stream carrying across many rejections and rerolls: sorted by type, one stream, explicit ids chosen by rng
    stream = []
    for _ in range(3000):
        stream.append(dict(type=rng.choice(pooled), pre=rng.choice(range(1, 98)), set={}))
    timelines.append(dict(name="carry-mixed-stream", seed=424242, steps=stream))
    (ROOT / "prefix-scenarios.json").write_text(json.dumps(dict(timelines=timelines)))
    print("prefix:", len(timelines), "timelines,", sum(len(t["steps"]) for t in timelines), "steps")
    # ---------------- stats ----------------
    def pick(pred):
        return next(i for i in sorted(items) if pred(items[i]))
    plain_rng = [i for i in sorted(items) if items[i]["row"]["ranged"] and not items[i]["row"]["melee"] and items[i]["row"]["damage"] > 0
                 and items[i]["mults"][0] == "f32:" + str(bits(f32(1.4)))]
    weapons = dict(sword=3507, broad=4, bow=39, gun=95, rocket=759, magic=64, summon=1309, boomerang=723,
                   plainRanged=plain_rng[0] if plain_rng else 3507)
    supported = set(json.loads((ROOT / "supported-items.json").read_text()))
    accessories = [i for i in sorted(items) if items[i]["pool"] == 7 and i in supported]
    kbargs = [bits(f32(x)) for x in (0.0, 1.5, 4.0, 6.75, 9.99)]
    ticks = []
    wlist = list(weapons.values())

    def tick(armor, weapon, over=None, seed=1):
        ticks.append(dict(armor=armor, weapon=weapon, over=over or {}, kb=kbargs, seed=seed, extraAccessory=False))
    n = 0
    tick([], [3507, 0])
    for w in wlist:
        for p in (0, 1, 3, 5, 10, 17, 26, 36, 52, 58, 81, 82, 83, 84, 85, 93, 97):
            n += 1
            tick([], [w, p], seed=n)
    for a in accessories:
        for p in [0] + list(range(62, 81)) + [5, 255]:
            n += 1
            tick([[3, a, p]], [wlist[n % len(wlist)], [0, 3, 4, 5, 7, 12][n % 6]], seed=n)
    # five accessory slots at once
    for k in range(400):
        slots = rng.sample(accessories, 5)
        armor = [[3 + j, slots[j], rng.choice([0] + list(range(62, 81)) + [5, 17])] for j in range(5)]
        n += 1
        tick(armor, [rng.choice(wlist), rng.choice([0, 1, 3, 4, 5, 10, 17, 26, 36, 52])], seed=n)
    # armor with refused prefixes (head/body/legs and vanity pieces)
    armors = [i for i in sorted(items) if i in supported and not items[i]["row"]["accessory"] and items[i]["row"]["defense"] > 0 and items[i]["pool"] == -1][:200]
    for a in armors[:150]:
        n += 1
        tick([[rng.choice([0, 1, 2]), a, rng.choice([1, 5, 62, 80])]], [3507, 3], seed=n)
    # player overrides for the other fields of the three methods
    names = ["rangedMultDamage", "arrowDamageAdditiveStack", "arrowDamage", "bulletDamage", "rocketDamage", "minionKB", "stealth"]
    for k in range(300):
        over = {}
        for nm in rng.sample(names, 3):
            over[nm] = bits(f32(rng.choice([0.0, 0.25, 0.5, 0.8, 1.0, 1.2, 1.5, 2.0, 2.5])))
            if nm == "rangedMultDamage" and over[nm] == 0:
                # 0 would make the bow factor 0/0: NaN, whose sign and int conversion differ between the x86-64
                # host and arm64 (not a game state); the rng draw above is kept so other inputs do not move
                over[nm] = bits(f32(0.5))
        for nm in ("kbGlove", "kbBuff", "shroomiteStealth", "setVortex"):
            if rng.random() < 0.4:
                over[nm] = True
        n += 1
        tick([[3, rng.choice(accessories), rng.choice([0] + list(range(62, 81)))]], [rng.choice(wlist), rng.choice([0, 3, 4, 5, 26, 36])], over, seed=n)
    # set bonuses that add class-specific crit (Wizard: magicCrit +10, Necro: rangedCrit +10): complete sets, partial
    # sets and a bare hat, each with every weapon class and a few prefixes. Appended without drawing from rng.
    wizard_bodies = [1282, 1283, 1284, 1285, 1286, 1287, 2279, 4256]
    gear = [[[0, 238, 0], [1, b, 0]] for b in wizard_bodies] + [[[0, 238, 0]], [[1, 1282, 0]], [[0, 2275, 0], [1, 1282, 0]]]
    gear += [[[0, h, 0], [1, 152, 0], [2, 153, 0]] for h in (151, 959)] + [[[0, 151, 0], [1, 152, 0]], [[1, 152, 0], [2, 153, 0]], [[0, 151, 0]]]
    single = {}
    for g in gear:
        for piece in g:
            key = tuple(piece)
            if key not in single:
                n += 1
                tick([piece], [3507, 0], seed=n)
                single[key] = len(ticks) - 1
    for g in gear:
        for w in (64, 39, 95, 759, 3507, 1309):
            for p in (0, 3, 26, 36):
                n += 1
                tick(g, [w, p], seed=n)
                ticks[-1]["parts"] = [single[tuple(piece)] for piece in g]
    (ROOT / "stats-scenarios.json").write_text(json.dumps(dict(timelines=[dict(name="stats", ticks=ticks)]), separators=(",", ":")))
    print("stats:", len(ticks), "ticks; accessories", len(accessories), "weapons", weapons)
    # ---------------- sweep ----------------
    D = [bits(f32(x)) for x in (7.5, 6.25, 5.125, 4.0625)]       # distractors for the fields a class must not read
    dmg = []

    def add(cls, ua, damage, a, b=0, c=0, e=0):
        dmg.append([cls, ua, damage, a, b, c, e])
    for damage in range(1, 121):
        for target in range(1, 3 * damage + 1):
            base = f32(target / damage)
            for k in (-1, 0, 1):
                add("melee", 0, damage, bits(nudge(base, k)))
    for cls, ua in (("magic", 0), ("summon", 0), ("none", 0), ("plain", 0), ("gun", 97), ("spec", 771), ("bow", 40)):
        for damage in range(1, 61):
            for target in range(1, 2 * damage + 1):
                base = f32(target / damage)
                for k in (-1, 0, 1):
                    m = bits(nudge(base, k))
                    if cls in ("gun", "spec"):
                        add(cls, ua, damage, bits(f32(1.0)), m)
                    elif cls == "bow":
                        add(cls, ua, damage, bits(f32(1.0)), bits(f32(1.0)), bits(f32(0.0)), m)
                    else:
                        add(cls, ua, damage, m)
    for _ in range(20000):
        damage = rng.randint(1, 400)
        add("bow", 40, damage, bits(f32(rng.uniform(0.5, 3))), bits(f32(rng.uniform(0.8, 1.6))), bits(f32(rng.uniform(0, 1))), bits(f32(rng.uniform(0.9, 2))))
        add("gun", 97, damage, bits(f32(rng.uniform(0.5, 3))), bits(f32(rng.uniform(0.8, 2))))
        add("spec", 771, damage, bits(f32(rng.uniform(0.5, 3))), bits(f32(rng.uniform(0.8, 2))))
    for damage in (0, -1, -5):
        for cls, ua in (("melee", 0), ("magic", 0), ("bow", 40)):
            add(cls, ua, damage, bits(f32(1.5)), bits(f32(1.0)), bits(f32(0.0)), bits(f32(1.0)))
    kb = []
    for flags in range(128):
        for mkb in (0.0, 0.25, 1.1):
            for stealth in (0.0, 0.3, 1.0, 0.75):
                for arg in (0.0, 0.1, 3.0, 5.5, 7.77):
                    kb.append([bool(flags & 1), bool(flags & 2), bool(flags & 4), bits(f32(mkb)), bool(flags & 8), bool(flags & 16),
                               bool(flags & 32), bool(flags & 64), bits(f32(stealth)), bits(f32(arg))])
    crit = [[bool(m & 1), bool(m & 2), bool(m & 4)] for m in range(8)]
    (ROOT / "sweep-scenarios.json").write_text(json.dumps(dict(damage=dmg, kb=kb, crit=crit, distractors=D), separators=(",", ":")))
    print("sweep:", len(dmg), "damage,", len(kb), "kb,", len(crit), "crit")


if __name__ == "__main__":
    main(sys.argv[1])
