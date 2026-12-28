"""Compare production header decoding with the separate Terraria 1.4.5.8 parser."""
import struct
import subprocess
import sys
from pathlib import Path
base = Path(__file__).resolve().parent
sys.path.insert(0, str(base.parent / 'probe/tools'))
from wld_probe import R, parse_file_header, parse_world_header

def parse(data):
    reader = R(data)
    sections = parse_file_header(reader)['section_offsets_raw']
    h, fields = parse_world_header(reader)
    assert reader.p == sections[1]
    return h, fields, sections

def expected(h):
    values = h['treeX'] + [h[f'treeBG{i}'] for i in range(1, 5)]
    return ' '.join(map(str, values)) + ' ' + ' '.join(
        str(h[key]).lower() for key in ('infectedSeed', 'bloodMoon', 'dayTime'))

seed = Path('.lake/original-world/1.4.5.8-seed42/seed42_small.wld')
data = bytearray(seed.read_bytes())
h, fields, sections = parse(data)
for key, value in {'treeBG1': 11, 'treeBG2': 67, 'treeBG3': 31, 'treeBG4': 54,
                   'infectedSeed': 1, 'bloodMoon': 1, 'dayTime': 0}.items():
    data[fields[key]] = value
# Insert an angler name whose UTF-8 length uses two bytes. This exercises variable offsets.
angler = fields['windSpeedTarget'] + 4
assert struct.unpack_from('<i', data, angler)[0] == 0
struct.pack_into('<i', data, angler, 1)
name = ('鱼' * 45).encode()
assert len(name) == 135
encoded = bytes([0x87, 1]) + name
data[angler + 4:angler + 4] = encoded
for i, offset in enumerate(sections):
    if i > 0:
        struct.pack_into('<i', data, 26 + i * 4, offset + len(encoded))
mutated = base / 'header-event-name-list.wld'
mutated.write_bytes(data)
paths = [seed, mutated, Path('.lake/original-storage-rename/1.4.5.8/integrated/rename-played.wld'),
         Path('.lake/original-liquid-render/1.4.5.8/integrated/four-basins.wld')]
out = subprocess.check_output(['lake', 'env', 'lean', '--run', str(base / 'HeaderCheck.lean'),
                               *map(str, paths)], text=True).splitlines()
assert len(out) == len(paths)
for path, lean in zip(paths, out):
    parsed = expected(parse(path.read_bytes())[0])
    assert parsed == lean, (path, parsed, lean)
    print(f'{path.name}: {lean}')
print(f'Checked {len(out) * 10}/{len(out) * 10} fields on {len(out)} world archives')
