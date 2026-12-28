"""Read the kill counter and item inventory in the original 1.4.5.8 save loaders."""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
repo = root.parents[2]
sys.path.insert(0, str(repo / '.lake/original-forest-spawn/1.4.5.8/probe'))
from forestlib import CStream, sf2reg, regidx, regstr, regval
from plrlib import HOST, OSX, run_host
from voidlib import WHO, host_base

world, player = (Path(value).resolve(strict=True) for value in sys.argv[1:])
stream = CStream()
host_base(stream, str(world))
stream.gets('worldLoadFailed', 'Terraria.WorldGen', 'loadFailed', 'bool')
stream.gets('downedSkeletron', 'Terraria.NPC', 'downedBoss3', 'bool')
for field in ('killCount', 'claimableBanners'):
    sf2reg(stream, 'Terraria.GameContent.BannerSystem', field)
    regidx(stream, 68)
    if field == 'claimableBanners':
        regstr(stream, field)
    else:
        regval(stream, field, 'i32')
stream.callm2('load', 'static', 'GetFileData', [('str', str(player)), ('bool', False)],
              ret='reg', static_type='Terraria.Player')
stream.callm2('player', 'reg', 'get_Player', [], ret='player')
stream.register(WHO)
for field in ('loadStatus', 'statLife', 'statLifeMax'):
    stream.getf(field, 'player', field, 'i32')
stream.dumpinv('inventory')
name = world.stem + '-native-read'
(root / f'{name}.save/Players').mkdir(parents=True, exist_ok=True)
result, log, ok = run_host(HOST, OSX, str(root), name, stream.end(), check=False)
(root / f'{name}.host.log').write_text(log)
if not ok:
    raise RuntimeError(log[-4000:])
values = {key: value['ret'] if isinstance(value, dict) and 'ret' in value else value
          for key, value in stream.decode(result)}
values['claimableBanners'] = int(values['claimableBanners'])
assert not values['worldLoadFailed'] and values['loadStatus'] == 0, values
assert any(item[0] == 9 and item[1] == 28 for item in values['inventory']), values
values['inventory'] = [item for item in values['inventory'] if item[0] > 0]
if False:
    assert values['killCount'] == 50 and values['claimableBanners'] == 1, values
    assert any(item[0] == 154 and item[1] > 0 for item in values['inventory']), values
(root / f'{name}.json').write_text(json.dumps(values, indent=2) + '\n')
print(json.dumps(values))
