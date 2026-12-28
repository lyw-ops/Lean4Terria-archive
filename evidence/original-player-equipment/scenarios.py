"""Declared equipment timelines for the native `effects` mode and the Lean replay. Every tick is a
complete equipment state; the same original Player object lives through a whole timeline.
kinds: "exact"   every field the original changes must be modelled and equal;
       "flagged" at least one worn item or the set is outside the supported list: the replay checks the
                 set name, the unsupported report and the generic fields only when stated.
usage: scenarios.py  -> scenarios.json"""
import json, random
from pathlib import Path
HERE = Path(__file__).resolve().parent
T = json.loads((HERE / "tables.json").read_text())
rows = {r[0]: r for r in T["equippable"]}
plain = T["plain"]
kind = lambda t, bit: bool(rows[t][3] & bit)
HEAD, BODY, LEGS, ACC = 1, 2, 4, 8
ACCESSORIES = [54, 405, 128, 53, 987, 857, 111, 158, 285, 212, 211, 156, 193, 159, 187, 953, 975, 223, 2423, 49, 216]
TRANSLATED_SETS = ["Wood", "MetalTier1", "MetalTier2", "Platinum", "AshWood", "Cactus", "Pumpkin", "Gladiator", "Ninja", "Fossil",
                   "Necro", "Jungle", "Meteor", "ShadowScale", "Crimson", "Mining", "Angler", "Wizard", "MagicHat"]

def tick(armor=(), loadouts=(), extra=False, hide=()):
    return dict(armor=[list(a) + [0] * (3 - len(a)) for a in armor], loadouts=[list(l) for l in loadouts],
                extraAccessory=extra, hide=list(hide))

def timeline(name, ticks, kind="exact", gameMode=0, gameMenu=False, myPlayer=0, life=100, mana=20, pre=None):
    """pre: player fields written between ResetEffects and UpdateEquips in every update, standing in for
    what Update's buff step adds there; floats are given as IEEE bits."""
    return dict(name=name, kind=kind, gameMode=gameMode, gameMenu=gameMenu, myPlayer=myPlayer, statLifeMax=life,
                statManaMax=mana, pre=pre or {}, ticks=ticks)

def slot_of(t):
    return 0 if kind(t, HEAD) else 1 if kind(t, BODY) else 2 if kind(t, LEGS) else 3

out = []
# 1. the early armor progression, one slot changing per update, sets completing and breaking
early = [(89, 80, 76), (687, 688, 689), (90, 81, 77), (954, 81, 77), (690, 691, 692), (91, 82, 78), (693, 694, 695),
         (92, 83, 79), (955, 83, 79), (696, 697, 698), (727, 728, 729), (733, 734, 735), (730, 731, 732), (736, 737, 738),
         (924, 925, 926), (2509, 2510, 2511), (2512, 2513, 2514), (894, 895, 896), (1731, 1732, 1733)]
ticks, cur = [tick()], [0, 0, 0]
for triple in early:
    for k in range(3):
        cur[k] = triple[k]
        ticks.append(tick([(s, t) for s, t in enumerate(cur) if t]))
for k in range(3):
    cur[k] = 0
    ticks.append(tick([(s, t) for s, t in enumerate(cur) if t]))
out.append(timeline("armor-progression", ticks))
# 2. accessories one by one with every accessory prefix, on top of a gold set
ticks, acc = [], {}
for n, a in enumerate(ACCESSORIES):
    acc[3 + n % 5] = (a, 62 + n % 19)
    ticks.append(tick([(0, 92), (1, 83), (2, 79)] + [(s, t, p) for s, (t, p) in sorted(acc.items())], hide=[3 + n % 5] if n % 3 == 0 else []))
for p in range(62, 81):
    ticks.append(tick([(3, 285, p), (4, 216, p), (5, 49, 62 + (p + 7) % 19)]))
out.append(timeline("accessories-and-prefixes", ticks))
# 3. every plain item and every translated item alone in its slot
out.append(timeline("every-supported-item-alone", [tick([(slot_of(t), t)]) for t in plain + ACCESSORIES + [268]]))
# 4. every registered set, complete
sets = T["sets"]
def wear(h, b, l):
    return [(s, t) for s, t in ((0, h), (1, b), (2, l)) if t]
exact, flagged = [], []
for h, b, l, effect in sets:
    ok = effect in TRANSLATED_SETS and all(t == 0 or t in plain or t == 268 for t in (h, b, l))
    (exact if ok else flagged).append(tick(wear(h, b, l)))
out.append(timeline("registered-sets-supported", exact))
out.append(timeline("registered-sets-flagged", flagged, kind="flagged"))
# 5. mixed pieces of different sets (set detection), seeded
rng = random.Random(326)
heads = sorted({s[0] for s in sets if s[0]}); bodies = sorted({s[1] for s in sets if s[1]}); legs = sorted({s[2] for s in sets if s[2]})
ticks = []
for _ in range(400):
    h, b, l, _e = rng.choice(sets)
    pick = lambda own, pool: own if rng.random() < 0.6 else (0 if rng.random() < 0.3 else rng.choice(pool))
    ticks.append(tick(wear(pick(h, heads), pick(b, bodies), pick(l, legs))))
