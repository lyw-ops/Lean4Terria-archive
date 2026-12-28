"""Per-member coverage table of captures: python3 stats.py <corpus.ndjson[.gz]>... (reads only; prints markdown)."""
import gzip, json, sys, struct
def fl(b): return struct.unpack('<f', struct.pack('<I', b))[0]
rows = {}
def lines():
    for path in sys.argv[1:]:
        op = gzip.open if path.endswith('.gz') else open
        yield from op(path, 'rt')
for l in lines():
    try: r = json.loads(l)
    except ValueError: continue          # a corpus still being written ends in a partial line
    t = r['in']['type']
    d = rows.setdefault(t, dict(traj=0, long=0, frames=0, singles=0, cx=0, cy=0, turns=0, hits=0, dust=0, wet=0, disc=0, tc=0, maxn=0, bad=0))
    o = r.get('out')
    if o is None:
        d['bad'] += 1; continue
    fr = o['frames']
    if r['in']['kind'] == 'single':
        d['singles'] += 1
    else:
        d['traj'] += 1; d['frames'] += len(fr)
        if len(fr) >= 600: d['long'] += 1; d['maxn'] = max(d['maxn'], len(fr))
        d['hits'] += sum(1 for e in r['in']['script'] if e['op'] == 'hit')
        d['turns'] += sum(1 for a, b in zip(fr, fr[1:]) if a['post'][9] != b['post'][9])
        for f in fr:
            d['cx'] += f['pre'][15]; d['cy'] += f['pre'][16]; d['wet'] += f['pre'][17]
            d['disc'] += (f['post'][19] and f['pre'][19] is False) or 0
    for f in fr:
        d['dust'] += len(f['dust']); d['tc'] += len(f['tc'])
print('| type | long trajectories (>=600) | all trajectory frames | single calls | collideX/collideY frames | direction turns | scripted hits | dust requests | TargetClosest calls | error records |')
print('| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |')
for t in sorted(rows):
    d = rows[t]
    print(f"| {t} | {d['long']} (max {d['maxn']}) | {d['frames']} | {d['singles']} | {d['cx']}/{d['cy']} | {d['turns']} | {d['hits']} | {d['dust']} | {d['tc']} | {d['bad']} |")
