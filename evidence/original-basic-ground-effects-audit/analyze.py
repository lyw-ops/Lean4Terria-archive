"""Check recorded native contracts; this is not a candidate Lean FX implementation."""
from pathlib import Path
from collections import Counter
import json,struct
root=Path(__file__).resolve().parent
run=root/'removal-92u5mgjd'
d=json.loads((run/'native.json').read_text())
fixed={0:0,1:1,6:8,7:9,8:10,9:11,18:7,19:7,22:14,30:7,38:1,53:32,56:37,57:36,59:38,60:0,70:17,147:51,161:80,166:81,167:82,168:83,169:84,179:93,180:94,181:95,182:96,183:97,199:117,381:258,512:93,513:94,514:95,515:96,516:97,517:258,534:299,535:299,536:300,537:300,539:301,540:301,625:305,626:305,627:267,628:0,662:117}
pairs={2:(0,2),23:(14,17),25:(14,1),37:(6,23),58:(6,25),109:(0,47),204:(1,117),477:(0,2),492:(0,47),661:(14,17)}
tink={1,6,7,8,9,22,25,37,38,56,58,166,167,168,169,204}
five={534,536,539,625,627}
assert set(d['ids'])==set(fixed)|set(pairs)|{633}
assert all(t['failure'] is None and t['prefixState'] is not None for t in d['ground'])
assert all(x['failure'] is None for t in d['picks'] for x in t['rows'])
assert d['disco']==[123,45,67]
f32=lambda x:struct.unpack('<f',struct.pack('<f',x))[0]
bits=lambda x:struct.unpack('<I',struct.pack('<f',x))[0]
def next_roll(r,lo,hi):
 table=r['table'].copy();idx=r['index']+1
 if idx==56:idx=1
 other=idx+21
 if other>=56:other-=55
 raw=table[idx]-table[other]
 if raw==2147483647:raw-=1
 if raw<0:raw+=2147483647
 table[idx]=raw
 return int(raw*(1.0/2147483647)*(hi-lo))+lo,dict(table=table,index=idx)
def prefix(events):
 return events[:next(i for i,e in enumerate(events) if e['kind']=='prefixEnd')]
counts=Counter(); rows=[]
for t in d['ground']:
 es=prefix(t['events']);id=t['id'];mode=t['mode'];expected_sound=21 if id in tink else 2 if id in {147,161} else 0
 requests=[e for e in es if e['kind']=='soundRequest'];returns=[e for e in es if e['kind']=='soundReturn'];choice=[e for e in es if e['kind']=='soundChoice']
 assert len(requests)==len(returns)==(0 if mode=='effectOnly' else 1),(t['name'],'sound count')
 assert len(choice)==(1 if id==147 and mode!='effectOnly' else 0)
 for roll in [e for e in es if e['kind'] in {'makeChoice','soundChoice'}]:
  value,after=next_roll(roll['before'],roll['min'],roll['max'])
  assert value==roll['value'] and after==roll['after'],(t['name'],'selector RNG')
 for request,ret in zip(requests,returns):
  expected_style=48+choice[0]['value'] if id==147 else 50 if id==161 else 1
  assert (request['type'],request['style'])==(expected_sound,expected_style),(t['name'],'sound type/style')
  assert request['x']==800 and request['y']==1600 and request['volume']==bits(1) and request['pitch']==0
  state=request['random'];pitch=0
  if mode!='audioOff':
   if expected_sound in {0,21}:variant,state=next_roll(state,0,3)
   else:variant=expected_style
   if expected_sound in {0,2}:roll,state=next_roll(state,-10 if expected_sound==0 else -6,11 if expected_sound==0 else 7);pitch=bits(f32(f32(roll)*f32(.01)))
   assert ret['assetField']=={0:'SoundInstanceDig',21:'SoundInstanceTink',2:'SoundInstanceItem'}[expected_sound]
   assert ret['index']==variant and ret['pitch']==pitch,(t['name'],'sound variation/pitch')
  assert ret['played']==(mode!='audioOff') and ret['random']==state,(t['name'],'sound RNG')
  counts['soundRequests']+=1;counts['playedSounds']+=ret['played']
 makes=[];current=None
 for e in es:
  if e['kind']=='makeEntry':assert current is None;current=[e]
  elif current is not None:
   current.append(e)
   if e['kind']=='makeReturn':makes.append(current);current=None
 assert current is None
 amount=3 if t['fail'] else 5 if id in five else 10
 assert len(makes)==amount,(t['name'],'dust count')
 modifications=set();kinds=Counter();bounds=set()
 for group in makes:
  roll=[e for e in group if e['kind']=='makeChoice'];req=[e for e in group if e['kind']=='dustRequest'];ret=[e for e in group if e['kind']=='dustReturn'];finish=group[-1]
  assert len(req)==len(ret)==1
  req,ret=req[0],ret[0]
  if id in pairs:
   assert len(roll)==1 and (roll[0]['min'],roll[0]['max'])==(0,2)
   kind=pairs[id][roll[0]['value']]
  elif id==633:
   assert len(roll)==1 and (roll[0]['min'],roll[0]['max'])==(0,6)
   kind=36 if roll[0]['value']==0 else 237
  else:assert not roll;kind=fixed[id]
  bounds.update((r['min'],r['max']) for r in roll)
  color=4282592635 if id in {627,628} else 0
  assert (req['type'],req['width'],req['height'],req['speedX'],req['speedY'],req['alpha'],req['color'],req['scale'])==(kind,16,16,0,0,0,color,bits(1)),(t['name'],'request fields')
  assert req['position']==[bits(800),bits(1600)]
  assert finish['slot']==ret['slot']
  changed={k for k,v in finish['particle'].items() if ret['particle'][k]!=v}
  assert changed==({'noGravity','noLightEmittance'} if id in {627,628} else set()),(t['name'],changed)
  if id in {627,628}:assert finish['particle']['noGravity'] and finish['particle']['noLightEmittance']
  assert finish['random']==ret['random'],(t['name'],'unexpected post RNG')
  if mode in {'full','paused'}:
   assert ret['slot']==6000 and req['random']==ret['random'],(t['name'],'gated creation draws')
  modifications|=changed;kinds[kind]+=1
  counts['makeTileDustCalls']+=1;counts['newDustCalls']+=1;counts['births']+=ret['slot']<6000;counts['selectorRolls']+=len(roll)
 rows.append(dict(name=t['name'],id=id,fail=t['fail'],mode=mode,paint=t['paint'],soundType=expected_sound,soundStyles=[x['style'] for x in requests],dustAmount=amount,dustTypes=dict(kinds),selectorBounds=sorted(bounds),postModifiedFields=sorted(modifications),tileAfter=t['tileAfter']))
