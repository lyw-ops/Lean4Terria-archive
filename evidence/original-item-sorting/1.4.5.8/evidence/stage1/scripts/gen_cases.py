#!/usr/bin/env python3
"""Deterministic Sort Items cases for the original 1.4.5.8 runner (harness/sort_cases.py).
usage: gen_cases.py dev   -> cases/dev.json    (cases written while developing the Lean port)
       gen_cases.py blind <seed> -> cases/blind_<seed>.json (random combinations generated after the port was frozen)
       gen_cases.py inventory -> cases/inventory.json (the inventory Sort button)"""
import json, os, random, sys
from harness_layers import LAYERS
HERE = os.path.dirname(os.path.abspath(__file__))
T = json.load(open(os.path.join(HERE, "data", "sort_tables_0_6196.json")))
ITEMS, WL = T["items"], T["whitelists"]
POOL = {li: sorted(set(t for t in WL.get(name, []) if t > 0)) for li, name in enumerate(LAYERS)}
UNLISTED = [t for t in range(1, 6196) if not any(t in v for v in WL.values())]
HOLDERS = ["bank", "bank2", "bank3", "bank4", 21]
PREFIXABLE = {t for t in range(6196) if ITEMS[str(t)]["CanHavePrefixes"]}
SINGLE = {li for li in (0, 1, 2, 3, 4, 6, 7, 8, 9, 10, 19, 20, 21, 22, 23, 24, 25, 26)}

def case(name, slots, holder="bank", mult=None, kind="chest"):
    return dict(name=name, kind=kind, holder=holder, multipliers=mult or [1.0, 1.0, 1.0, 1.0],
                slots=[list(s) for s in sorted(slots)])

def stack_for(rng, li, t):
    if li in SINGLE: return 1 if rng.random() < 0.85 else rng.randint(2, 5)
    r = rng.random()
    return rng.randint(1, 30) if r < 0.6 else rng.randint(31, 999) if r < 0.85 else rng.randint(9000, 9999)

def random_slots(rng, picks, size=40, fav=0.12, empty=0.15, prefix=0.5):
    free = list(range(size)); rng.shuffle(free)
    out = []
    for li, t in picks:
        if not free: break
        k = free.pop()
        if rng.random() < empty and free: k = free.pop()           # leave gaps
        p = -1 if t in PREFIXABLE and rng.random() < prefix else 0
        out.append((k, t, stack_for(rng, li, t), p, int(rng.random() < fav)))
    return out

