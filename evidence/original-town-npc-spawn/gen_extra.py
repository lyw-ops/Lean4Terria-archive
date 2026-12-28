"""Second declared scenario set: branches the first set reaches rarely or never (exact-home occupancy, stink bug
blockers, town pets, Truffle under a mushroom roof, IsThereASpawnablePrioritizedTownNPC orderings, Old Man slot 0,
CheckForHousesNearAPlayer round robin). Reuses gen.py's builders. usage: gen_extra.py OUT.json"""
import json, sys
from pathlib import Path
src = (Path(__file__).resolve().parent / "gen.py").read_text()
ns = {"__name__": "gen"}
exec(compile(src[:src.index("MONEY_SILVER_50 = ")], "gen.py", "exec"), ns)
base, house, player, npc, rng = ns["base"], ns["house"], ns["player"], ns["npc"], ns["rng"]
MONEY = [(0, 72, 50)]
cases = []

def add(c): cases.append(c)

# exact-home occupancy (IsRoomConsideredAlreadyOccupied), no census in between so QuickFindHome does not move anyone
for nm, t in (("occupied-exact-merchant", 17), ("occupied-exact-cat", 637), ("occupied-exact-dryad", 20)):
    c = base(nm); h = house(c, 150, 150); npc(c, 0, 22, home=(25, 149)); npc(c, 1, t, home=(152, 150)); player(c, tx=20)
    c["statics"].update(prioritized=18, canSpawn=[18]); c["ops"] = [["spawn", *h, True], ["setDelay", 19], ["try", *h]]; add(c)
    c = base(nm + "-other-spot"); h = house(c, 150, 150); npc(c, 0, 22, home=(25, 149)); npc(c, 1, t, home=(155, 150)); player(c, tx=20)
    c["statics"].update(prioritized=18, canSpawn=[18]); c["ops"] = [["spawn", *h, True]]; add(c)
# stink bug blocker tiles 630 / 631 inside the room
for nm, tile in (("stinkbug", 630), ("echo-stinkbug", 631)):
    c = base(nm); h = house(c, 150, 150); c["tiles"].append([157, 146, tile, 0, 0, 4, False]); npc(c, 0, 22, home=(25, 149)); player(c, tx=20, inv=MONEY)
    c["ops"] = [["census"], ["try", *h]]; add(c)
    c = base(nm + "-pet-with-room"); h = house(c, 150, 150); c["tiles"].append([157, 146, tile, 0, 0, 4, False]); npc(c, 0, 22, home=(25, 149)); player(c, tx=20)
    c["world"]["flags"]["boughtCat"] = True; c["rooms"] = [[637, 152, 150]]; c["ops"] = [["census"], ["try", *h]]; add(c)
    c = base(nm + "-pet-no-room"); h = house(c, 150, 150); c["tiles"].append([157, 146, tile, 0, 0, 4, False]); npc(c, 0, 22, home=(25, 149)); player(c, tx=20)
    c["world"]["flags"]["boughtCat"] = True; c["ops"] = [["census"], ["try", *h]]; add(c)
# town pets and town slimes arriving (three NewNPC draws for the cat, dog and bunny)
for nm, fl, t in (("pet-cat", "boughtCat", 637), ("pet-dog", "boughtDog", 638), ("pet-bunny", "boughtBunny", 656), ("slime-blue", "unlockedSlimeBlueSpawn", 670)):
    c = base(nm); h = house(c, 150, 150); npc(c, 0, 22, home=(25, 149)); player(c, tx=20)
    c["world"]["flags"][fl] = True; c["ops"] = [["census"], ["try", *h], ["census"], ["setDelay", 19], ["try", *h]]; add(c)
    c = base(nm + "-shares-merchant-room"); h = house(c, 150, 150); npc(c, 0, 22, home=(25, 149)); npc(c, 1, 17, home=(152, 150)); player(c, tx=20)
    c["world"]["flags"][fl] = True; c["ops"] = [["try", *h], ["census"], ["setDelay", 19], ["try", *h]]; add(c)
# the Truffle: hard mode, a room below the surface with mushroom grass around it
for nm, n70, unl in (("truffle-mushrooms", 400, False), ("truffle-few-mushrooms", 60, False), ("truffle-unlocked-surface", 0, True)):
    c = base(nm, ws=140.0); h = house(c, 150, 150); c["world"]["flags"]["hardMode"] = True; c["world"]["unlocked"]["unlockedTruffleSpawn"] = unl
    k = 0
    for y in range(152, 170):
        for x in range(120, 190):
            if k < n70: c["tiles"].append([x, y, 70, 0, 0, 0, False]); k += 1
    for s, t in enumerate((22, 17, 18, 19, 20)): npc(c, s, t, home=(25 + 5 * s, 149))
    player(c, tx=20); c["ops"] = [["census"], ["try", *h], ["census"]]; add(c)
