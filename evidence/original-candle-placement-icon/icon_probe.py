"""Declared ordinary mouse cases, executing full original PlaceThing_Tiles or ItemCheck."""
import json,struct,sys
from pathlib import Path
sys.dont_write_bytecode=True
from candlelib import *
from craftlib import regsetf, bestiary_placeholder
from timeline import keys
BODY=(3246*16-2.,566*16-42.)
CELL=(3243,560)
COUNTS=('ItemCheck','OwnerOnly','PlaceThing','PlaceThingTiles','PlacementIconWrite','PlaceIt')
FIELDS={'cursorItemIconEnabled':'bool','cursorItemIconID':'i32','cursorItemIconPush':'i32','cursorItemIconReversed':'bool','itemAnimation':'i32','itemTime':'i32','IsAllowedToHoldItems':'bool','JustDroppedAnItem':'bool','noBuilding':'bool','noItems':'bool'}

def cases():
 out=[]
 def add(note,**values):
  q=dict(note=note,method='ItemCheck',item=148,stack=5,body=list(BODY),cell=list(CELL),held=False,animation=0,time=0,
         enabled=False,iconID=0,push=0,text='',reversed=False,ui=False,noBuilding=False,noItems=False,allowed=True,
         justDropped=False,cced=False,local=True,allowPlacement=False,occupant=None,lava=0,support=False,locked=False,smartShowing=False,smartMatch=True)
  q.update(values);out.append(q)
 for item in (148,3117,5322):
  for field,vs in [('baseline',({},)),('held',({'held':True},)),('animation',({'animation':8,'time':3},)),
                   ('ui',({'ui':True},)),('noBuilding',({'noBuilding':True},)),('noItems',({'noItems':True},)),
                   ('notAllowed',({'allowed':False},)),('dropped',({'justDropped':True},)),('CCed',({'cced':True},)),
                   ('remote',({'local':False},)),('occupied',({'occupant':1},)),('lava',({'lava':255},)),
                   ('preserve-other',({'iconID':3117 if item!=3117 else 5322,'push':7,'text':'kept','reversed':True},)),
                   ('enabled-before',({'enabled':True,'iconID':42,'push':-3,'text':'old'},)),
                   ('empty-active',({'stack':0,'animation':4},)),('empty-last-frame',({'stack':0,'animation':1},)),
                   ('empty-idle',({'stack':0},)),('last-consumed',({'stack':1,'held':True,'support':True},)),
                   ('out-of-range',({'cell':[3230,560]},))]:
   for extra in vs:add(str(item)+'-'+field,item=item,**extra)
  for extra in ({'noBuilding':True},{'allowed':False},{'justDropped':True},{'cced':True},{'local':False},{'cell':[3230,560]}):
   add('preserve-through-gate',item=item,enabled=True,iconID=5322,push=-7,text='kept-through-gate',**extra)
  for showing in (False,True):
   for matches in (False,True):
    add('smart-continuity',item=item,locked=True,smartShowing=showing,smartMatch=matches,iconID=3117,push=3,text='keep')
 # The original nested method writes before its allow-placement argument or time/use checks.
 for item in (148,3117,5322):
  for allow in (False,True):
   for location in (CELL,(3230,560)):
    add('tiles-allow-'+str(allow),method='PlaceThing_Tiles',item=item,allowPlacement=allow,cell=list(location),
        animation=14,time=5,held=False,iconID=5322,push=4,text='unchanged')
 # A local untyped item or tools must leave any existing UI/hover icon untouched.
 for item in (0,3507,3509):
  add('non-candle-'+str(item),item=item,enabled=True,iconID=3117,push=8,text='existing')
 # Float32 reach edges, using whole method and declared position, with no placement attempt.
 for dx in (0,2.5,15.75,-13):
  for x in range(3239,3255):add('reach',body=[BODY[0]+dx,BODY[1]],cell=[x,560])
 for q in out:q['bodyBits']=[struct.unpack('<I',struct.pack('<f',v))[0] for v in q['body']]
 return out

def capture_state(s,label):
 for field,kind in FIELDS.items():s.getf(label+'.'+field,'player',field,kind)
 player_reg(s);regf(s,'cursorItemIconText');regstr(s,label+'.text')
 player_reg(s);regf(s,'inventory');regidx(s,0);regf(s,'type');regval(s,label+'.item','i32')
 player_reg(s);regf(s,'inventory');regidx(s,0);regf(s,'stack');regval(s,label+'.stack','i32')
 s.callm2(label+'.desired','static','TileTargetDesired',[],ret='bool',static_type='Terraria.GameContent.SmartCursorHelper')
 for name in COUNTS:s.gets(label+'.count.'+name,'Terraria.Main','ProbeCount'+name,'i32')
 rng(s,label+'.rng.')

