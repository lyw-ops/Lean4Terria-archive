import hashlib
import json
import sys
from pathlib import Path

p = Path(sys.argv[1])
x = json.loads((p / 'reference.json').read_text())
assert x['self_checks']['two_runs_byte_identical']
assert x['self_checks']['slow_path_dry_equals_tilecollision_plus_position_add']['mismatches'] == 0
assert hashlib.sha256(Path(x['game']['assembly']).read_bytes()).hexdigest() == x['game']['assembly_sha256']

def bits(v):
    return int(v, 16)

def snapshot(q):
    flags = q['collision_flags_set']
    assert not set(flags) - {'up', 'down', 'stair', 'stairFall', 'sloping'}
    return dict(position=list(map(bits, q['position_bits'])), velocity=list(map(bits, q['velocity_bits'])),
                stairFall=q['stairFall'], gfxOffY=bits(q['gfxOffY_bits']), stepSpeed=bits(q['stepSpeed_bits']),
                sloping=q['sloping'], jump=q['jump'], fallStart=q['fallStart'],
                flags=sum(1 << i for i, n in enumerate(['up','down','stair','stairFall','sloping']) if n in flags))

out = []
for case in x['cases']:
    setups = case['setup']
    assert not set(setups) - {'position','velocity','controlDown','gfxOffY','stepSpeed','gravDir','stairFall','jump','sloping'}
    initial = snapshot(case['initial_state'])
    cells = [dict(x=c['x'], y=c['y'], id=c['type'], half=c['halfBrick'], slope=c['slope'],
                  actuated=c['inActive'], frameY=c['frameY'])
             for c in x['layouts'][case['layout']] if c['active']]
    events=[]
    for e in case['events']:
        method=e.get('call', e.get('host'))
        assert method in {'DryCollision','SlopingCollision','SlopeDownMovement','tick_velocity'}, method
        events.append(dict(method=method, fallThrough=e.get('fallThrough', False),
                      ignorePlats=e.get('ignorePlats',False),
                      input=[bits(e['bits'][k]) for k in ['vx','addY','capY']] if method=='tick_velocity' else [],
                      after=snapshot(e['after'])))
    controlDown = setups.get('controlDown',False)
    if isinstance(controlDown, dict): controlDown = controlDown['value']
    gravDir = setups.get('gravDir',1)
    if isinstance(gravDir, dict): gravDir = gravDir['value']
    out.append(dict(name=case['id'], cells=cells, gravityDirection=int(gravDir), controlDown=bool(controlDown),
                    initial=initial, events=events))
(p/'input.json').write_text(json.dumps(out,separators=(',',':')))
print(f"Recorded {len(out)} runs and {sum(len(q['events']) for q in out)} events")
