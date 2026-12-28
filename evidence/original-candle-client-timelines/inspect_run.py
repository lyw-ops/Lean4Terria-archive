import json,collections,sys,hashlib
from pathlib import Path
p=Path(sys.argv[1]);j=json.loads((p/'native.json').read_text());events=[json.loads(l) for l in (p/'client-events.ndjson').open()]
assert events[-1]['kind']=='finish'
assert all(len(r['rng'][name]['table'])==56 for r in j['rows'] for name in ('UpdatePlayers','SpawnNPC','UpdateNPCs','UpdateTime','UpdateDust'))
assert len(j['start']['streams']['UpdateDust']['table'])==56
assert all(len(r['player']['buffType'])==44 and len(r['player']['buffTime'])==44 for r in j['rows'])
before=json.loads((p/'input-integrity.json').read_text());assert before['before']==before['after']
created=[e for e in events if e['kind']=='dustReturn' and e['slot']<6000]
snaps=[e for e in events if e['kind']=='snapshot']
assert len(snaps)==5*len(j['rows'])
assert all([e['phase'] for e in snaps[t*5:t*5+5]]==['beforePlayer','afterPlayer','beforeDust','afterDust','afterDraw'] for t in range(len(j['rows'])))
assert not any(e['kind']=='legacyException' for e in events), 'original LegacySoundPlayer catch observed an exception'
assert sum(e['kind']=='soundRandomBefore' for e in events)==sum(e['kind']=='soundRandomAfter' for e in events)
assert all(len(e['random']['table'])==56 for e in events if e['kind'] in ('soundRandomBefore','soundRandomAfter'))
sounds=[e for e in events if e['kind']=='soundReturn' and e['played']]
summary=dict(run=str(p),ticks=len(j['rows']),flags=j.get('nativeClient'),events=dict(collections.Counter(e['kind'] for e in events)),dustCreated=len(created),dustTypes=dict(collections.Counter(e['particle']['type'] for e in created)),maxActive=max(len(e['dust']) for e in snaps),resolvedSounds=len(sounds),digInstances=sum(e.get('asset','').startswith('SoundDig:') for e in sounds),complete=True)
(p/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,ensure_ascii=False))