# IsThereASpawnablePrioritizedTownNPC orderings
c = base("prioritized-hasroom-lower-id"); h = house(c, 150, 150); h2 = house(c, 200, 150); npc(c, 0, 22, home=(25, 149)); player(c, tx=20)
c["statics"].update(prioritized=19, canSpawn=[17, 19]); c["rooms"] = [[17, 202, 150]]; c["ops"] = [["try", *h]]; add(c)
c = base("prioritized-anynpcs-clears"); h = house(c, 150, 150); npc(c, 0, 22, home=(25, 149)); npc(c, 1, 17, home=(30, 149)); player(c, tx=20)
c["statics"].update(prioritized=18, canSpawn=[17, 18, 19]); c["ops"] = [["spawn", *h, True]]; add(c)
c = base("prioritized-occupant-of-room"); h = house(c, 150, 150); npc(c, 0, 22, home=(25, 149)); player(c, tx=20)
c["statics"].update(prioritized=19, canSpawn=[18, 19, 20]); c["rooms"] = [[20, 152, 150], [18, 152, 150]]; c["ops"] = [["try", *h]]; add(c)
c = base("prioritized-zero-pet"); h = house(c, 150, 150); npc(c, 0, 22, home=(25, 149)); player(c, tx=20)
c["statics"].update(prioritized=0, canSpawn=[638]); c["ops"] = [["spawn", *h, True]]; add(c)
c = base("prioritized-none"); h = house(c, 150, 150); npc(c, 0, 22, home=(25, 149)); player(c, tx=20)
c["statics"].update(prioritized=19, canSpawn=[18]); c["ops"] = [["spawn", *h, True]]; add(c)
c = base("alternate-room-occupied"); h = house(c, 150, 150); h2 = house(c, 200, 150); npc(c, 0, 22, home=(25, 149)); npc(c, 1, 19, home=(202, 150)); player(c, tx=20, inv=MONEY)
c["rooms"] = [[17, 202, 150]]; c["ops"] = [["census"], ["try", *h]]; add(c)
c = base("alternate-room-visible"); h = house(c, 150, 150); h2 = house(c, 200, 150); npc(c, 0, 22, home=(25, 149)); player(c, tx=200, ty=149, inv=MONEY)
c["rooms"] = [[17, 202, 150]]; c["ops"] = [["census"], ["try", *h]]; add(c)
# homeless NPCs and CheckForHousesNearAPlayer
c = base("houses-round-robin"); h = house(c, 150, 150); h2 = house(c, 60, 150); npc(c, 0, 22, home=(25, 149)); npc(c, 1, 17, homeless=True, at=(100, 149))
player(c, 0, tx=280, ty=149); player(c, 2, tx=60, ty=148); player(c, 5, tx=152, ty=148)
c["ops"] = [["prio"]] + [["houses", g, a] for g, a in ((0, 3), (1, 3), (2, 3), (7, 3), (4000000000, 3), (5, 0), (5, 1), (11, 2))]; add(c)
c = base("houses-no-wall-near"); h = house(c, 150, 150); npc(c, 0, 22, home=(25, 149)); npc(c, 1, 18, homeless=True, at=(100, 149)); player(c, tx=20, ty=149)
c["ops"] = [["prio"], ["houses", 0, 1], ["houses", 1, 1]]; add(c)
c = base("houses-lastfoundhouse"); h = house(c, 150, 150); npc(c, 0, 22, home=(25, 149)); player(c, tx=152, ty=148)
c["ops"] = [["houses", 3, 1], ["houses", 4, 1]]; add(c)
c = base("houses-homeless-timeout"); h = house(c, 150, 150); npc(c, 0, 22, home=(25, 149)); npc(c, 1, 17, homeless=True, timeout=10, at=(100, 149)); player(c, tx=152, ty=148)
c["statics"]["prioritized"] = 17; c["ops"] = [["houses", 3, 1], ["prio"], ["houses", 4, 1]]; add(c)
c = base("houses-edge"); h = house(c, 14, 150); npc(c, 0, 22, home=(25, 149)); npc(c, 1, 18, homeless=True, at=(100, 149)); player(c, tx=12, ty=148)
c["ops"] = [["prio"], ["houses", 0, 1]]; add(c)
# the Old Man in slot 0
c = base("old-man-slot0"); c["world"]["dungeonX"] = 250; c["world"]["dungeonY"] = 140; h = house(c, 150, 150); npc(c, 3, 22, home=(25, 149)); player(c, tx=20)
c["ops"] = [["census"], ["census"]]; c["statics"]["checkForSpawns"] = 7199; add(c)
c = base("old-man-skeletron"); c["world"]["dungeonX"] = 250; c["world"]["dungeonY"] = 140; c["world"]["flags"]["downedBoss3"] = True; h = house(c, 150, 150); npc(c, 3, 22, home=(25, 149)); player(c, tx=20)
c["ops"] = [["census"], ["try", *h]]; add(c)
# merchant money boundaries in one census each
for nm, inv in (("coins-4999-copper", [(0, 71, 4999)]), ("coins-5000-copper", [(57, 71, 5000)]), ("coins-slot58-ignored", []),
                ("coins-mixed", [(0, 71, 99), (1, 72, 49), (2, 71, 1)]), ("coins-platinum", [(10, 74, 1)]), ("coins-overflow", [(0, 74, 9999), (1, 74, 9999)]),
                ("coins-zero-stack", [(0, 73, 0)])):
    c = base(nm); h = house(c, 150, 150); npc(c, 0, 22, home=(25, 149)); player(c, tx=20, inv=inv)
    if nm == "coins-slot58-ignored": c["players"][0]["inv"] = [[58, 73, 5]]
    c["ops"] = [["census"], ["try", *h]]; add(c)
for life in (100, 119, 120, 121, 139, 140, 500):
    c = base(f"nurse-life-{life}-b"); h = house(c, 150, 150); npc(c, 0, 22, home=(25, 149)); npc(c, 1, 17, home=(30, 149)); player(c, tx=20, life=life)
    c["ops"] = [["census"], ["try", *h]]; add(c)
c = base("nurse-second-player"); h = house(c, 150, 150); npc(c, 0, 22, home=(25, 149)); npc(c, 1, 17, home=(30, 149)); player(c, 0, tx=20, life=100); player(c, 4, tx=300, life=140)
c["ops"] = [["census"], ["try", *h]]; add(c)

Path(sys.argv[1]).write_text(json.dumps(dict(cases=cases), separators=(",", ":")))
print(len(cases), "cases")
