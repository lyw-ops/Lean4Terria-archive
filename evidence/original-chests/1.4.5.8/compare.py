import io
import json
import struct
import sys
from pathlib import Path


def read_chests(path):
    data = Path(path).read_bytes()
    begin, end = struct.unpack_from("<II", data, 26 + 4 * 2)
    section = io.BytesIO(data[begin:end])

    def read(layout):
        return struct.unpack("<" + layout, section.read(struct.calcsize("<" + layout)))

    def read_name():
        size = 0
        for shift in (0, 7, 14, 21, 28):
            (part,) = read("B")
            size |= (part & 127) << shift
            if part < 128:
                return section.read(size).decode("utf-8")
        raise ValueError("Invalid string length")

    (count,) = read("h")
    records = []
    for _ in range(count):
        x, y = read("ii")
        name = read_name()
        (slot_count,) = read("i")
        slots = []
        for _ in range(slot_count):
            (stack,) = read("h")
            if stack:
                type_id, prefix = read("iB")
                slots.append([type_id, max(1, stack), prefix])
            else:
                slots.append(None)
        records.append([x, y, name, slots])
    assert section.tell() == end - begin
    return records


source, lean_dump = sys.argv[1:]
expected = read_chests(source)
actual = json.loads(Path(lean_dump).read_text())
assert actual == expected
print(f"{len(actual)} native chest records matched, {sum(len(c[3]) for c in actual)} slots")
print(f"{sum(item is not None for c in actual for item in c[3])} occupied slots")
print(f"Chest (2054, 323) slot 7: {next(c[3][7] for c in actual if c[:2] == [2054, 323])}")
