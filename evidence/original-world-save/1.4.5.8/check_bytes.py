"""Check world-section preservation without Lean's binary parser."""
import hashlib
import struct
import sys
from pathlib import Path

source, *copies = [Path(p) for p in sys.argv[1:]]
origin = source.read_bytes()
origin_hash = hashlib.sha256(origin).hexdigest()
names = ("chests","signs","NPCs","tile entities","pressure plates","town data","bestiary","creative powers","footer")

def offsets(data):
    count, = struct.unpack_from("<H", data, 24)
    if count != 11:
        raise ValueError(f"expected 11 pointers, got {count}")
    return (*struct.unpack_from("<11I", data, 26),len(data))

origin_offsets=offsets(origin)
original_revision,=struct.unpack_from("<I",origin,12)
assert origin[:12]==struct.pack("<I",326)+b"relogic\x02"
for copy in copies:
    data=copy.read_bytes()
    stops=offsets(data)
    assert data[:12]==origin[:12] and data[16:26]==origin[16:26]
    assert struct.unpack_from("<I",data,12)[0] == (original_revision+1)%2**32
    assert stops[:2]==origin_offsets[:2]
    assert data[70:stops[1]]==origin[70:origin_offsets[1]], "frame mask or world header changed"
    for section,name in enumerate(names,2):
        assert origin[origin_offsets[section]:origin_offsets[section+1]] == data[stops[section]:stops[section+1]],name
    if copy.name=="unchanged.wld":
        assert data[:12]+data[16:]==origin[:12]+origin[16:], "unchanged export differs outside revision"
    print(copy.name, "unchanged format mask, world header, and",len(names),"sections after terrain",
          "tile-byte delta",stops[2]-origin_offsets[2])
assert hashlib.sha256(source.read_bytes()).hexdigest()==origin_hash
print("Source SHA-256",origin_hash)
