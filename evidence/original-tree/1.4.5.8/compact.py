import json, sys
from pathlib import Path
probe, output = map(Path, sys.argv[1:])
sys.path.insert(0, str(probe))
from rngverify import verify_tick
suites = []
for path in sorted((probe / 'work').glob('tree_*.json')):
    case = json.loads(path.read_text())
    case['_prev_items'] = []
    events = []
    for t in case['ticks']:
        event = {'frame': t['t'], 'held': t['controlUseItem'],
            'drops': [], 'target': t['mouse_tile'], 'position': [int(x, 16) for x in t['player_pos_bits']],
            'timing': [t[k] for k in ('itemAnimation', 'itemTime', 'itemAnimationMax', 'itemTimeMax')],
            'damage': sum(x for x in t['hitTile_damage'] if x is not None),
            'removed': [[int(x) for x in s.split(',')] for s in t['tree_cells_removed']]}
        if event['removed']:
            st = t['players_stream_state_before']
            description = verify_tick(case, t, case['tree_cells_before'])
            event['rng'] = {'index': st['inext'], 'table': st['SeedArray'], 'skip': description['pre_draws']-1}
            prev = {(d['slot'], d['type']) for d in case['_prev_items']}
            event['drops'] = [{'item': s['type'], 'count': s['stack'],
                'position': [int(x, 16) for x in s['state']['pos_bits']],
                'velocity': [int(x, 16) for x in s['state']['vel_bits']]}
                for s in t['items_after_players'] if (s['slot'], s['type']) not in prev]
        case['_prev_items'] = t['items_after_items']
        events.append(event)
    suites.append({'name': case['scenario'], 'ticks': events})
output.write_text(json.dumps(suites, separators=(',',':')))
