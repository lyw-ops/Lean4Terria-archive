#!/usr/bin/env python3
"""Deterministic Sort Items cases for the original 1.4.5.8 runner (harness/sort_cases.py).
usage: gen_cases.py dev   -> cases/dev.json    (cases written while developing the Lean port)
       gen_cases.py blind <seed> -> cases/blind_<seed>.json (random combinations generated after the port was frozen)
       gen_cases.py inventory -> cases/inventory.json (the inventory Sort button)
       gen_cases.py inventory_blind <seed> -> cases/inventory_blind_<seed>.json"""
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

COINS = (71, 72, 73, 74)
AMMO = sorted(t for t in range(1, 6196) if ITEMS[str(t)]["ammo"] != "0" and t not in COINS)
FLAGS = json.load(open(os.path.join(HERE, "data", "item_flags.json")))
FITS_ONLY = [t for t in range(1, 6196) if FLAGS["fitsAmmoSlot"][t] and not FLAGS["canFillEmptyAmmoSlot"][t]]

def inv(name, slots, mult=None):
    return case(name, slots, None, mult, "inventory")

def inventory():
    rng = random.Random(58058)
    C = []
    C.append(inv("inv_prior_report", [(0, 3509, 1, 0, 0), (2, 2, 10, 0, 0), (5, 8, 3, 0, 1), (11, 2, 40, 0, 0), (14, 40, 30, 0, 0),
        (16, 3507, 1, 0, 0), (19, 9, 5, 0, 0), (21, 8, 9, 0, 0), (24, 28, 2, 0, 1), (30, 23, 6, 0, 0), (33, 3506, 1, 0, 0),
        (45, 71, 50, 0, 0), (49, 2, 9990, 0, 0), (50, 72, 2, 0, 0), (52, 71, 70, 0, 0), (55, 40, 5, 0, 0), (57, 97, 9, 0, 0)]))
    # coins
    C.append(inv("coins_all_denominations", [(12, 71, 99, 0, 0), (13, 71, 51, 0, 0), (20, 72, 99, 0, 0), (21, 72, 1, 0, 0),
        (30, 73, 99, 0, 0), (50, 74, 3, 0, 0), (52, 73, 2, 0, 0), (53, 71, 1, 0, 0), (40, 2, 20, 0, 0)]))
    C.append(inv("coins_in_ammo_and_hotbar", [(3, 72, 40, 0, 0), (54, 71, 60, 0, 0), (56, 72, 70, 0, 0), (11, 73, 5, 0, 1),
        (51, 74, 1, 0, 0), (25, 9, 12, 0, 0)]))
    C.append(inv("coins_platinum_split", [(10, 74, 9999, 0, 0), (11, 74, 9999, 0, 0), (12, 74, 500, 0, 0), (13, 73, 150, 0, 0)]))
    C.append(inv("coins_too_few_slots", [(15, 72, 9999, 0, 0), (16, 2, 5, 0, 0), (40, 9, 3, 0, 0)]))
    C.append(inv("coins_no_free_slot_spawns", [(k, 2 + k, 1, 0, 0) for k in range(50)] + [(50, 9, 1, 0, 0), (51, 8, 1, 0, 0),
        (52, 3, 1, 0, 0), (53, 40, 1, 0, 0), (54, 71, 99, 0, 0), (55, 72, 50, 0, 0), (56, 73, 3, 0, 0), (57, 74, 7, 0, 0)]))
    C.append(inv("coins_main_full_coin_slots_free", [(k, 2 + k, 1, 0, 0) for k in range(50) if k != 30] + [(30, 71, 250, 0, 0)]))
    C.append(inv("coin_gun_skips_coins_and_ammo", [(4, 905, 1, 0, 0), (45, 71, 50, 0, 0), (52, 71, 70, 0, 0), (14, 40, 30, 0, 0),
        (55, 40, 5, 0, 0), (20, 2, 9, 0, 0), (12, 9, 5, 0, 0)]))
    C.append(inv("coin_gun_in_ammo_slot", [(56, 905, 1, 0, 0), (45, 71, 50, 0, 0), (52, 71, 70, 0, 0), (14, 40, 30, 0, 0), (20, 2, 9, 0, 0)]))
    # ammo slots
    C.append(inv("ammo_refill_from_later", [(54, 40, 10, 0, 0), (55, 40, 20, 0, 0), (56, 97, 5, 0, 0), (57, 40, 9990, 0, 0)]))
    C.append(inv("ammo_favorite_pulls_all", [(54, 40, 10, 0, 0), (55, 40, 20, 0, 1), (56, 40, 30, 0, 0), (57, 40, 40, 0, 0)]))
    C.append(inv("ammo_slide_up", [(55, 97, 5, 0, 0), (57, 40, 7, 0, 0), (56, 2, 3, 0, 0)]))
    C.append(inv("ammo_slide_favorite_stays", [(55, 97, 5, 0, 1), (57, 40, 7, 0, 0)]))
    C.append(inv("ammo_fill_from_main", [(54, 40, 10, 0, 0), (12, 40, 50, 0, 0), (13, 40, 60, 0, 1), (20, 97, 30, 0, 0),
        (21, 97, 40, 0, 0), (30, 41, 20, 0, 0), (35, 23, 99, 0, 0), (36, 2002, 5, 0, 0), (37, 1073, 3, 0, 0), (38, 283, 50, 0, 0)]))
    C.append(inv("ammo_accepted_type_first", [(54, 97, 1, 0, 0), (55, 40, 1, 0, 0), (10, 41, 30, 0, 0), (11, 97, 9999, 0, 0),
        (12, 40, 9999, 0, 0), (14, 97, 70, 0, 0), (15, 283, 20, 0, 0), (16, 40, 3, 0, 0)]))
    C.append(inv("ammo_fits_only_items", [(10, t, 5, 0, 0) for t in []] + [(10 + k, t, 3 + k, 0, 0) for k, t in enumerate(FITS_ONLY[:20])]))
    C.append(inv("ammo_hotbar_is_not_used", [(1, 40, 50, 0, 0), (2, 97, 50, 0, 0), (54, 40, 10, 0, 0)]))
    C.append(inv("ammo_prefix_ignored_by_refill", [(54, 40, 10, 0, 0), (12, 40, 20, 0, 0), (13, 40, 30, 0, 0)]))
    # hotbar, favorites, merging stops at the hotbar
    C.append(inv("hotbar_fixed", [(k, [2, 9, 3507, 28, 8][k % 5], 1 + k, 0, 0) for k in range(10)] +
                 [(k, [2, 9, 3507, 28, 8][k % 5], k, 0, k % 4 == 0) for k in range(10, 50)]))
    C.append(inv("favorites_main", [(k, rng.choice([2, 9, 3, 8, 28, 3507, 40]), rng.randint(1, 50), 0, int(rng.random() < 0.4))
                                    for k in range(10, 50) if rng.random() < 0.7]))
    C.append(inv("all_empty", []))
    # random backpacks (development)
    allpicks = [(li, t) for li in range(52) for t in POOL[li]]
    for n in range(30):
        picks = [rng.choice(allpicks) for _ in range(rng.randint(10, 56))]
        slots = random_slots(rng, picks, size=58, fav=0.1, empty=0.1)
        slots += [(k, rng.choice(COINS), rng.randint(1, 120), 0, 0) for k in rng.sample(range(58), rng.randint(0, 5))]
        slots += [(k, rng.choice(AMMO), rng.randint(1, 300), 0, 0) for k in rng.sample(range(58), rng.randint(0, 6))]
        seen, uniq = set(), []
        for s in slots:
            if s[0] not in seen: seen.add(s[0]); uniq.append(s)
        C.append(inv("inv_random_%02d" % n, uniq, None if n % 3 else [round(rng.uniform(0.8, 1.4), 2) for _ in range(4)]))
    return C

