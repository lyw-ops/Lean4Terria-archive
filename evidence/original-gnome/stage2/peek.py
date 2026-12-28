import gzip, json, sys, struct
def f32(b): return struct.unpack('<f', struct.pack('<I', b))[0]
path = sys.argv[1]
for line in gzip.open(path, 'rt'):
    r = json.loads(line); i = r['in']; o = r.get('out', {})
    if i['kind'] == 'meta': print('META', json.dumps(o)); continue
    if 'throws' in r: print(i['scn'], 'HOST THROWS', r['throws'], r.get('throwsAt')); continue
    fr = o['frames']; b = o['birth']
    print(f"{i['scn']}: slot {o['slot']} ticks {len(fr)} throws {o.get('throws')} @{o.get('throwsTick')} {o.get('throwsAt','')[:300]} kill {o.get('killCount')} best {o.get('bestiaryKills')} birthpos {[f32(x) for x in b['position']]} ri0 {o['rng']['index']}")
    pos = None; ndt = 0
    for t, f in enumerate(fr):
        d = f['b']
        if 'nd' in f: ndt += len(f['nd'])
        if 'tl' in f or 'active' in d or (t < 2) or (('nd' in f) and t < 3):
            print('  t', t, 'ri', f['ri'], 'd', f['d'], 'nd', len(f.get('nd', [])), 'tl', f.get('tl'), 'active', d.get('active'), 'pos', [f32(x) for x in d.get('position', [0, 0])], 'vel', [f32(x) for x in d.get('velocity', [0, 0])])
    print('  total new dust', ndt, 'final ri', fr[-1]['ri'] if fr else None)
