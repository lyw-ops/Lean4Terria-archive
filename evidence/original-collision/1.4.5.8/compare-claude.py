import json, sys
from pathlib import Path

root = Path(sys.argv[1])
fixture = json.loads((root / 'claude-reference.json').read_text())
assert all(fixture['self_checks'].values())
leancases = []
wants = []
for case in fixture['cases']:
    call = case['call']
    kind = call['method']
    cells = [dict(x=c['x'], y=c['y'], id=c['type'], half=c['halfBrick'], slope=c['slope'],
                  actuated=c['inActive'], frameY=c['frameY'])
             for c in fixture['layouts'][case['layout']] if c['active']]
    leancases.append(dict(cells=cells, position=list(map(lambda n: int(n, 16), call['position_bits'])),
                          velocity=list(map(lambda n: int(n, 16), call['velocity_bits'])), width=call['width'],
                          height=call['height'], falling=call.get('fallThrough', call.get('fall', False)),
                          fall2=call.get('fall2', False), gravity=call.get('gravDir', 1),
                          ignoreDoors=call.get('ignoreDoors', False), ignoreAetherium=call['ignoreAetheriumPlatforms'],
                          hoik=call.get('hoik', False), isSlope=kind=='SlopeCollision', walkGravity=None, useWorld=False))
    result = case['result']
    values = [int(bits, 16) for bits in result['bits']]
    flags = ['up', 'down', 'stair', 'stairFall'] if kind=='SlopeCollision' else ['up', 'down']
    values.extend(int(result['flags'][flag]) for flag in flags)
    wants.append([case['id'],values])
if len(sys.argv) == 3 and sys.argv[2] == 'check':
    got = json.loads((root / 'claude-lean.json').read_text())
    mismatches = [(case, want, value) for (case, want), value in zip(wants, got, strict=True) if value != want]
    (root/'claude-mismatches.json').write_text(json.dumps(mismatches, indent=1))
    print(f'{len(got)-len(mismatches)}/{len(got)} independent Claude cases match vanilla Float32 bits and collision flags')
    print(mismatches[:12])
    assert not mismatches
else:
    (root/'claude-input.json').write_text(json.dumps(leancases, separators=(',', ':')))
