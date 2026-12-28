"""Reusable observed slots/sample counts, checked against independently seeded RNG."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent;REPO=ROOT.parent.parent
def seeded(value):
 a=[0]*56;previous=161803398-abs(value);a[55]=previous;next_value=1
 for k in range(1,55):
  index=21*k%55;a[index]=next_value;next_value=previous-next_value
  if next_value<0:next_value+=2147483647
  previous=a[index]
 for _ in range(4):
  for k in range(1,56):
   a[k]-=a[1+(k+30)%55]
   if a[k]<0:a[k]+=2147483647
 return a,0
def samples(seed,expected):
 a,index=seeded(seed)
 for count in range(81):
  if index==expected['index'] and a==expected['table']:return count
  index=index%55+1;other=(index+20)%55+1;value=a[index]-a[other]
  if value==2147483647:value-=1
  if value<0:value+=2147483647
  a[index]=value
 raise ValueError('no complete RNG match within80 samples')
native=json.loads((ROOT/'removal-8a30wera/native.json').read_text());summary=[]
for trace in native['traces']:
 row={key:trace[key] for key in ['name','seed','candle','fail','mode','prefix','free','density','outside']}
 row.update(dustType=242 if trace['candle']==372 else 29,
  requested=sum(e['kind']=='dustRequest' for e in trace['events']),
  allocatedSlots=[p['slot'] for p in trace['after']['dust']],
  nativeReturns=[e['slot'] for e in trace['events'] if e['kind']=='dustReturn'],
  samples=samples(trace['seed'],trace['after']['random']),afterCursor=trace['after']['random']['index'],
  firstCreated=next(iter(trace['after']['dust']),None))
 summary.append(row)
(ROOT/'contract-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
snapshot=ROOT/'audited-source';snapshot.mkdir(exist_ok=True);hashes={}
for name in ['OriginalBankMining.lean','OriginalChestMining.lean','OriginalSession.lean','OriginalHeldItemLight.lean','OriginalCombat/Dust.lean']:
 source=REPO/'Lean4Terria'/name;data=source.read_bytes();target=snapshot/name.replace('/','_');target.write_bytes(data)
 hashes[str(source.relative_to(REPO))]=hashlib.sha256(data).hexdigest()
(ROOT/'audited-source-sha256.json').write_text(json.dumps(hashes,indent=2)+'\n')
print('48 expected cases; sample counts checked against full native RNG state; source audit snapshot recorded')
