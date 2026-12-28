from pathlib import Path
import itertools,json
r=Path(__file__).resolve().parent
out=[]
for flags,alpha,wind,clock,remix in itertools.product([(False,False),(False,True),(True,False),(True,True)],[0,.39999997,.4,.45,.5,1],[0,.33999997,.34,.37,.39999997,.4,-.4],[(True,10799.9),(True,10800),(True,43200),(True,43200.1),(False,13500)],[False,True]):
 out.append(dict(action='UpdateWindyDayState',windy=flags[0],storm=flags[1],alpha=alpha,wind=wind,day=clock[0],time=clock[1],remix=remix))
(r/'music-cases.json').write_text(json.dumps(out,indent=2)+'\n')
out=[]
conditions=[dict(alpha=0),dict(alpha=.01),dict(alpha=.5),dict(alpha=1),dict(alpha=.5,snow=750),dict(alpha=1,snow=1500),dict(alpha=1,atmo=.39),dict(alpha=1,atmo=.4),dict(alpha=1,atmo=.7),dict(alpha=1,snow=750,atmo=.7),dict(alpha=1,snow=300,low=True)]
for action,seed,gfx,active,flags in itertools.product(['NewRain','NewRainForced'],[42,1147,-17],[0,.79,.8,.8000001,1],[0,374,749,750],conditions):
 out.append(dict(action=action,seed=seed,gfx=gfx,activeCount=active,stale=True,water=(seed%14),**flags))
(r/'create-cases.json').write_text(json.dumps(out,indent=2)+'\n')
out=[]
for terrain in ['air','wall','solid','half','slope','actuated','platform','mixed']:
 for seed,alpha,velocity,wind in itertools.product([42,1147,-17],[.1,.5,1],[(0,0),(5,-10),(-5,10)],[-.8,0,.8]):out.append(dict(action='MakeRain',terrain=terrain,seed=seed,alpha=alpha,playerVX=velocity[0],playerVY=velocity[1],current=wind))
for flags in [dict(net=2),dict(net=1),dict(menu=True),dict(paused=True),dict(zoneRain=False),dict(shimmer=.1),dict(bossCached=True),dict(moonlord=1),dict(invasion=1),dict(snowMoon=True),dict(pumpkinMoon=True),dict(dd2=True),dict(selected=False),dict(selected=False,playUnfocused=True),dict(alpha=0),dict(activeCount=750),dict(activeCount=749),dict(remix=True,terrain='wall')]:out.append(dict(action='MakeRain',**flags))
(r/'make-cases.json').write_text(json.dumps(out,indent=2)+'\n')
print('music',len(json.loads((r/'music-cases.json').read_text())),'create',len(json.loads((r/'create-cases.json').read_text())),'make',len(out))
