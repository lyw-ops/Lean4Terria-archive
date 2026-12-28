"""Third declared scenario set, aimed at branches the first two sets left without a witness (found by the negative
controls): the spot search's surface clamp, its x > 10 margin, the three-row standing test against an overhang, a room
whose best score is exactly 0, and the AnyNPCs veto after IsThereASpawnablePrioritizedTownNPC. usage: gen_extra2.py OUT.json"""
import json, sys
from pathlib import Path
src = (Path(__file__).resolve().parent / "gen.py").read_text()
ns = {"__name__": "gen"}
exec(compile(src[:src.index("MONEY_SILVER_50 = ")], "gen.py", "exec"), ns)
base, house, player, npc = ns["base"], ns["house"], ns["player"], ns["npc"]
MONEY = [(0, 72, 50)]
cases = []

# 1. surface clamp: the home is seen, the first unseen column to the right is a pit whose floor is below worldSurface
for nm, pit in (("search-pit-right", range(205, 235)), ("search-pit-both", list(range(205, 235)) + list(range(70, 100))), ("search-no-pit", [])):
    c = base(nm); h = house(c, 150, 150); npc(c, 0, 22, home=(25, 149)); player(c, tx=152, ty=149, inv=MONEY)
    for x in pit: c["ground"][x] = 175
    c["ops"] = [["census"], ["try", *h]]; cases.append(c)
# 2. world margin: the only unseen standing column within reach is x = 11
for nm, px in (("search-margin-11", 76), ("search-margin-12", 77), ("search-margin-10", 75)):
    c = base(nm); h = house(c, 74, 150); npc(c, 0, 22, home=(25, 149)); player(c, tx=px, ty=149, inv=MONEY)
    for x in range(100, 320): c["ground"][x] = -1
    c["ops"] = [["census"], ["try", *h]]; cases.append(c)
# 3. standing room: the player sees the home from 63 tiles away, so the column two to the right is the first unseen one;
#    a solid block three tiles above its floor (above the scan start) rejects it
for nm, block in (("search-overhang-3", (155, 147)), ("search-overhang-2", (155, 148)), ("search-overhang-none", None), ("search-overhang-left", (153, 147))):
    c = base(nm); h = house(c, 150, 150); npc(c, 0, 22, home=(25, 149)); player(c, tx=89, ty=149, inv=MONEY)
    if block: c["tiles"].append([block[0], block[1], 30, 0, 0, 4, False])
    c["ops"] = [["census"], ["try", 151, 146]]; cases.append(c)
    c = base(nm + "-far"); h = house(c, 150, 150); npc(c, 0, 22, home=(25, 149)); player(c, tx=215, ty=149, inv=MONEY)
    if block: c["tiles"].append([block[0] - 2 * (block[0] - 152), block[1], 30, 0, 0, 4, False])
    c["ops"] = [["census"], ["try", 157, 146]]; cases.append(c)
# 4. a room whose best spot scores exactly 0: corruption under the house drags every spot to <= 0 (but > -250)
for nm, n in (("evil-zero-score", 200), ("evil-just-under", 49), ("evil-50", 50), ("evil-299", 299), ("evil-300", 300)):
    c = base(nm); h = house(c, 150, 150); npc(c, 0, 22, home=(25, 149)); player(c, tx=20, inv=MONEY)
    k = 0
    for y in range(152, 170):
        for x in range(120, 190):
            if k < n: c["tiles"].append([x, y, 25, 0, 0, 0, False]); k += 1
    c["ops"] = [["census"], ["try", *h]]; cases.append(c)
# 5. AnyNPCs veto at SpawnTownNPC IL_0121: the prioritized Truffle lives elsewhere, the room is on the surface (its
#    special condition fails), IsThereASpawnablePrioritizedTownNPC finds a town pet
for nm, pri, can, alive in (("veto-truffle-alive-pet", 160, [637], [(1, 160)]), ("veto-truffle-dead-pet", 160, [637], []),
                            ("veto-truffle-alive-merchant", 160, [17], [(1, 160)]), ("veto-truffle-alive-hasroom", 160, [19], [(1, 160)])):
    c = base(nm); c["world"]["flags"]["hardMode"] = True; h = house(c, 150, 150); npc(c, 0, 22, home=(25, 149))
    for s, t in alive: npc(c, s, t, home=(30, 149))
    player(c, tx=20); c["statics"].update(prioritized=pri, canSpawn=can)
    if nm.endswith("hasroom"): c["rooms"] = [[19, 60, 149]]
    c["ops"] = [["spawn", *h, True], ["setDelay", 19], ["try", *h]]; cases.append(c)

# 6. vertical screen edge: home (152, 150); its rectangle spans y 1769..3047 px, the player's hitbox (ty*16-26, 42 high)
for ty in (108, 109, 110, 111, 191, 192, 193):
    c = base(f"edge-vertical-{ty}"); h = house(c, 150, 150); npc(c, 0, 22, home=(25, 149)); player(c, tx=152, ty=ty, inv=MONEY)
    c["ops"] = [["census"], ["try", *h]]; cases.append(c)
for tx in (87, 88, 89, 216, 217):
    c = base(f"edge-horizontal-{tx}"); h = house(c, 150, 150); npc(c, 0, 22, home=(25, 149)); player(c, tx=tx, ty=149, inv=MONEY)
    c["ops"] = [["census"], ["try", *h]]; cases.append(c)
# 7. UpdatePrioritizedTownNPC exclusions: a homeless Truffle / Travelling Merchant first, then a homeless Nurse
for nm, first in (("prio-skips-truffle", 160), ("prio-skips-travelling-merchant", 368), ("prio-old-man-guard", None)):
    c = base(nm); h = house(c, 150, 150); npc(c, 0, 22, home=(25, 149))
    if first: npc(c, 1, first, homeless=True, at=(90, 149))
    npc(c, 2, 18, homeless=True, at=(95, 149)); npc(c, 3, 17, home=(30, 149)); player(c, tx=20)
    if first is None: c["statics"]["prioritized"] = 37
    c["ops"] = [["prio"], ["try", *h]]; cases.append(c)
# 8. CheckForHousesNearAPlayer with fractional positions: Center = position + (width/2f, height/2f), then >> 4
import struct
f32bits = lambda f: struct.unpack("<I", struct.pack("<f", f))[0]
for nm, fx, fy in (("houses-fraction-x", 152 * 16 + 5.5, 148 * 16 - 26), ("houses-fraction-x2", 152 * 16 + 6.25, 148 * 16 - 26.5), ("houses-fraction-y", 152 * 16, 148 * 16 - 23.75)):
    c = base(nm); h = house(c, 150, 150); npc(c, 0, 22, home=(25, 149)); player(c, tx=152, ty=148)
    c["players"][0]["x"] = f32bits(fx); c["players"][0]["y"] = f32bits(fy)
    c["ops"] = [["houses", g, 1] for g in range(4)]; cases.append(c)

Path(sys.argv[1]).write_text(json.dumps(dict(cases=cases), separators=(",", ":")))
print(len(cases), "cases")
