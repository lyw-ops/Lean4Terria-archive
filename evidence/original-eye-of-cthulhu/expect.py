"""Turn native.json captures into (a) replay inputs and (b) the expected trace, both plain text.

Pure re-encoding of the native record (no game logic): floats are their IEEE bit patterns.
usage: python3 -I expect.py OUTDIR CAPTURE_DIR...
writes OUTDIR/<scenario>.in and OUTDIR/<scenario>.expected
"""
import json
import struct
import sys
from pathlib import Path


def f32(u):
    return struct.unpack('<f', struct.pack('<I', u))[0]


def bits(x):
    return struct.unpack('<I', struct.pack('<f', x))[0]


def add32(a_bits, k):
    return bits(f32(a_bits) + float(k))


def b(v):
    return '1' if v else '0'


def rng(r):
    return f"rng {r['index']} " + ','.join(str(x) for x in r['table'])


def npc(n):
    tr = n['targetRect']
    parts = [n['slot'], n['type'], b(n['active']), *n['position'], *n['velocity'], *n['oldPosition'], *n['oldVelocity'],
             n['direction'], n['directionY'], n['oldDirection'], n['oldDirectionY'], n['spriteDirection'], n['target'], n['oldTarget'],
             *n['ai'], *n['localAI'], n['rotation'], n['life'], n['lifeMax'], n['damage'], n['defense'], n['timeLeft'], n['frameY'],
             n['frameCounter'], b(n['netUpdate']), n['netSpam'], b(n['justHit']), b(n['despawnEncouraged']), *tr,
             b(n['reflectsProjectiles']), n['soundDelay'], n['gfxOffY'], n['immuneSum'],
             *[c for p in n['oldPos'] for c in p], *n['oldRot'], n['targetSetFrame']]
    return 'npc ' + ' '.join(map(str, parts))


def dust(d):
    return 'dust ' + ' '.join(map(str, [d['slot'], d['type'], *d['position'], *d['velocity'], d['scale'], d['alpha'], b(d['noGravity']), *d['frame'], d['rotation']]))


def gore(g):
    return 'gore ' + ' '.join(map(str, [g['slot'], g['type'], *g['position'], *g['velocity'], g['scale']]))


def item(i):
    cx = add32(i['position'][0], i['width'] // 2)
    cy = add32(i['position'][1], i['height'] // 2)
    return 'item ' + ' '.join(map(str, [i['type'], i['stack'], i['prefix'], cx, cy, *i['velocity']]))


def chat(c):
    return ['chat ' + m['OriginalText'] for m in c if 'OriginalText' in m] + ['chat-error ' + m['error'] for m in c if 'error' in m]


def npcs(ns):
    return [npc(n) for n in sorted(ns, key=lambda n: n['slot'])]


def fight(out, r):
    name = r['name']
    inp, exp = [f"scenario {name} {r['seed']}"], []
    sp = r['spawn']
    exp += ['spawn', rng(sp['after']), *npcs(sp['npcs']), *chat(sp['chat'])]
    for row in r['rows']:
        p = row['player']
        ev = row['ev'] or '-'
        inp.append(f"tick {row['tick']} {b(row['dayTime'])} {b(p['dead'])} {p['position'][0]} {p['position'][1]} {p['screen'][0]} {p['screen'][1]} {ev}")
        exp.append(f"tick {row['tick']}")
        d = row['death']
        if d:
            exp += [f"death {d['slot']}", rng(d['after']), *[item(i) for i in d['items']],
                    f"downed {b(d['downedBoss1'])} {b(d['eocKilledToday'])}", *chat(d['chat'])]
        exp += [rng(row['after']), *npcs(row['npcs']), *[dust(x) for x in row['dust']], *[gore(x) for x in row['gore']],
                *chat(row['chat']), f"nearby {p['nearby']}"]
    (out / f"{name}.in").write_text('\n'.join(inp) + '\n')
    (out / f"{name}.expected").write_text('\n'.join(exp) + '\n')


def summon(out, rows):
    inp, exp = [], []
    for c in rows:
        inp.append(f"summon {c['name']} {c['seed']} {b(c['day'])} {b(c['present'])} {c['player']['position'][0]} {c['player']['position'][1]}")
        exp += [f"summon {c['name']} canUse {b(c['canUse'])} itemTime {c['itemTime']} spawnEye {b(c['spawnEye'])}", rng(c['after']),
                *npcs(c['npcs']), *chat(c['chat'])]
    (out / "summon.in").write_text('\n'.join(inp) + '\n')
    (out / "summon.expected").write_text('\n'.join(exp) + '\n')


def natural(out, rows):
    inp, exp = [], []
    for c in rows:
        inp.append(f"natural {c['seed']} {c['time']} {c['entryTime']} {c['player']['position'][0]} {c['player']['position'][1]}")
        exp += [f"natural {c['seed']} spawnEye {b(c['spawnEye'])} dayTime {b(c['dayTime'])}", rng(c['after']), *npcs(c['npcs']), *chat(c['chat'])]
    (out / "natural.in").write_text('\n'.join(inp) + '\n')
    (out / "natural.expected").write_text('\n'.join(exp) + '\n')


if __name__ == '__main__':
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for cap in sys.argv[2:]:
        doc = json.loads((Path(cap) / 'native.json').read_text())
        mode, res = doc['mode'], doc['result']
        if mode == 'summon':
            summon(out, res)
        elif mode == 'natural':
            natural(out, res)
        elif mode in ('fight', 'dawn', 'servants'):
            for r in res:
                fight(out, r)
        print(cap, mode)
