import collections,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
runs={k:Path((ROOT/f'final-{k}.log').read_text().splitlines()[-1]) for k in ['native','caller','extra']}
counts=collections.Counter()
for label,run in runs.items():
 data=json.loads((run/'native.json').read_text());guard=json.loads((run/'input-integrity.json').read_text())
 assert guard['before']==guard['after']
 assert data['desktopSha256']=='d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0'
 containers=[*data.get('cases',[]),*data.get('timelines',[]),*data.get('callers',[])]
 for c in containers:
  if 'events' in c:
   counts['fixedHurtCalls']+=1
   counts['expectedFontExceptions']+=bool(c.get('expectedError',False))
   assert bool(c.get('error'))==bool(c.get('expectedError',False))
  phases=[c] if 'events' in c else c['rows']
  for row in phases:
   if 'tick' in row:
    counts['continuousTextUpdates']+=1
    counts['continuousNpcCollisionCalls' if label=='caller' else 'continuousDirectHurtCalls']+=1
   events=row.get('events',[]);counts.update(e['kind'] for e in events)
   counts['createdText']+=sum(e['kind']=='textAfter' and e['slot']<100 for e in events)
   counts['createdDust']+=sum(e['kind']=='dustAfter' and e['slot']<6000 for e in events)
   for key in ['before','initial','afterHurt','afterContact','after']:
    if key in row:
     assert len(row[key]['slots'])==100 and len(row[key]['random']['table'])==56
   for k,e in enumerate(events):
    if e['kind']=='textBefore':
     assert e['dot'] is False
     assert not any(x['kind']=='dustBefore' for x in events[:k])
     counts['textBeforeLifeChecks']+=1
     initial=row.get('before',c.get('before'))
     assert e['health']['statLife']==initial['health']['statLife']
    if e['kind']=='textAfter':
     initial=row.get('before',c.get('before'))
     assert e['health']['statLife']==initial['health']['statLife']
 parity=json.loads((runs['native']/f'cil-parity-{label}.json').read_text())
 assert parity['originalBodies']==parity['matchedAfterRemovingOnlyObserversAndNormalizingBranchWidth']==20204
 assert len(parity['observedMethods'])==2
for label,log in [('native','final-hurt-replay.log'),('caller','final-caller-replay.log'),('extra','final-extra-replay.log')]:
 text=(ROOT/log).read_text();assert 'PASS' in text and 'uncaught exception' not in text
controls=json.loads((ROOT/'controls/results.json').read_text())
assert len(controls)==17 and all(c['compiled'] and c['linked'] and c['runtimeRejected'] for c in controls)
source=ROOT.parent.parent/'Lean4Terria/OriginalPlayerHurtText.lean';receipt=json.loads((ROOT/'build-receipt.json').read_text())
for module in receipt['modules']:
 assert sha(ROOT.parent.parent/module['source'])==module['sha256'],module['source']
result=dict(status='pass',runs={k:r.name for k,r in runs.items()},counts=dict(counts),
 source=dict(path='Lean4Terria/OriginalPlayerHurtText.lean',sha256=sha(source)),
 binary=dict(path='build/bin/player-contact-text-replay',sha256=sha(ROOT/'build/bin/player-contact-text-replay')),
 nativeHashes={k:sha(r/'native.json') for k,r in runs.items()},allInputGuardsUnchanged=True,
 normalizedOriginalCilBodiesPerHost=20204,compiledLinkedRuntimeRejectedMutants=17)
(ROOT/'audit-results.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
