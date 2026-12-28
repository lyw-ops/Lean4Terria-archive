"""Read-only validation of native outputs plus derived evidence/manifest generation."""
import collections,hashlib,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent
h=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
runs=[];expected=[]
for name,audio in [('run-audio-on-cbsejg1_',True),('run-audio-off-40tdz1lq',False)]:
 run=ROOT/name;j=json.loads((run/'native.json').read_text());e=[json.loads(l) for l in (run/'events.ndjson').open()]
 assert e[-1]['kind']=='finish' and not any(x['kind']=='legacyException' for x in e)
 assert j['sourceSha256']=='d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0'
 assert j['audioSupported']==audio
 counts=collections.Counter(x['kind'] for x in e)
 assert counts['caseStart']==16 and counts['stepEnd']==48 and counts['callEnter']==counts['callReturn']==1840
 assert counts['soundRequest']==counts['soundReturn']==31
 caseRows=[]
 for case in j['cases']:
  for step in range(1,4):
   sub=[x for x in e if x.get('pickupCase')==case['name'] and x.get('tick')==step]
   end=next(x for x in sub if x['kind']=='stepEnd');assert len(end['state']['random']['table'])==56
   effects=[]
   for x in sub:
    if x['kind']=='soundRequest':effects.append('sound:'+str(x['type']))
    if x['kind']=='callEnter' and x['frame']['method'] in ('Player.HealEffect','Player.ManaEffect'):effects.append('healText' if 'Heal' in x['frame']['method'] else 'manaText')
   row=dict(case=case['name'],step=step,effects=effects,randomAfter=end['state']['random'],lifeAfter=end['state']['statLife'],manaAfter=end['state']['statMana'])
   caseRows.append(row)
   if audio:expected.append(row)
 assert sum(x['played'] for x in e if x['kind']=='soundReturn')==(31 if audio else 0)
 guard=json.loads((run/'input-integrity.json').read_text());assert guard['before']==guard['after']
 files=['native.json','events.ndjson','cases.json','fonts.json','font-provenance.json','input-integrity.json','original-source.exe','identity-renamed-source.exe','private.sb']
 runs.append(dict(run=name,audio=audio,counts=dict(counts),caseSteps=caseRows,files={f:h(run/f) for f in files},sourceSnapshot={str(f.relative_to(run)):h(f) for f in (run/'source').iterdir() if f.is_file()}))
formal=json.loads((ROOT/'formal-comparison.json').read_text());old=json.loads((ROOT/'formal-comparison-before-encumbering.json').read_text())
assert formal['compiled'] and formal['checks']==formal['matched']==48
assert old['compiled'] and old['checks']==48 and old['matched']==47
assert any(not r['match'] and r['case']=='encumbered' for r in old['rows'])
assert h(ROOT/'formal/src/Lean4Terria/OriginalItems.lean')==formal['sourceSha256']
assert h(ROOT/'formal-before-encumbering/src/Lean4Terria/OriginalItems.lean')==old['sourceSha256']
metadata={}
for name in ['run-audio-off-gwh8mqch','run-audio-off-dmtvf8go']:
 run=ROOT/name;guard=json.loads((run/'input-integrity.json').read_text());assert guard['before']==guard['after']
 metadata[name]=dict(data=json.loads((run/'pickup-metadata.json').read_text()),sha256=h(run/'pickup-metadata.json'))
assert metadata['run-audio-off-gwh8mqch']['data']['ignoresEncumberingStone']==[58,184,1734,1735,1867,1868,3453,3454,3455,4143]
assert metadata['run-audio-off-dmtvf8go']['data']['worksInVoidBagEncumberingStone'] is False
summary=dict(scope='complete original GrabItems/GetItem callers, not full Player.Update',nativeCaseSteps=96,producerChecks=48,producerMatched=48,oldCounterexampleMatched=47,requestedSounds=62,resolvedSounds=31,legacySoundSamples=34,popupSamples=40,nativeRuns=runs,metadata=metadata,formalSourceSha256=formal['sourceSha256'])
(ROOT/'expected-events.json').write_text(json.dumps(expected,indent=2)+'\n')
(ROOT/'release-results.json').write_text(json.dumps(summary,indent=2)+'\n')
for n in ['REPORT.md','INTERFACE.md']:
 f=ROOT/n;f.write_text(re.sub(r'^-(?=\S)','- ',f.read_text(),flags=re.M))
files={}
for f in ROOT.iterdir():
 if f.is_file() and f.suffix in ('.py','.cs','.md','.json') and f.name!='source-sha256.json':files[str(f.relative_to(ROOT))]=h(f)
for row in runs:
 for name,digest in row['files'].items():files[row['run']+'/'+name]=digest
 for name,digest in row['sourceSnapshot'].items():files[row['run']+'/'+name]=digest
for name in ['run-audio-off-gwh8mqch','run-audio-off-dmtvf8go']:
 run=ROOT/name
 for f in run.iterdir():
  if f.is_file() and f.suffix in ('.json','.ndjson','.sb'):files[str(f.relative_to(ROOT))]=h(f)
for folder in ['formal','formal-before-encumbering','cil-cmb7x5e5','cil-yy705_q_','cil-oqeenp1i']:
 for f in (ROOT/folder).rglob('*'):
  if f.is_file() and f.suffix in ('.lean','.olean','.private','.server','.log','.json','.il','.metadata'):files[str(f.relative_to(ROOT))]=h(f)
manifest=dict(ownership='RELEASED; only this evidence directory modified',files=dict(sorted(files.items())))
f=ROOT/'source-sha256.json';f.write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps({k:v for k,v in summary.items() if k not in ('nativeRuns','metadata')}));print('manifest',h(f),'entries',len(files))
