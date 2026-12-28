"""Decode a few frames of the ai corpus for PROBE-NOTES.md. usage: notes_frames.py corpus.ndjson.gz"""
import gzip, json, struct, sys
def f32(b): return struct.unpack('<f', struct.pack('<I', b))[0]
def f64(b): return struct.unpack('<d', struct.pack('<Q', b))[0]
VEC = ('position', 'velocity', 'oldPosition', 'oldVelocity')
def dec(k, v):
    if k in VEC: return [f32(x) for x in v]
    if k in ('ai', 'localAI'): return [f32(x) for x in v]
    if k in ('gfxOffY', 'stepSpeed', 'value', 'scale', 'rotation', 'npcSlots', 'knockBackResist'): return f32(v)
    if k == 'frameCounter': return f64(v)
    if k == 'immune': return '[...]'
    return v
want = {}
recs = {}
for line in gzip.open(sys.argv[1], 'rt'):
    r = json.loads(line); i = r['in']
    if i['kind'] == 'ai': recs[i['scn']] = r
def show(scn, ticks, title):
    r = recs[scn]; fr = r['out']['frames']
    print(f"### {title} — `{scn}`\n```")
    for t in ticks:
        f = fr[t]
        print(f"tick {t}: ri {f['ri']} rs {f['rs']} dust {f['d']}")
        print("  b:", json.dumps({k: dec(k, v) for k, v in sorted(f['b'].items())}))
        for d in f.get('nd', [])[:6]:
            print("  nd:", [d[0], d[1], f32(d[2]), f32(d[3]), f32(d[4]), f32(d[5]), f32(d[6]), d[7], d[8], d[9], d[10], d[11]])
        if 'tl' in f: print("  tl:", f['tl'])
    print("```")
# stone tick
sg = recs['day-ground-27']['out']['frames']
show('day-ground-27', [0, 1], 'stone on the ground at tick 0 (Next(5) style, 6 dusts, statue, inactive)')
# early return >500: first ticks of los-far
show('los-far', [0, 1, 2], 'LOS blocked, player > 500 px: ai3 = 60, vx*0.95 -> |vx|<0.1 -> 0, early return')
# 624 turn: the jump tick whose velocity.x becomes 3*direction (cave-wander)
fr = recs['cave-wander']['out']['frames']
t = next(k for k, f in enumerate(fr) if 'velocity' in f['b'] and abs(f32(f['b']['velocity'][0])) == 3.0)
show('cave-wander', [t - 1, t, t + 1], f'624 wall jump -8 + turn under the roof (IL_daa3..db1d), tick {t}')
