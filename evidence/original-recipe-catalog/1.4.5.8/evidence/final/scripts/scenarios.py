"""Available-recipe scenarios (findrecipes.py).  Offsets in liquids / tiles are relative to the player tile."""
import json, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
CAT = json.load(open(os.path.join(HERE, "..", "out", "catalog.json")))

EARLY_INV = [(0, 9, 120), (1, 23, 30), (2, 3, 100), (3, 133, 50), (4, 12, 60), (5, 11, 60), (6, 700, 30), (7, 20, 30),
             (8, 22, 20), (9, 704, 10), (10, 8, 10), (11, 170, 20), (12, 2, 100), (13, 169, 40), (14, 225, 10), (15, 31, 5)]
COND_STATIONS = [13, 125, 305, 134, 18, 300, 114]
COND_INV = [(0, 31, 5), (1, 4459, 3), (2, 4827, 3), (3, 3186, 3), (4, 170, 10), (5, 751, 10), (6, 544, 1), (7, 557, 1),
            (8, 556, 1), (9, 126, 5), (10, 8, 200), (11, 313, 2), (12, 314, 2), (13, 318, 2), (14, 576, 1), (15, 9, 20)]
ALL_MET = dict(setters={"ZoneSnow": True, "ZoneGraveyard": True}, player_bools={"unlockedBiomeTorches": True},
               main_bools={"remixWorld": True, "getGoodWorld": True})

# massive: the 58 most used ingredients x 9999 carried, the next 80 in the two dungeon dressers, every station, all conditions
use = collections.Counter(a for r in CAT["recipes"] for a, _ in r["ingredients"])
top = [a for a, _ in use.most_common(138)]
ALL_STATIONS = sorted(int(t) for t in CAT["tileNames"])

S = [
    dict(name="empty", fixture="spawn", note="new character, nothing carried, no station"),
    dict(name="hand_wood", fixture="spawn", inv=[(0, 9, 30)], note="30 wood, by hand"),
    dict(name="shared_stack", fixture="spawn", inv=[(0, 9, 10), (1, 23, 1)],
         note="one wood stack of 10 meets the direct Wood entries and the Any Wood group entry of other recipes at once"),
    dict(name="early_stations", fixture="spawn", stations=[18, 17, 16], inv=EARLY_INV,
         note="work bench, furnace, iron anvil; early materials"),
    dict(name="inherited_stations", fixture="spawn", stations=[77, 134, 355], inv=EARLY_INV,
         note="hellforge (-> furnace -> campfire), mythril anvil (-> anvil), alchemy table (-> bottle)"),
    dict(name="dressers", fixture="dungeon", stations=[18, 16], chests={21: [(0, 9, 50), (1, 22, 10)], 24: [(0, 23, 20), (5, 9, 7)],
                                                                         8: [(0, 9, 999), (1, 170, 50)]},
         note="materials only in the two dressers (21 near, 24 behind a wall); locked chest 8 is not a source"),
    dict(name="dressers_nearby_off", fixture="dungeon", stations=[18, 16], nearby=False,
         chests={21: [(0, 9, 50), (1, 22, 10)], 24: [(0, 23, 20), (5, 9, 7)]}, note="Settings.CraftFromNearbyChests off"),
    dict(name="banks_open_chest", fixture="dungeon", stations=[18], chest=24, inv=[(0, 4131, 1)],
         tiles=[(2, 0, 29), (3, 0, 97)],
         banks={"bank4": [(0, 9, 20), (1, 23, 5)], "bank": [(0, 22, 5)], "bank2": [(0, 20, 3)]},
         chests={21: [(0, 9, 5)], 24: [(0, 3, 30)]},
         note="open dresser 24, void bag (bank4), piggy bank and safe tiles in range, dresser 21"),
    dict(name="multi_ingredient", fixture="spawn", stations=[114],
         inv=[(i, t, 1) for i, (t, _) in enumerate(CAT["recipes"][3561]["ingredients"])] +
             [(20 + i, t, 1) for i, (t, _) in enumerate(CAT["recipes"][3562]["ingredients"][:-1])],
         note="all 12 music boxes of recipe 3561; recipe 3562 one box short"),
    dict(name="groups", fixture="spawn", stations=[18, 16, 17],
         inv=[(0, 2503, 5), (1, 2504, 5), (2, 704, 12), (3, 23, 5), (4, 370, 3), (5, 408, 2), (6, 619, 4)],
         note="boreal 5 + palm 5 + ebonwood 4 = Any Wood 14 with no wood; lead bars for Any Iron Bar; ebonsand + pearlsand"),
    dict(name="conditions_missing", fixture="dungeon", stations=COND_STATIONS, inv=COND_INV,
         note="dungeon room (no liquid in reach): ingredients and stations of water / honey / lava / snow / graveyard / torch god / mechdusa recipes; no condition"),
    dict(name="conditions_met", fixture="dungeon", stations=COND_STATIONS, inv=COND_INV,
         liquids=[(-3, 1, 255, 0), (-2, 1, 255, 2), (5, 1, 255, 1)], **ALL_MET,
         note="water, honey, lava (>200) in range, ZoneSnow, ZoneGraveyard, unlockedBiomeTorches, remix+getGoodWorld"),
    dict(name="water_tile_low_liquid", fixture="dungeon", stations=COND_STATIONS, inv=COND_INV, tiles=[(-3, 1, 172)],
         liquids=[(-2, 1, 200, 2), (5, 1, 201, 1)],
         note="sink (CountsAsWaterForCrafting) instead of water; honey at exactly 200 (not enough), lava 201"),
    dict(name="massive", fixture="dungeon", stations=ALL_STATIONS,
         inv=[(i, t, 9999) for i, t in enumerate(top[:58])],
         chests={21: [(j, t, 9999) for j, t in enumerate(top[58:98])], 24: [(j, t, 9999) for j, t in enumerate(top[98:138])]},
         liquids=[(-3, 1, 255, 0), (-2, 1, 255, 2), (5, 1, 255, 1)], **ALL_MET,
         note="58 carried + 80 stored stacks of the most used ingredients, all 37 stations, all conditions"),
    dict(name="guide_wood", fixture="spawn", guide=9, inv=[(0, 9, 30)], note="guide slot: Wood"),
    dict(name="guide_lead_bar", fixture="spawn", guide=704, note="guide slot: Lead Bar (member of Any Iron Bar)"),
]
SCENARIOS = {s["name"]: s for s in S}
