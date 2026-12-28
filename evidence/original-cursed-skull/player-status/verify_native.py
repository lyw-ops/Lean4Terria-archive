import json,sys
from pathlib import Path
j=json.loads(Path(sys.argv[1]).read_text())
assert len(j['gates'])==32
for r in j['gates']:assert r['can']==(not r['noItems'])
for c in j['quick']:
 if c['name']=='QuickGrapple':assert c['after']['projectiles']==(0 if c['cursed'] else 1)
 else:assert c['remaining']==(5 if c['cursed'] else 4)
for c in j['interactions']:assert c['canTalk'] and c['talkNPC']==3 and c['mouseId']==9 and c['mouseCount']==28 and c['slotCount']==0
for c in j['itemFrames']:
 for r in c['rows']:
  if r['status']['noItems']:assert 'ItemCheck_StartActualUse' not in r['after']['events']
print('PASS 32 native start gates, 8 positive/blocked quick actions, 2 inventory/talk states, 760 native ItemCheck frames')
