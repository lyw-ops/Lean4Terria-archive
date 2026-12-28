"""Native save/load of both values of NPC.unlockedSlimeOldSpawn, private worlds only."""
from pathlib import Path
import json
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from base_probe import load_world, make_host
from capture_opening import parse_world, sets
from safeio import WORLD, private_run, exclusive, native_process, regular, sha, ROOT

results = []
for expected in [False, True]:
    with private_run('world-flag-save-' + str(int(expected))) as (run, _):
        world = run / 'flag.wld'
        exclusive(world, regular(WORLD).read_bytes())
        s = load_world(world)
        sets(s, 'Terraria.NPC', 'unlockedSlimeOldSpawn', 'bool', expected)
        s.callm2('save', 'static', 'SaveWorld', [('bool', False), ('bool', False), ('bool', False)],
                 static_type='Terraria.IO.WorldFile')
        host = make_host(run)
        raw, _ = native_process(host, run, s.end())
        s.decode(raw)
        fmt, header, offsets = parse_world(regular(world).read_bytes())
        offset = offsets['unlockedSlimeOldSpawn']
        assert header['unlockedSlimeOldSpawn'] == expected
        assert offset == offsets['boughtCat'] + 18, (offset, offsets['boughtCat'])
        assert world.read_bytes()[offset] == int(expected)
        results.append(dict(expected=expected, world=str(world), sha256=sha(world), offset=offset,
                            townUnlockBlockStart=offsets['boughtCat'], version=fmt['version']))
    with private_run('world-flag-load-' + str(int(expected))) as (run, _):
        world = run / 'flag.wld'
        exclusive(world, regular(Path(results[-1]['world'])).read_bytes())
        s = load_world(world)
        s.gets('oldFlag', 'Terraria.NPC', 'unlockedSlimeOldSpawn', 'bool')
        host = make_host(run)
        raw, _ = native_process(host, run, s.end())
        flat = {k: v['ret'] if isinstance(v, dict) and 'ret' in v else v for k, v in s.decode(raw)}
        assert bool(flat['oldFlag']) == expected, flat['oldFlag']
        results[-1]['originalReload'] = bool(flat['oldFlag'])
        results[-1]['loadRun'] = str(run)
    (ROOT / 'world-flag-results.json').write_text(json.dumps(results, indent=2) + '\n')
    print('PASS original SaveWorld/LoadWorld flag', expected, 'at byte', results[-1]['offset'], flush=True)
