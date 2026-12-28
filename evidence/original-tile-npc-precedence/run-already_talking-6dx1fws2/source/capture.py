"""Declared consecutive complete Player.Update/world stages + original NPC-hover UI phases."""
import json,sys,collections
from pathlib import Path
from candlelib import *
from base_probe import load_world
from timeline import ARENA_TILES,keys
from craftlib import bestiary_placeholder
ROOT=Path(__file__).resolve().parent
CANDLE=(51896,9032);AIR_NPC=(51896,9000);AWAY=(52100,8960)
def frame(right=False,mouse=CANDLE,updates=1,updateRights=None):return dict(right=right,mouse=list(mouse),updates=updates,updateRights=updateRights)
ENTRY=frame(False,AWAY,0)
CASES={
 'first_overlap':dict(frames=[ENTRY,frame(True),frame(True),frame(False),frame(False),frame(True)]),
 'previous_bubble':dict(frames=[frame(False,CANDLE,0),frame(True),frame(True),frame(False)]),
 'tile_air':dict(tile=None,frames=[ENTRY,frame(True),frame(True),frame(False)]),
 'npc_air_target':dict(frames=[ENTRY,frame(True,AIR_NPC),frame(True,AIR_NPC),frame(False,AIR_NPC)]),
 'candle_without_overlap':dict(guide=[52000,9000],frames=[ENTRY,frame(True),frame(True),frame(False)]),
 'held_move_into_npc':dict(frames=[ENTRY,frame(True,AWAY),frame(True,AIR_NPC),frame(False,AIR_NPC),frame(True,AIR_NPC)]),
 'out_of_tile_reach':dict(target=[3239,564],guide=[51837,9000],frames=[ENTRY,frame(True,(51832,9032)),frame(True,(51832,9032)),frame(False,(51832,9032))]),
 'multiple_updates_one_draw':dict(frames=[ENTRY,frame(False,updates=3,updateRights=[True,False,False]),frame(True,AIR_NPC),frame(False,AIR_NPC)]),
 'zero_update_draws':dict(frames=[ENTRY,frame(True),frame(True,updates=0),frame(True,updates=0),frame(False),frame(False)]),
 'zero_update_hover_exit':dict(frames=[ENTRY,frame(True),frame(True,AWAY,0),frame(True,CANDLE,0),frame(False)]),
 'already_talking':dict(alreadyTalking=True,frames=[frame(False,CANDLE,0),frame(True),frame(True),frame(False)]),
 'two_updates_held':dict(frames=[ENTRY,frame(True,updates=2),frame(True,updates=2),frame(False,updates=2)]),
}
name=sys.argv[1] if len(sys.argv)>1 else 'first_overlap';sc=CASES[name];sc=dict(name=name,target=sc.get('target',[3243,564]),guide=sc.get('guide',[51888,9000]),tile=sc.get('tile',49),fullWorld=True,alreadyTalking=sc.get('alreadyTalking',False),inventory=[[0,3507,1],[1,3509,1],[2,3506,1]],frames=sc['frames'])
with private_run('run-'+name) as run:
 print('capturing',run,flush=True);world=fixture_copy(run);(run/'source').mkdir()
 for f in ROOT.iterdir():
  if f.is_file() and f.suffix in ('.py','.cs'):exclusive(run/'source'/f.name,f.read_bytes())
 host=make_host(run);add_instrumentation(run,host)
 import xnb_size
 exclusive(run/'textures.json',json.dumps({str(i):xnb_size.size('Item_'+str(i)) for i in [2,9,36,94,148,196,3117,3506,3507,3509,5322]},indent=2).encode())
 assets={}
 for f in ['assets.json','npc-all-primary-assets.json','filter-image-assets.json']:assets.update(json.loads(regular(ROOT.parent/'original-client-asset-bootstrap-audit'/f).read_text()))
 exclusive(run/'town-assets.json',json.dumps(assets).encode())
 exclusive(run/'scenario.json',json.dumps(sc,indent=2).encode())
 s=load_world(world);s.setf('Main','ignoreErrors','bool',False);s.callstatic('Terraria.Lighting','Initialize');s.callstatic('Terraria.Main','ProbeInitUnloadedGoreAssets')
 px,py=3246*16-2,566*16-42
 s.setf('player','position','vec2',(px,py));s.setf('player','velocity','vec2',(0.,0.));s.setf('player','fallStart','i32',py//16);s.setf('player','immune','bool',True);s.setf('player','immuneTime','i32',1000000)
 for slot,item,count in sc['inventory']:s.setinv(slot,item,count)
 for cell in ARENA_TILES:set_tile(s,cell)
 x,y=sc['target']
 for col,fx in [(x,0),(x+1,18)]:set_tile(s,dict(x=col,y=y+1,type=18,frameX=fx,frameY=0))
 set_tile(s,dict(x=x,y=y,type=sc['tile'],frameX=0,frameY=0))
 bestiary_placeholder(s);s.setf('Main','screenWidth','i32',1920);s.setf('Main','screenHeight','i32',1080);s.setf('Main','screenPosition','vec2',(50984.,8495.));s.setf('Main','mapEnabled','bool',True);s.setf('Main','renderNow','bool',True)
 s.callm2('clientInit','static','ProbeClientInit',[('str',str(run/'events.ndjson')),('str',str(run/'textures.json')),('bool',False),('bool',False)],static_type='Terraria.Main')
 s.callm2('setup','static','ProbeClientPrecedenceSetup',[('str',json.dumps(sc))],static_type='Terraria.Main')
 scan(s,'fixture');player_reg(s);s.callm2('biomes','reg','UpdateBiomes',[])
 previous=False
 for fi,f in enumerate(sc['frames']):
  s.setf('Main','screenPosition','vec2',(50984.,8495.));s.setf('Main','mouseX','i32',f['mouse'][0]-50984);s.setf('Main','mouseY','i32',f['mouse'][1]-8495)
  for ui,right in enumerate(f['updateRights'] if f['updateRights'] is not None else [f['right']]*f['updates']):
   s.callstatic('Terraria.Main','MouseOversClear');keys(s,{'MouseRight'} if right else set());s.setf('Main','mouseRight','bool',right);s.setf('Main','mouseRightRelease','bool',not previous);s.setf('player','mouseInterface','bool',False);s.setf('Main','playerInventory','bool',False)
   s.callstatic('Terraria.NPC','UpdateProtectedSpawnSlots');s.callstatic('Terraria.Main','ProbeClientAdvanceClock');s.callstatic('Terraria.Main','ProbeClientPrecedenceUpdate');previous=right
  s.setf('Main','mouseRight','bool',f['right']);s.setf('Main','mouseRightRelease','bool',not previous)
  s.callm2('draw'+str(fi),'static','ProbeClientPrecedenceDraw',[('i32',f['mouse'][0]),('i32',f['mouse'][1])],static_type='Terraria.Main');previous=f['right']
 s.callstatic('Terraria.Main','ProbeClientFinish');result,log=native_process(host,run,s.end())
 events=[json.loads(l) for l in (run/'events.ndjson').open()];assert events[-1]['kind']=='finish';assert not any(e['kind']=='legacyException' for e in events)
 rows=[e for e in events if e['kind'] in ['precedenceInit','afterUpdate','afterDraw']]
 report=dict(sourceAssembly='Terraria.exe',sourceSha256=sha(run/'original-source.exe'),worldSha256=sha(world),audioSupported=False,outerRandomSeed=42,namedRandomSeed=42,scope='complete Player.Update+world stages; complete HoverOverNPCs/InterfaceLogic2/4 and original lighting slices; exact extracted bubble reset, not GPU emote drawing or full Main.DoDraw',scenario=sc,rows=rows,eventCounts=dict(collections.Counter(e['kind'] for e in events)))
 exclusive(run/'native.json',json.dumps(report,indent=2).encode());print(json.dumps(dict(name=name,updates=sum(f['updates'] for f in sc['frames']),draws=len(sc['frames']),events=report['eventCounts'])),flush=True)
