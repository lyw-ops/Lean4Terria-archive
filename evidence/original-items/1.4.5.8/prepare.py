"""Normalize the native host's world item logs into comparison records."""
import json
import sys


def bits(row, field):
    return [int(x, 16) for x in row[field + "_bits"]]


def drops(tick, phase, items):
    return [
        dict(slot=item["slot"], item=item["type"], count=item["stack"],
             position=bits(row, "position"), velocity=bits(row, "velocity"),
             grabbed=row["beingGrabbed"], age=row["timeSinceItemSpawned"], wet=row["wet"])
        for item in tick[items]
        for row in [tick[phase][str(item["slot"])]]
    ]


def prepare(scenario):
    return dict(name=scenario["name"], target=scenario["target"],
                initial=scenario["inventory_before"], initialTile=scenario["target_before"][0],
                replaced=scenario["placed"] is not None,
                frames=[dict(position=bits(t["player"], "position"),
                             velocity=bits(t["player"], "velocity"), slots=t["inv"],
                             grabbed=drops(t, "witems_after_players", "items_after_players"),
                             updated=drops(t, "witems", "items_after_items"),
                             target=t["target_tile"][0] if t["target_tile"][1] else None,
                             mining=t["player"]["controlUseItem"], left=t["player"]["controlLeft"],
                             right=t["player"]["controlRight"], jump=t["player"]["controlJump"])
                        for t in scenario["ticks"]])


with open(sys.argv[1]) as source:
    print(json.dumps([prepare(s) for s in json.load(source)], separators=(",", ":")))
