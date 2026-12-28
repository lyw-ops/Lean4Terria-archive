"""Read the saved Mechanic through the isolated Terraria 1.4.5.8 world loader."""
import json
import struct
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / 'original-forest-spawn/1.4.5.8/probe'))
from forestlib import CStream, npc_reg, regf, regstr, regval
from plrlib import HOST, OSX, run_host
from voidlib import host_base

world = Path(sys.argv[1]).resolve(strict=True)
stream = CStream()
host_base(stream, str(world))
stream.gets('worldLoadFailed', 'Terraria.WorldGen', 'loadFailed', 'bool')
stream.gets('downedSkeletron', 'Terraria.NPC', 'downedBoss3', 'bool')
stream.gets('savedMechanic', 'Terraria.NPC', 'savedMech', 'bool')
for index in range(5):
    for name, kind in (('type', 'i32'), ('position', 'vec2'), ('homeless', 'bool'),
                       ('homeTileX', 'i32'), ('homeTileY', 'i32'), ('active', 'bool')):
        npc_reg(stream, index)
        regf(stream, name)
        regval(stream, f'{index}.{name}', kind)
    npc_reg(stream, index)
    regf(stream, '_givenName')
    regstr(stream, f'{index}.name')

tag = 'mechanic-native-read'
(root / f'{tag}.save/Players').mkdir(parents=True, exist_ok=True)
result, log, ok = run_host(HOST, OSX, str(root), tag, stream.end(), check=False)
(root / f'{tag}.log').write_text(log)
if not ok:
    raise RuntimeError(log[-4000:])
record = {key: value['ret'] if isinstance(value, dict) and 'ret' in value else value
          for key, value in stream.decode(result)}
assert not record['worldLoadFailed'] and record['downedSkeletron'] and record['savedMechanic'], record
residents = []
for index in range(5):
    if record[f'{index}.active']:
        resident = {key[2:]: value for key, value in record.items() if key.startswith(f'{index}.')}
        resident['position'] = [struct.unpack('<f', struct.pack('<I', b))[0] for b in resident['position']]
        residents.append(resident)
assert len([n for n in residents if n['type'] == 124 and n['homeless'] and n['name']]) == 1, residents
assert all(n['type'] != 123 for n in residents), residents
out = {key: record[key] for key in ('worldLoadFailed', 'downedSkeletron', 'savedMechanic')}
out['residents'] = residents
(root / 'readback.json').write_text(json.dumps(out, indent=2) + '\n')
print(json.dumps(out))