def dev():
    rng = random.Random(14581)
    C = []
    MIX = [(0, 2, 30), (1, 3507, 1, 1), (3, 40, 50), (4, 8, 10), (6, 28, 3), (7, 2, 50), (9, 3509, 1), (10, 71, 40), (12, 3507, 1),
           (13, 965, 20), (15, 9, 7), (17, 23, 4), (18, 3506, 1, 38), (20, 72, 3), (22, 8, 5, 0, 1), (25, 1, 1), (26, 3507, 1, 0, 1)]
    MIX = [(a[0], a[1], a[2], a[3] if len(a) > 3 else 0, a[4] if len(a) > 4 else 0) for a in MIX]
    for h in HOLDERS: C.append(case("mixed_%s" % h, MIX, h))
    # gaps: items scattered with holes, favorites pinned, the rest packs from slot 0 skipping pinned slots
    C.append(case("gaps_sparse", [(39, 2, 5, 0, 0), (20, 9, 3, 0, 0), (0, 8, 1, 0, 1), (1, 3507, 1, 0, 0), (37, 28, 2, 0, 0),
                                  (2, 1, 1, 0, 1), (5, 23, 9, 0, 0), (33, 965, 4, 0, 1), (11, 40, 99, 0, 0)], 21))
    C.append(case("gaps_all_favorite", [(k, 2, k + 1, 0, 1) for k in range(0, 40, 3)]))
    C.append(case("gaps_favorites_alternate", [(k, [2, 9, 8, 3507, 28][k % 5], 1 + k, 0, k % 2) for k in range(40)], "bank3"))
    C.append(case("gaps_full_no_favorites", [(k, [3, 2, 9, 8, 40][k % 5], 10 + k, 0, 0) for k in range(40)], "bank4"))
    C.append(case("gaps_empty", [], "bank2"))
    C.append(case("gaps_single_last", [(39, 2, 1, 0, 0)]))
    # partial stacks
    C.append(case("partial_overflow", [(3, 2, 9990, 0, 0), (7, 2, 20, 0, 0), (20, 2, 5, 0, 0), (30, 2, 9999, 0, 0), (35, 2, 9998, 0, 0)], 21))
    C.append(case("partial_three_way", [(0, 28, 10, 0, 0), (5, 28, 9995, 0, 0), (9, 28, 3, 0, 0), (12, 28, 9000, 0, 0), (15, 28, 1000, 0, 0)]))
    C.append(case("partial_coins", [(1, 71, 70, 0, 0), (4, 71, 50, 0, 0), (8, 71, 90, 0, 0), (10, 72, 99, 0, 0), (11, 72, 2, 0, 0),
                                    (14, 73, 100, 0, 0), (16, 73, 1, 0, 0), (20, 74, 9999, 0, 0), (22, 74, 3, 0, 0)], "bank4"))
    C.append(case("partial_favorite_not_merged", [(0, 9, 10, 0, 1), (4, 9, 20, 0, 0), (9, 9, 30, 0, 0), (14, 9, 40, 0, 1)], "bank2"))
    C.append(case("partial_weapons_stack", [(2, 3507, 1, 0, 0), (6, 3507, 1, 0, 0), (9, 3507, 3, 0, 0), (12, 3507, 9998, 0, 0), (15, 3507, 4, 0, 0)]))
    C.append(case("partial_stack_over_max", [(0, 2, 9999, 0, 0), (1, 2, 9999, 0, 0), (2, 2, 1, 0, 0), (3, 2, 9998, 0, 0), (4, 2, 2, 0, 0)], "bank3"))
    # prefix conflicts: same type, different prefixes do not merge; same prefix merges
    C.append(case("prefix_conflict_swords", [(0, 3507, 1, 1, 0), (3, 3507, 1, 2, 0), (5, 3507, 1, 0, 0), (7, 3507, 1, 1, 0),
                                             (9, 3507, 2, 2, 0), (11, 3507, 1, 0, 1), (13, 3507, 1, 81, 0), (15, 3507, 1, 39, 0)], 21))
    C.append(case("prefix_conflict_tools", [(0, 3509, 1, 15, 0), (2, 3509, 1, 0, 0), (4, 3509, 1, 15, 0), (6, 3506, 1, 38, 0),
                                            (8, 3506, 1, 0, 0), (10, 3506, 1, 38, 0), (12, 1, 1, 17, 0), (14, 1, 1, 0, 0)], "bank"))
    # does a prefix change the weapon order? Legendary/Broken invert damage, Godly/Annoying invert rarity bumps
    melee = sorted(POOL[0], key=lambda t: (int(ITEMS[str(t)]["rare"]), int(ITEMS[str(t)]["damage"])))
    pairs = [(a, b) for a, b in zip(melee, melee[1:]) if ITEMS[str(a)]["rare"] == ITEMS[str(b)]["rare"]
             and int(ITEMS[str(b)]["damage"]) - int(ITEMS[str(a)]["damage"]) in (1, 2) and a in PREFIXABLE and b in PREFIXABLE]
    for n, (a, b) in enumerate(pairs[:6]):
        C.append(case("prefix_order_melee_%d" % n, [(0, a, 1, 81, 0), (1, b, 1, 39, 0), (2, a, 1, 0, 0), (3, b, 1, 0, 0),
                                                    (4, a, 1, 59, 0), (5, b, 1, 50, 0)], HOLDERS[n % 5]))
    ranged = [t for t in POOL[1] if t in PREFIXABLE][:20]
    magic = [t for t in POOL[2] if t in PREFIXABLE][:20]
    for n in range(3):
        C.append(case("prefix_order_mixed_%d" % n, random_slots(rng, [(1, t) for t in rng.sample(ranged, 12)] +
                                                              [(2, t) for t in rng.sample(magic, 12)], prefix=1.0, fav=0), HOLDERS[n % 5]))
    # equal sort keys: identical items in many slots keep slot order; equal names tie on name then stack
    C.append(case("equal_keys_same_item", [(k, 2, 7, 0, 0) for k in (31, 4, 17, 9, 25)] + [(k, 3507, 1, 1, 0) for k in (30, 2, 22)], "bank2"))
    C.append(case("equal_keys_names", [(0, 3388, 5, 0, 0), (1, 3385, 5, 0, 0), (2, 3387, 9, 0, 0), (3, 3386, 5, 0, 0),
                                       (4, 3218, 2, 0, 0), (5, 3217, 2, 0, 0), (6, 3217, 3, 0, 0), (7, 3386, 9, 0, 0)], 21))
    C.append(case("equal_keys_rarity_type", [(k, t, 1, 0, 0) for k, t in enumerate([3507, 3508, 3507, 4, 6, 3508, 4, 6])], "bank4"))
    # deprecated types that no whitelist holds
    C.append(case("unlisted_types", [(k * 3, t, 1 + k, 0, 0) for k, t in enumerate(UNLISTED[:12])] + [(2, 2, 5, 0, 0), (38, 3507, 1, 0, 0)], "bank"))
    # all 52 groups: one representative per non-empty layer, shuffled, split over two containers; then reversed
    reps = [(li, rng.choice(POOL[li])) for li in range(52) if POOL[li]]
    for n in range(4):
        rng.shuffle(reps)
        for half in (0, 1):
            part = reps[half::2]
            C.append(case("groups_all_%d_%d" % (n, half), random_slots(rng, part, fav=0, empty=0, prefix=0), HOLDERS[(2 * n + half) % 5]))
    # within-group order: dense draws from each layer, with duplicates and stacks
    for li in range(52):
        pool = POOL[li]
        if not pool: continue
        reps_n = 1 if len(pool) <= 10 else 2 if len(pool) <= 60 else 4 if len(pool) <= 300 else 8
        for n in range(reps_n):
            picks = [rng.choice(pool) for _ in range(min(40, max(6, len(pool) + 4)))]
            C.append(case("layer_%02d_%d" % (li, n), random_slots(rng, [(li, t) for t in picks], fav=0.08, empty=0.05),
                          HOLDERS[(li + n) % 5]))
    # dynamic stats: four weapon classes under different damage multipliers
    weapons = [(li, t) for li in (0, 1, 2, 3) for t in rng.sample(POOL[li], 6)] + [(4, rng.choice(POOL[4])), (5, rng.choice(POOL[5]))]
    MULTS = [[1, 1, 1, 1], [1.2, 1, 1, 1], [1, 1.2, 1, 1], [1, 1, 1.2, 1], [1, 1, 1, 1.2], [0.9, 1.3, 1.1, 1.0],
             [1.1, 1.1, 1.0, 1.2], [1.0, 1.0, 1.15, 1.15], [1.5, 1.5, 1.5, 1.5], [0.5, 0.75, 1.25, 2.0], [2.0, 1.25, 0.75, 0.5],
             [1.08, 1.08000004, 1.08, 1.0], [0, 0, 0, 0], [-1, 1, 0, 2], [1.0, "NaN", 1.0, 1.1], ["NaN", "NaN", "NaN", "NaN"],
             ["Infinity", 1, 1, "-Infinity"], [1.2000000476837158, 1.2, 1.2, 1.3]]
    for n, m in enumerate(MULTS):
        C.append(case("dynamic_%02d" % n, random_slots(rng, weapons, fav=0.05, empty=0.1), HOLDERS[n % 5], m))
    # mixed random containers
    allpicks = [(li, t) for li in range(52) for t in POOL[li]]
    for n in range(60):
        picks = [rng.choice(allpicks) for _ in range(rng.randint(5, 44))]
        dup = [p for p in picks[:6]]
        C.append(case("random_%02d" % n, random_slots(rng, picks + dup), HOLDERS[n % 5],
                      None if n % 3 else [round(rng.uniform(0.8, 1.4), 2) for _ in range(4)]))
    return C

