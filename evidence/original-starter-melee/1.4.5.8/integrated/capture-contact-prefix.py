"""Count native draws before the first Update_NPCCollision call, in a separate IL fixture."""
import json
import shutil
import struct
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
native = root.parent / "native"
sys.path[:0] = [str(native), str(native / "tools")]
from cil_probe import Assembly, find_method
from melee_capture import CStream, FLOOR, OSX, PX, STAND, arena, collect_rng, draws_between, setup_native
from hostio import run_host
from meleelib import spawn_npc

original = (native / "host").resolve()
private = root / "contact-prefix-host"
if not private.is_dir():
    shutil.copytree(original, private, symlinks=True)
relative = Path("Probe.app/Contents/Resources/TerrariaServer.exe")
assembly = Assembly(original / relative)
code = assembly.off(find_method(assembly, "Terraria.Player", "Update")[0][3]) + 12
offset = code + 0x7185
assert assembly.d[offset:offset + 2] == bytes((0x02, 0x28))
token = struct.unpack_from("<I", assembly.d, offset + 2)[0]
assert "Update_NPCCollision" in str(assembly.token(token))
patched = bytearray(assembly.d)
patched[offset:offset + 6] = bytes((0x2A, 0, 0, 0, 0, 0))
destination = private / relative
destination.unlink()
destination.write_bytes(patched)

for name, idx in (("contact_left", 24), ("contact_right", 3507), ("contact_death", 24), ("contact_edge", 24)):
    path = root / "cases" / (name + ".json")
    case = json.loads(path.read_text())
    stream = CStream()
    setup_native(stream, [(0, idx, 1)], STAND, FLOOR, str(root / "native-arena-base.wld"))
    arena(stream)
    stream.setf("player", "immune", "bool", False)
    stream.setf("player", "immuneTime", "i32", 0)
    if name == "contact_death":
        stream.setf("player", "statLife", "i32", 4)
    spawn_npc(stream, "spawn", *case["slime"], -3)
    stream.swap("UpdatePlayers")
    stream.rng_state("before")
    stream.keys(set())
    stream.callm2("player", "player", "Update", [("i32", 1)])
    stream.rng_state("at_contact")
    output, log, ok = run_host(str(private), OSX, str(root), name + "_prefix", stream.end(), check=False)
    if not ok:
        raise RuntimeError(log[-3000:])
    draws, _ = draws_between(0, *collect_rng(stream.decode(output)))
    assert draws is not None
    case["ticks"][0]["contact_prefix"] = draws
    path.write_text(json.dumps(case))
    print(name, draws, flush=True)
