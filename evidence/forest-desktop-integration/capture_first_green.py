"""Opening NPC, player, and RNG samples on unedited seed-42 terrain.

The installed 1.4.5.8 host runs the same opening phases as fw_desktop.
The only change to the input file is the two-byte seed string.
"""
import json
import struct
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "original-forest-spawn/1.4.5.8/probe"))
import fullworld as probe
from forestlib import npc_reg, regf, regval, rng_capture
from craftlib import sets
from droplib import client_init
from uni import UnifiedRandom
from placelib import draws_between
from plrlib import HOST, OSX, run_host

seed = int(sys.argv[1])
frames = int(sys.argv[2])
name = f"seed{seed}-first-green"
source = root.parent / "original-forest-guide/seed42-small-copy.wld"
archive = bytearray(source.read_bytes())
section, = struct.unpack_from("<I", archive, 26)
offset = section + 1 + archive[section]
assert archive[offset:offset+3] == b"\x0242"
archive[offset+1:offset+3] = str(seed).encode()
save = root / f"seed{seed}-natural-test.wld"
save.write_bytes(archive)
probe.SOURCE = str(save)
probe.WORK = str(root)
probe.SLOTS = range(6)
native_npcs = probe.npcs
native_player = probe.player_frame


def desktop_liquid_base(stream, world):
    stream.info()
    stream.setf("Main", "dedServ", "bool", True)
    stream.new_main()
    stream.callstatic("Terraria.Lang", "InitializeLegacyLocalization")
    stream.callmain("Initialize")
    sets(stream, "Terraria.Liquid", "cycles", "i32", 7)
    sets(stream, "Terraria.Liquid", "curMaxLiquid", "i32", 25000)
    stream.seed(probe.LOAD_SEED)
    stream.set_world(world)
    stream.callstatic("Terraria.WorldGen", "serverLoadWorldCallBack")
    stream.setf("Main", "netMode", "i32", 0)
    client_init(stream)


def snapshot_count(stream, label):
    probe.player_reg(stream)
    regf(stream, "nearbyActiveNPCs")
    regval(stream, label + ".nearby", "f32")


def measured_player(stream, label):
    native_player(stream, label)
    if label.endswith(".P"):
        snapshot_count(stream, label)


def measured_npcs(stream, label, *args):
    native_npcs(stream, label, *args)
    if label.endswith(".N"):
        rng_capture(stream, label + ".rng.")
        snapshot_count(stream, label)
        extra = (("type", "i32"), ("position", "vec2"), ("velocity", "vec2"), ("life", "i32"),
                 ("target", "i32"), ("timeLeft", "i32"), ("direction", "i32"), ("directionY", "i32"),
                 ("spriteDirection", "i32"), ("wet", "bool"), ("collideX", "bool"), ("collideY", "bool"),
                 ("rotation", "f32"))
        native_npcs(stream, label, list(extra), [("ai", i) for i in range(4)])
        for slot in range(4):
            npc_reg(stream, slot)
            regf(stream, "frameCounter")
            stream.b += bytes([82, 6])
            stream.plan.append((f"{label}.n{slot}.frameCounter", "<Q"))
            for member in ("Y",):
                npc_reg(stream, slot)
                regf(stream, "frame")
                regf(stream, member)
                regval(stream, f"{label}.n{slot}.frame{member}", "i32")


probe.base = desktop_liquid_base
probe.npcs = measured_npcs
probe.player_frame = measured_player
stream, _ = probe.build(name, frames, False, True, True)
(root / f"{name}.save/Players").mkdir(parents=True, exist_ok=True)
raw, log, ok = run_host(HOST, OSX, str(root), name, stream.end(), check=False)
(root / f"{name}.host.log").write_text(log)
if not ok:
    raise RuntimeError(log[-4000:])
data = {k: v["ret"] if isinstance(v, dict) and "ret" in v else v for k,v in stream.decode(raw)}
assert data["seed"] == seed

# Index the flat probe once rather than scanning the whole file for each slot.
actors = {}
for k,v in data.items():
    parts = k.split(".")
    if len(parts)==4 and parts[1] in ("P","S","N") and parts[2].startswith("n"):
        frame, stage, slot, field = parts
        actors.setdefault((frame,stage,slot),{})[field] = v

next_slot = None
rows = []
cursor = 0
npc_cursor = 0
npc_previous = UnifiedRandom(seed).seed
for f in range(1, frames+1):
    prefix=f"f{f}"
    a = [data[f"{prefix}.r0.rng{i}"] for i in range(56)]
    b = [data[f"{prefix}.r1.rng{i}"] for i in range(56)]
    draws, cursor = draws_between(cursor, a, b)
    assert draws is not None
    npc_rng = [data[f"{prefix}.N.rng.rng{i}"] for i in range(56)]
    npc_draws, npc_cursor = draws_between(npc_cursor, npc_previous, npc_rng)
    assert npc_draws is not None
    npc_previous = npc_rng
    actor = lambda stage, slot: actors.get((prefix, stage, f"n{slot}"),{})
    added = [(slot,actor("S",slot)) for slot in range(2,6)
             if actor("S",slot).get("active") and not actor("P",slot).get("active")]
    assert all(k in data for k in (f"{prefix}.P.pl.position", f"{prefix}.P.pl.afkCounter"))
    rows.append(dict(frame=f, added=added, rng=b, cursor=cursor, draws=draws,
                     npcRng=npc_rng, npcCursor=npc_cursor, npcDraws=npc_draws,
                     beforeNPCs=data[f"{prefix}.P.nearby"], afterNPCs=data[f"{prefix}.N.nearby"],
                     player=data[f"{prefix}.P.pl.position"],
                     afk=data[f"{prefix}.P.pl.afkCounter"],
                     nativeTown=int(data[f"{prefix}.P.pl.townNPCs"]),
                     actors=[actor("N",slot) for slot in range(6)]))
    green = next((entry for entry in added if entry[1]["netID"] == -3), None)
    if green and next_slot is None:
        next_slot = (f, green)
assert next_slot, "The reference interval must include a Green Slime"
(root / f"{name}.json").write_text(json.dumps(rows, separators=(",", ":")) + "\n")
print("seed",seed,"first Green Slime",next_slot,"frames",frames)
