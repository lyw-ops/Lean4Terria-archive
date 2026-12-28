import json, struct
from pathlib import Path
cases = json.loads(Path('fuzz-input.json').read_text())
lean = json.loads(Path('fuzz-lean.json').read_text())
data = Path('fuzz-vanilla.bin').read_bytes()
pos = 0
mismatches, actual = [], []
for i, (c, l) in enumerate(zip(cases, lean, strict=True)):
    fmt = '<4I8B' if c['isSlope'] or c['walkGravity'] is not None else '<2I8B'
    fields = 8 if c['isSlope'] else 4
    v = list(struct.unpack_from(fmt, data, pos)[:fields])
    pos += struct.calcsize(fmt)
    actual.append(v)
    if l != v:
        mismatches.append((i, v, l))
assert pos == len(data), (pos, len(data))
Path('fuzz-vanilla.json').write_text(json.dumps(actual,separators=(',',':')))
Path('mismatches.json').write_text(json.dumps(mismatches, indent=1))
print(f'{len(cases)-len(mismatches)}/{len(cases)} cases match vanilla Float32 bits and collision flags')
print(mismatches[:12])
print(f'{sum(c["useWorld"] for c in cases)} cases used the original seed-42 spawn-region geometry')

walk_changes = sum(v[-1] != c['velocity'][-1] for c, v in zip(cases, actual) if c['walkGravity'] is not None)
print(f'{walk_changes} walk-down cases actually changed Y velocity')
assert not mismatches