def blind(seed):
    rng = random.Random(seed)
    C = []
    allpicks = [(li, t) for li in range(52) for t in POOL[li]]
    for n in range(150):
        k = rng.randint(1, 48)
        picks = [rng.choice(allpicks) for _ in range(k)]
        picks += [rng.choice(picks) for _ in range(rng.randint(0, 6))]              # same item again: merges and ties
        if rng.random() < 0.3:
            li = rng.choice([li for li in range(52) if POOL[li]])
            picks += [(li, rng.choice(POOL[li])) for _ in range(rng.randint(3, 15))]
        mult = None if rng.random() < 0.5 else [round(rng.uniform(0.5, 2.0), rng.choice([1, 2, 3])) for _ in range(4)]
        C.append(case("blind_%d_%03d" % (seed, n), random_slots(rng, picks, fav=rng.choice([0, 0.1, 0.3]),
                                                             empty=rng.choice([0, 0.2, 0.5]), prefix=rng.random()),
                      rng.choice(HOLDERS), mult))
    return C

if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "cases"), exist_ok=True)
    if sys.argv[1] == "dev": out, C = "dev.json", dev()
    elif sys.argv[1] == "blind": out, C = "blind_%s.json" % sys.argv[2], blind(int(sys.argv[2]))
    else: raise SystemExit(__doc__)
    json.dump(C, open(os.path.join(HERE, "cases", out), "w"))
    print(out, len(C), "cases")