def inventory_blind(seed):
    rng = random.Random(seed)
    C = []
    allpicks = [(li, t) for li in range(52) for t in POOL[li]]
    for n in range(80):
        picks = [rng.choice(allpicks) for _ in range(rng.randint(0, 58))]
        picks += [rng.choice(picks) for _ in range(rng.randint(0, 6))] if picks else []
        slots = random_slots(rng, picks, size=58, fav=rng.choice([0, 0.1, 0.3]), empty=rng.choice([0, 0.2, 0.5]), prefix=rng.random())
        slots += [(k, rng.choice(COINS), rng.randint(1, rng.choice([99, 100, 400, 9999])), 0, int(rng.random() < 0.1))
                  for k in rng.sample(range(58), rng.randint(0, 8))]
        slots += [(k, rng.choice(AMMO + FITS_ONLY), rng.randint(1, rng.choice([30, 999, 9999])), 0, int(rng.random() < 0.15))
                  for k in rng.sample(range(58), rng.randint(0, 8))]
        if rng.random() < 0.1: slots.append((rng.randrange(58), 905, 1, 0, 0))
        seen, uniq = set(), []
        for s in reversed(slots):
            if s[0] not in seen: seen.add(s[0]); uniq.append(s)
        mult = None if rng.random() < 0.5 else [round(rng.uniform(0.5, 2.0), 2) for _ in range(4)]
        C.append(inv("inv_blind_%d_%02d" % (seed, n), uniq, mult))
    return C

if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "cases"), exist_ok=True)
    if sys.argv[1] == "dev": out, C = "dev.json", dev()
    elif sys.argv[1] == "blind": out, C = "blind_%s.json" % sys.argv[2], blind(int(sys.argv[2]))
    elif sys.argv[1] == "inventory": out, C = "inventory.json", inventory()
    elif sys.argv[1] == "inventory_blind": out, C = "inventory_blind_%s.json" % sys.argv[2], inventory_blind(int(sys.argv[2]))
    else: raise SystemExit(__doc__)
    json.dump(C, open(os.path.join(HERE, "cases", out), "w"))
    print(out, len(C), "cases")
