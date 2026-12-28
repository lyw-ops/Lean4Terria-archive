from collections import Counter
from pathlib import Path
import json
import sys

from banklib import BANKS, CStream, cells2, dump_all, load_plr_as_local, parse_all, run_named, sha

trial = Path(sys.argv[1])
receipt = Path(sys.argv[2])
box = (2055, 291, 2062, 296)
extended = "extended" in sys.argv[3:]
stem = "bank-removal-extended" if extended else "bank-removal"

def capture(label):
    world = str(trial / f"{stem}-{label}.wld")
    character = str(trial / f"{stem}-{label}.plr")
    digests = sha(world), sha(character)
    stream = CStream()
    load_plr_as_local(stream, world, character)
    stream.gets("loadFailed", "Terraria.WorldGen", "loadFailed", "bool")
    stream.callm2("valid", "static", "IsValidWorld",
                  [("str", world), ("bool", False)], ret="bool",
                  static_type="Terraria.IO.WorldFile")
    stream.dump2("region", *box)
    dump_all(stream, "player")
    results, _ = run_named(f"root_desktop_{stem}_{label}", stream)
    values = dict(results)
    assert not values["loadFailed"] and values["valid"]["ret"], f"Original rejected the {label} world"
    assert digests == (sha(world), sha(character)), f"Loading modified the {label} fixture"
    return parse_all(results, "player"), cells2(values["region"], *box)

before, old_tiles = capture("input")
after, new_tiles = capture("played")
assert all(before[bank] == after[bank] for bank in BANKS), "Stored items differ after furniture mining"
assert before["IsVoidVaultEnabled"] == after["IsVoidVaultEnabled"], "Void Bag changed mode"
def counts(items):
    return Counter({item["type"]: sum(s["stack"] for s in items if s["type"] == item["type"])
                    for item in items})
additions = counts(after["inventory"])
additions.subtract(counts(before["inventory"]))
expected_items = {2: 1, 346: 1, 3813: 1} if extended else {36: 1, 87: 1, 4076: 1}
assert {item: n for item, n in additions.items() if n} == expected_items, additions
removed = [(x, y, old["type"]) for (x, y), old in old_tiles.items()
           if old["active"] and not new_tiles[x, y]["active"]]
expected = {(x, y, 491) for x in range(2056, 2059) for y in range(293, 296)}
expected |= {(x, 294, 29) for x in (2060, 2061)}
expected |= {(x, 295, 18) for x in (2060, 2061)}
if extended:
    expected = {(x, y, 463) for x in range(2056, 2059) for y in range(292, 296)}
    expected |= {(x, y, 97) for x in (2060, 2061) for y in (294, 295)}
    expected.add((2057, 296, 2))
assert set(removed) == expected, removed
receipt.write_text(json.dumps(dict(accepted=True, unchangedBanks=list(BANKS),
    pickedUp={str(item): n for item, n in additions.items() if n},
    removedTiles=removed, **after), indent=2) + "\n")
print(f"Both original saves loaded, {len(removed)} expected tiles disappeared, and the four banks match.")
