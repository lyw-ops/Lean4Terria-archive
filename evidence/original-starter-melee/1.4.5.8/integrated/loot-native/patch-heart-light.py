"""Drop the red-heart lighting submission in a private headless Mono host.

The server leaves its lighting engine unset. Retain the visual RNG draw, item
movement and pickup code, and replace the five-argument call with five pops.
"""
import shutil
import struct
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
native = root.parent.parent / "native"
sys.path.insert(0, str(native / "tools"))
from cil_probe import Assembly, find_method

original = native / "host"
private = root / "heart-host"
if not private.is_dir():
    shutil.copytree(original, private, symlinks=True)
relative = Path("Probe.app/Contents/Resources/TerrariaServer.exe")
asm = Assembly(original / relative)
code = asm.off(find_method(asm, "Terraria.WorldItem", "UpdateItem_VisualEffects")[0][3]) + 12
offset = code + 0x05DD
assert asm.d[offset] == 0x28
token = struct.unpack_from("<I", asm.d, offset + 1)[0]
assert "Terraria.Lighting::AddLight(int,int,float,float,float)" in str(asm.token(token))
data = bytearray(asm.d)
data[offset:offset + 5] = bytes((0x26,) * 5)
target = private / relative
target.unlink()
target.write_bytes(data)
