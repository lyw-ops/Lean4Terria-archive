import json, sys
from pathlib import Path
probe, out = map(Path, sys.argv[1:])
scenarios = []
for path in sorted((probe / 'work').glob('tree_*.json')):
    trace = json.loads(path.read_text())
    def stage(t, key):
        return [dict(slot=d['slot'], item=d['type'], count=d['stack'],
            position=[int(x,16) for x in d['state']['pos_bits']],
            velocity=[int(x,16) for x in d['state']['vel_bits']],
            age=d['state']['age'], grabbed=d['state']['grabbed'])
            for d in t[key]]
    frames = [dict(frame=t['t'], removed=[[int(x) for x in s.split(',')] for s in t['tree_cells_removed']],
        before=stage(t,'items_after_players'), after=stage(t,'items_after_items'))
        for t in trace['ticks']]
    scenarios.append(dict(name=trace['scenario'], frames=frames))
out.write_text(json.dumps(scenarios,separators=(',',':')))
