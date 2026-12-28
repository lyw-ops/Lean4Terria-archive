"""Per-case statistics of a capture corpus (localAI2, breath, ai0 states, stairFall...). usage: scan.py corpus.ndjson.gz"""
import gzip, json, struct, sys, collections
fb = lambda b: struct.unpack('<f', struct.pack('<I', b))[0]
for line in (gzip.open(sys.argv[1], 'rt') if sys.argv[1].endswith('.gz') else open(sys.argv[1])):
    r = json.loads(line); c = r['in']; o = r.get('out')
    if c['kind'] != 'frames': continue
    fr = o['frames']
    st = collections.Counter(); la2 = 0; br = 999; sf = 0; vymax = 0; minvy = 0; maxhy = 0
    for f in fr:
        for n in f['npcs']:
            st[fb(n[14])] += 1; la2 = max(la2, fb(n[20])); br = min(br, n[38]); sf += n[35]
            minvy = min(minvy, fb(n[5]))
    print(c['name'][:18].ljust(18), len(fr) - 1, 'la2max', la2, 'breathmin', br, 'stairFall', sf, 'minvy', round(minvy, 2), dict(sorted(st.items()))  , [f['fail'] for f in fr if f['fail']][:1])
