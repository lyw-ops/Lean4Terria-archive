"""Place the shared spawn in an existing dungeon chamber of the private seed 42 copy."""
from pathlib import Path
import struct
import sys

source, out = map(Path, sys.argv[1:])
data = bytearray(source.read_bytes())
assert struct.unpack_from("<I", data)[0] == 326
assert data[4:11] == b"relogic"
section_count = struct.unpack_from("<H", data, 24)[0]
header = struct.unpack_from("<I", data, 26)[0]
assert section_count == 11 and header == 167

def skip_string(at):
    length = shift = 0
    while True:
        part = data[at]
        at += 1
        length |= (part & 127) << shift
        if part < 128:
            return at + length
        shift += 7

offset = skip_string(skip_string(header))
spawn_offset = offset + 150
clock_offset = spawn_offset + 8 + 16
dungeon_x, dungeon_y = struct.unpack_from("<ii", data, clock_offset + 15)
assert (dungeon_x, dungeon_y) == (3519, 200)
assert data[clock_offset + 26] == 0
struct.pack_into("<ii", data, spawn_offset, 3502, 456)
for victory in (False, True):
    data[clock_offset + 26] = int(victory)
    name = "dungeon-after.wld" if victory else "dungeon-before.wld"
    with (out / name).open("xb") as handle:
        handle.write(data)
