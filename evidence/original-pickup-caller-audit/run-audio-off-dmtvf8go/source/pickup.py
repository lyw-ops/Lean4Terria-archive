"""Independent complete GrabItems caller cases, no per-tick reset or native answer feed."""
import json,sys,hashlib,collections
from pathlib import Path
from candlelib import *
from base_probe import load_world
from capture_opening import RESOURCES as HOST_RESOURCES
ROOT=Path(__file__).resolve().parent
full=[[i,2,1,0] for i in range(50)]
def case(name,inventory=None,vault=None,items=None,**flags):
 return dict(name=name,inventory=inventory or [],vault=vault or [],items=items or [],steps=3,**flags)
cases=[
 case('single',items=[[0,3,5]]),
 case('one_drop_three_slots',inventory=[[0,3,1,1],[1,3,1,2]],items=[[0,3,5]]),
 case('one_drop_partial_full',inventory=[r for r in full if r[0]!=0]+[[0,3,1,2]],items=[[0,3,5]]),
 case('inventory_full',inventory=full,items=[[0,3,5]]),
 case('two_world_slots',items=[[2,3,1],[9,2,3]]),
 case('void_three_slots',inventory=full,vault=[[0,3,1,1],[1,3,1,2]],vaultEnabled=True,items=[[0,3,5]]),
 case('void_partial_full',inventory=full,vault=[[i,2,1,0] for i in range(1,40)]+[[0,3,1,2]],vaultEnabled=True,items=[[0,3,5]]),
 case('coins_promotion',inventory=[[50,71,99],[51,72,99],[52,73,99],[0,71,99]],items=[[0,71,5]]),
 case('ammo_three_slots',inventory=[[54,97,1,1],[55,97,1,2]],items=[[0,97,5]]),
 case('ammo_empty',items=[[0,97,5]]),
 case('heart_star_mixed',life=50,mana=10,items=[[0,58,1],[1,184,1],[2,3,1],[3,58,1],[4,184,1]]),
 case('heart_star_full',life=100,mana=200,items=[[0,58,1],[1,184,1],[2,58,1],[3,184,1]]),
 case('heart_star_text_pool_full',life=50,mana=10,busyCombat=100,items=[[0,58,1],[1,184,1]]),
 case('blocked_delay',life=50,mana=10,items=[[0,58,1,None,2],[1,184,1,None,2],[2,3,1,None,2]]),
 case('empty_selected_during_use',animation=2,items=[[0,58,1],[1,184,1],[2,3,1]]),
 case('encumbered',prevent=True,items=[[0,58,1],[1,184,1],[2,3,1]]),
]
if '--single' in sys.argv:cases=cases[:1]
if '--metadata' in sys.argv or '--void-meta' in sys.argv:cases=[]
audio='--audio' in sys.argv
with private_run('run-audio-'+('on' if audio else 'off')) as run:
 print('capturing',run,flush=True)
 world=fixture_copy(run);(run/'source').mkdir()
 for f in ROOT.iterdir():
  if f.is_file() and f.suffix in ('.py','.cs'):exclusive(run/'source'/f.name,f.read_bytes())
 host=make_host(run);add_instrumentation(run,host)
 import xnb_size
 exclusive(run/'textures.json',json.dumps({str(i):xnb_size.size('Item_'+str(i)) for i in [2,3,36,94,148,196,3117,3506,3507,3509,5322]},indent=2).encode())
 metadata={}
 for f in ['assets.json','npc-all-primary-assets.json','filter-image-assets.json']:metadata.update(json.loads(regular(ROOT.parent/'original-client-asset-bootstrap-audit'/f).read_text()))
 exclusive(run/'town-assets.json',json.dumps(metadata).encode())
 sys.path.insert(0,str(ROOT.parent/'original-forest-chat-layout/1.4.5.8/probe/tools'))
 import xnb
 fontpaths={n:RESOURCES/'Content/Fonts'/f'{n}.xnb' for n in ['Combat_Text','Combat_Crit','Mouse_Text']}
 exclusive(run/'fonts.json',json.dumps({n:xnb.read_font(str(p)) for n,p in fontpaths.items()}).encode())
 exclusive(run/'font-provenance.json',json.dumps({n:dict(path=str(p),sha256=sha(p)) for n,p in fontpaths.items()},indent=2).encode())
 exclusive(run/'cases.json',json.dumps(dict(audio=audio,seed=42,cases=cases),indent=2).encode())
 s=load_world(world);s.setf('Main','ignoreErrors','bool',False);s.callstatic('Terraria.Lighting','Initialize')
 s.setf('Main','screenWidth','i32',1920);s.setf('Main','screenHeight','i32',1080);s.setf('Main','screenPosition','vec2',(4040.,4500.))
 s.callm2('init','static','ProbeClientInit',[('str',str(run/'events.ndjson')),('str',str(run/'textures.json')),('bool',audio),('bool',False)],static_type='Terraria.Main')
 if '--metadata' in sys.argv:s.callstatic('Terraria.Main','ProbeClientPickupMetadata')
 if '--void-meta' in sys.argv:s.callstatic('Terraria.Main','ProbeClientPickupVoidMetadata')
 for c in cases:
  s.callm2('setup-'+c['name'],'static','ProbeClientSetupPickup',[('str',json.dumps(c)),('str',str(run/'fonts.json'))],static_type='Terraria.Main')
  for i in range(c['steps']):s.callm2(c['name']+'-'+str(i),'static','ProbeClientPickupStep',[('i32',i+1)],static_type='Terraria.Main')
 s.callstatic('Terraria.Main','ProbeClientFinish')
 result,log=native_process(host,run,s.end())
 events=[json.loads(l) for l in (run/'events.ndjson').open()]
 if '--metadata' in sys.argv or '--void-meta' in sys.argv:exclusive(run/'pickup-metadata.json',json.dumps(next(e for e in events if e['kind'] in ('pickupMetadata','pickupVoidMetadata')),indent=2).encode())
 assert events[-1]['kind']=='finish'
 assert not any(e['kind']=='legacyException' for e in events)
 summaries=[]
 for c in cases:
  e=[x for x in events if x.get('pickupCase')==c['name']];ends=[x for x in e if x['kind']=='stepEnd'];assert len(ends)==c['steps']
  assert all(len(x['state']['random']['table'])==56 for x in ends)
  summaries.append(dict(name=c['name'],sounds=[dict(tick=x['tick'],type=x['type'],sequence=x['soundSequence'],caller=[y['method'] for y in x['caller']],index=x['random']['index']) for x in e if x['kind']=='soundRequest'],randomAfter=[x['state']['random']['index'] for x in ends],final=ends[-1]['state']))
 report=dict(sourceAssembly='Terraria.exe',sourceSha256=sha(run/'original-source.exe'),worldSha256=sha(world),audioSupported=audio,seed=42,consecutiveStepsPerCase=3,caller='complete original Player.GrabItems(1); not full Player.Update',cases=summaries,eventCounts=dict(collections.Counter(e['kind'] for e in events)))
 exclusive(run/'native.json',json.dumps(report,indent=2).encode());print(json.dumps({k:v for k,v in report.items() if k!='cases'}),flush=True)
