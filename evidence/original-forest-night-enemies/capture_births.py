"""Capture birth defaults for the five dry-trajectory net IDs."""
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from capture import load_world, make_host, prepare_world, snapshot
from meleelib import npc_reg, spawn_npc
from safeio import exclusive, native_process, private_run, sha

BIRTHS = (3, -28, 189, 2, 194)
X, Y = 33640, 4832
FIELDS = {
    "active": "bool", "type": "i32", "netID": "i32", "direction": "i32", "directionY": "i32",
    "spriteDirection": "i32", "target": "i32", "oldTarget": "i32", "timeLeft": "i32",
    "position": "vec2", "width": "i32", "height": "i32", "noGravity": "bool",
    "noTileCollide": "bool", "life": "i32", "lifeMax": "i32", "damage": "i32", "defDamage": "i32",
    "defense": "i32", "defDefense": "i32", "scale": "f32", "value": "f32",
    "knockBackResist": "f32", "alpha": "i32", "npcSlots": "f32", "netUpdate": "bool",
}

with private_run("birth-defaults") as (run, _):
    world, world_hash = prepare_world(run, 42, 0, 753.0)
    host = make_host(run)
    s = load_world(world)
    for slot, net_id in enumerate(BIRTHS, 2):
        spawn_npc(s, f"slot-{net_id}", X, Y, net_id)
        snapshot(s, str(net_id), lambda s: npc_reg(s, slot), FIELDS)
    binary, _ = native_process(host, run, s.end())
    assert sha(world) == world_hash
    fields = {k: v["ret"] if isinstance(v, dict) and "ret" in v else v for k, v in s.decode(binary)}
    births = []
    for slot, net_id in enumerate(BIRTHS, 2):
        assert fields[f"slot-{net_id}"] == slot
        values = {field: fields[f"{net_id}.{field}"] for field in FIELDS}
        assert values["netID"] == net_id
        births.append(dict(x=X, y=Y, slot=slot, **values))
    exclusive(run / "births.json", (json.dumps(births, indent=2) + "\n").encode())
    print(run / "births.json")
