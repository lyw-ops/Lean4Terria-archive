"""Count granite frames in detour state 3 by distance to the detour point. usage: detour_stats.py native.json"""
import json, struct, sys, collections
f = lambda b: struct.unpack('<f', struct.pack('<I', b))[0]
d = json.load(open(sys.argv[1]))
hist = collections.Counter(); entries = collections.Counter(); first = collections.Counter(); total = 0; st = collections.Counter()
for c in d['cases']:
    prev = None
    for fr in c['frames']:
        n = fr['npc']; ai0 = f(n['ai'][0]); st[ai0] += 1; total += 1
        if ai0 == 3.0:
            cx = f(n['position'][0]) + n['width'] / 2; cy = f(n['position'][1]) + n['height'] / 2
            dist = ((f(n['ai'][1]) - cx) ** 2 + (f(n['ai'][2]) - cy) ** 2) ** .5
            hist[int(dist // 100) * 100] += 1
            if prev != 3.0: entries[int(dist // 100) * 100] += 1
        prev = ai0
print('frames', total, 'states', dict(st)); print('state-3 frames by distance bucket', sorted(hist.items())); print('state-3 entries by distance bucket', sorted(entries.items()))