all_choices=set()
for t in d['ground']:
 if t['id']!=633:continue
 for e in prefix(t['events']):
  if e['kind']=='makeChoice':all_choices.add(e['value'])
assert all_choices==set(range(6)),all_choices
for run_dir in [run]:
 integrity=json.loads((run_dir/'input-integrity.json').read_text());assert integrity['before']==integrity['after']
(root/'native-summary.json').write_text(json.dumps(dict(run=str(run.relative_to(root)),groundCases=len(d['ground']),pickScenarios=len(d['picks']),pickPhases=sum(len(t['rows']) for t in d['picks']),pickCalls=sum(x['active'] for t in d['picks'] for x in t['rows']),groundIDs=d['ids'],counts=dict(counts),rows=rows),indent=2)+'\n')
lines=['# Native ground effects contract table','','All types are numeric Terraria1.4.5.8 IDs. This table is CIL/readback audit evidence, not an implemented Lean FX port. All unpainted rows use canonical frame(0,0).','','| Tile IDs | Sound type/style | Dust per MakeTileDust | RNG before NewDust | Post-newDust |','| --- | --- | --- | --- | --- |']
for id in d['ids']:
 sound='21/1' if id in tink else '2/48 or49' if id==147 else '2/50' if id==161 else '0/1'
 dust=f'{pairs[id][0]} if roll0, else {pairs[id][1]}' if id in pairs else '36 if roll0, else237' if id==633 else str(fixed[id])
 rng='Next(2)' if id in pairs else 'Next(6)' if id==633 else 'none'
 post='Disco RGB request; noGravity=true; noLightEmittance=true' if id in {627,628} else 'none'
 lines.append(f'| {id} | {sound} | {dust} | {rng} | {post} |')
lines+=['','Count is3 for fail=true; fail=false is10, except534/536/539/625/627 use5. Snow147 also calls Next(2) to choose Sound Item48/49 before SoundEngine. sound0: variation Next(3), pitch Next(-10,11)*.01; sound21: variation Next(3), pitch0; sound2 styles48/49/50: pitch Next(-6,7)*.01. All retain common attenuation/pan/volume and the successful asset/backend gates.','', 'Particle request is position(tile*16),16x16,speed0,alpha0,scale1,color0 except rainbow627/628 use current Disco RGB. Type628 really requests dust0 in this snapshot; do not substitute267 from its neighboring type627.']
(root/'NATIVE_TABLE.md').write_text('\n'.join(lines)+'\n')
print('PASS',len(d['ground']),'full native KillTile contracts;',len(d['picks']),'continuous native PickTile scenarios,',dict(counts))
print('No candidate production FX implementation or complete integrated client trajectory is claimed.')