def build(world,cs):
 s=load_world(world);s.setf('Main','ignoreErrors','bool',False)
 s.callstatic('Terraria.Lighting','Initialize');s.callstatic('Terraria.Main','ProbeInitUnloadedGoreAssets')
 s.setf('player','position','vec2',BODY);s.setf('player','velocity','vec2',(0,0));s.setf('player','fallStart','i32',int(BODY[1])//16)
 s.setf('player','immune','bool',True);s.setf('player','immuneTime','i32',1000000);s.setinv(0,148,5)
 bestiary_placeholder(s);s.setf('Main','screenWidth','i32',1920);s.setf('Main','screenHeight','i32',1080)
 s.setf('Main','screenPosition','vec2',(BODY[0]+10-960,BODY[1]+21-540));s.setf('Main','mouseX','i32',960);s.setf('Main','mouseY','i32',400)
 keys(s,set());s.swap('UpdatePlayers');s.calli('Update',WHO)
 # All case targets have no valid table support, deliberately isolating preview from successful placement.
 for x in range(3229,3256):
  for y in (559,560,561):set_tile(s,dict(x=x,y=y,type=None,liquid=0))
 for k,q in enumerate(cs):
  label=str(k);s.setinv(0,q['item'],q['stack']);s.setf('player','position','vec2',q['body'])
  for field,value in [('itemAnimation',q['animation']),('itemAnimationMax',15),('itemTime',q['time']),('itemTimeMax',10),('reuseDelay',0),('whoAmI',WHO if q['local'] else 0),('cursorItemIconID',q['iconID']),('cursorItemIconPush',q['push'])]:s.setf('player',field,'i32',value)
  for field,value in [('controlUseItem',q['held']),('releaseUseItem',True),('delayUseItem',False),('pendingItemReuse',False),('channel',False),('cursorItemIconEnabled',q['enabled']),('cursorItemIconReversed',q['reversed']),('mouseInterface',q['ui']),('noBuilding',q['noBuilding']),('noItems',q['noItems']),('IsAllowedToHoldItems',q['allowed']),('JustDroppedAnItem',q['justDropped']),('stoned',q['cced'])]:s.setf('player',field,'bool',value)
  player_reg(s);regsetf(s,'cursorItemIconText','str',q['text'])
  cx,cy=q['cell'];sets(s,'Terraria.Player','tileTargetX','i32',cx);sets(s,'Terraria.Player','tileTargetY','i32',cy)
  sets(s,'Terraria.Main','SmartCursorShowing','bool',q['smartShowing'])
  sets(s,'Terraria.Main','SmartCursorX','i32',cx if q['smartMatch'] else cx+1)
  sets(s,'Terraria.Main','SmartCursorY','i32',cy)
  s.callm2('_locked','static','ProbeSetContinuity',[('bool',q['locked']),('i32',cx),('i32',cy)],static_type='Terraria.Main')
  set_tile(s,dict(x=cx,y=cy+1,type=19 if q['support'] else None,frameX=90,liquid=0))
  set_tile(s,dict(x=cx,y=cy,type=q['occupant'],liquid=q['lava'],liquidType=1))
  capture_state(s,label+'.before')
  if q['method']=='ItemCheck':s.call0('ItemCheck')
  else:s.callm2('tiles','player','PlaceThing_Tiles',[('bool',q['allowPlacement'])])
  capture_state(s,label+'.after')
  set_tile(s,dict(x=cx,y=cy,type=None,liquid=0))
  set_tile(s,dict(x=cx,y=cy+1,type=None,liquid=0))
 return s

if __name__=='__main__':
 cs=cases()
 with private_run('probe') as run:
  print('capturing',run,len(cs),'cases',flush=True)
  world=fixture_copy(run);host=make_host(run);add_instrumentation(run,host)
  s=build(world,cs);binary,log=native_process(host,run,s.end());flat=flatten(s.decode(binary))
  def state(label):
   st={f:flat[label+'.'+f] for f in FIELDS};st.update({f:flat[label+'.'+f] for f in ('text','item','stack','desired')})
   st['counts']={n:flat[label+'.count.'+n] for n in COUNTS}
   st['random']={'table':[flat[label+'.rng.rng'+str(i)] for i in range(56)],'index':flat[label+'.rng.cursor']}
   return st
  rows=[dict(input=q,before=state(str(k)+'.before'),after=state(str(k)+'.after')) for k,q in enumerate(cs)]
  exclusive(run/'native.json',(json.dumps({'world':str(world),'rows':rows},indent=2)+'\n').encode())
  print('saved',run/'native.json',flush=True)