out.append(timeline("mixed-set-pieces", ticks, kind="flagged"))
# 6. slot rules: Demon Heart slot, Master slot, expert-only, wrong kinds, vanity slots
slots = [tick([(8, 212)]), tick([(8, 212)], extra=True), tick([(9, 285)]), tick([(9, 285)], extra=True),
         tick([(0, 79)]), tick([(1, 92)]), tick([(2, 83)]), tick([(0, 285)]), tick([(3, 92)]), tick([(4, 83)]),
         tick([(10, 92), (11, 83), (12, 79)]), tick([(13, 54), (14, 158), (19, 212)]), tick([(18, 54)], extra=True),
         tick([(3, 54), (4, 54)]), tick([(3, 953), (4, 975), (5, 953)]), tick([(3, 285), (4, 212), (5, 285, 76), (6, 212, 73), (7, 285)])]
for mode, name in ((0, "classic"), (1, "expert"), (2, "master")):
    out.append(timeline("slot-rules-" + name, slots, gameMode=mode))
out.append(timeline("slot-rules-menu", slots, gameMenu=True))
out.append(timeline("expert-only-classic", [tick([(3, 3097)]), tick([(3, 3097), (4, 285)])], kind="flagged"))
out.append(timeline("expert-only-expert", [tick([(3, 3097)]), tick([(3, 3097), (4, 285)])], kind="flagged", gameMode=1))
# 7. favourited armor of another loadout fills an empty slot
share = [tick([(1, 83), (2, 79)], loadouts=[(0, 0, 92, True)]), tick([(1, 83), (2, 79)], loadouts=[(0, 0, 92, False)]),
         tick([(1, 83), (2, 79)], loadouts=[(2, 0, 92, True)]), tick([(0, 91), (1, 83), (2, 79)], loadouts=[(1, 0, 92, True)]),
         tick([(1, 83), (2, 79)], loadouts=[(0, 0, 83, True)]), tick([(1, 83), (2, 79)], loadouts=[(0, 0, 83, True), (1, 0, 92, True)]),
         tick([(1, 83), (2, 79), (10, 92)], loadouts=[(0, 0, 92, True)]), tick([(1, 83), (2, 79), (11, 92)], loadouts=[(0, 0, 92, True)]),
         tick([], loadouts=[(0, 0, 89, True), (1, 1, 80, True), (2, 2, 76, True)]), tick([], loadouts=[(0, 0, 89, True), (0, 1, 80, True), (0, 2, 76, False)]),
         tick([(0, 727)], loadouts=[(0, 1, 728, True), (1, 2, 729, True), (1, 1, 83, True)]),
         tick([(1, 83), (2, 79)], loadouts=[(0, 0, 205, True)]), tick([(1, 83), (2, 79), (10, 205)], loadouts=[(0, 0, 205, True)])]
out.append(timeline("loadout-shared-armor", share))
out.append(timeline("loadout-shared-accessory", [tick([(0, 92)], loadouts=[(0, 3, 285, True)]), tick([(3, 212)], loadouts=[(1, 3, 285, True), (1, 4, 54, True)])], kind="flagged"))
# 8. other players and other base stats
out.append(timeline("not-the-local-player", [tick([(3, 158)]), tick([(3, 158), (4, 111)])], myPlayer=1))
out.append(timeline("large-life-and-mana", [tick([(3, 111, 66), (4, 111)]), tick([(0, 92), (1, 83), (2, 79), (3, 49)])], life=500, mana=200))
# 8b. equipment on top of values a buff step left (order of the float additions)
PRE = dict(statDefense=8, lifeRegen=4, meleeCrit=14, moveSpeed=1067450368, meleeSpeed=1066192077, meleeDamage=1066611507,
           rangedDamage=1066192077, magicDamage=1065772646, minionDamage=1067030938, manaCost=1063675494, pickSpeed=1061158912)
after = [tick([(3, 285, 76), (4, 212, 74), (5, 211, 80), (6, 223, 72), (7, 49, 68)]), tick([(0, 1731), (1, 1732), (2, 1733), (3, 285), (4, 212)]),
         tick([(0, 92), (1, 83), (2, 79), (3, 156, 65), (4, 193, 62), (5, 111, 66)]), tick([(0, 88), (1, 694), (2, 695), (3, 2423), (4, 953), (5, 975)]),
         tick([(3, 285, 73), (4, 285, 74), (5, 285, 75), (6, 285, 76), (7, 212, 69)]), tick([])]
out.append(timeline("after-buff-values", after, pre=PRE))
# 9. soak: random supported equipment, prefixes, hidden flags and the Demon Heart flag
pool_h = [t for t in plain if kind(t, HEAD)] + [268]; pool_b = [t for t in plain if kind(t, BODY)]; pool_l = [t for t in plain if kind(t, LEGS)]
pool_a = ACCESSORIES + [t for t in plain if kind(t, ACC)]
for mode, name, n in ((0, "classic", 900), (1, "expert", 500), (2, "master", 300)):
    ticks = []
    for _ in range(n):
        armor = []
        for s, pool in ((0, pool_h), (1, pool_b), (2, pool_l)):
            if rng.random() < 0.8:
                armor.append((s, rng.choice(pool)))
        for s in range(3, 10):
            if rng.random() < 0.6:
                a = rng.choice(pool_a)
                # vanity accessories take no prefix in the original (Item.Prefix refuses)
                armor.append((s, a, 0 if rows[a][3] & 64 else rng.choice([0, 0] + list(range(62, 81)))))
        ticks.append(tick(armor, extra=rng.random() < 0.5, hide=[s for s in range(10) if rng.random() < 0.2]))
    out.append(timeline("soak-" + name, ticks, gameMode=mode))
(HERE / "scenarios.json").write_text(json.dumps(dict(timelines=out)) + "\n")
print(len(out), "timelines,", sum(len(t["ticks"]) for t in out), "updates;", {t["name"]: len(t["ticks"]) for t in out})
