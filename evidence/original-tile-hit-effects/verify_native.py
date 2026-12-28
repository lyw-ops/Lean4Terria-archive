import json,sys
from pathlib import Path
p=Path(sys.argv[1]);j=json.loads(p.read_text());ts=j['traces']
assert len(ts)==140
assert all(t['failure'] is None for t in ts)
assert all(t['prefixState'] is not None for t in ts)
assert len({(t['id'],t['fail'],t['mode']) for t in ts})==140
print('PASS 140 complete original KillTile returns, no native exception, all prefix snapshots present')
