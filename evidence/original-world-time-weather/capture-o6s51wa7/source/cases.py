"""Declared independent method inputs; rare seeds were found with original RNG."""
from pathlib import Path
import itertools,json
HERE=Path(__file__).resolve().parent
base=json.loads((HERE/'primitive-smoke-cases.json').read_text())[0]
base.update(forceCoin=False,life=100,defense=0,anniversary=False,good=False,low=False,oldStrength=None)
def case(action,**kwargs):return dict(base,action=action,**kwargs)
seeds=[42,1147,-17,0,1,2,7,11,224892,66554]
out=[]
for seed,clouds,bg,forever,maxout,strength in itertools.product(seeds[:6],[0,100,101,150,151,200],[-1.,0.,1.],[0,5184000],[False,True],[None,.05,.7]):
 out.append(case('ChangeRain',seed=seed,clouds=clouds,cloudBG=bg,rainTime=forever,maxOut=maxout,strength=strength))
for seed,luck,flags,force,active in itertools.product(seeds,[-1.,0.,1.],['ordinary','anniversary','anniversary-good','remix','no-surface'],[False,True],[False,True]):
 out.append(case('StartRain',seed=seed,luck=luck,anniversary=flags.startswith('anniversary'),good=flags=='anniversary-good',remix=flags=='remix',surface=flags!='no-surface',forceCoin=force,rain=active))
for seed,time,maxout in itertools.product(seeds,[0,1,5183999,5184000],[False,True]):
 out.append(case('StopRain',seed=seed,rain=True,rainTime=time,rainStrength=.05,maxOut=maxout))
for action,seed,active,time,announce,raining,world in itertools.product(['StartSlimeRain','StopSlimeRain'],seeds[:4],[False,True],[-1.,0.,1.,50000.],[False,True],[False,True],['ordinary','remix','no-surface']):
 out.append(case(action,seed=seed,slime=active,slimeTime=time,announce=announce,rain=raining,remix=world=='remix',surface=world!='no-surface'))
for active,time,warning in itertools.product([False,True],[-1.,0.,100.],[0,1,2,420]):
 out.append(case('UpdateSlimeRainWarning',slime=active,slimeTime=time,warning=warning))
for seed,wind,pair,hard,rate,levels in itertools.product(seeds[:4]+[224892],[0.,.59999996,.6,-.6,.8],[(False,0),(True,0),(True,1),(True,16),(True,86400),(True,86401)],[False,True],[0,1,3],[(0.,.7),(.5,.1)]):
 out.append(case('Sandstorm.UpdateTime',seed=seed,wind=wind,sand=pair[0],sandTime=pair[1],hard=hard,dayRate=rate,severity=levels[0],intended=levels[1]))
for action,seed,active,level in itertools.product(['Sandstorm.StartSandstorm','Sandstorm.StopSandstorm','Sandstorm.ChangeSeverityIntentions','Sandstorm.UpdateSeverity'],seeds,[False,True],[(0.,0.),(.5,.1),(.1,.1005),(1.,1.2)]):
 out.append(case(action,seed=seed,sand=active,sandTime=100,severity=level[0],intended=level[1]))
conditions=[{},dict(slimeTime=-10.),dict(slimeTime=-1.),dict(slime=True,slimeTime=1.),dict(slime=True,slimeTime=500.),dict(rain=True,rainTime=1,rainStrength=.5),dict(rain=True,rainTime=10000,rainStrength=.5),dict(rain=True,rainTime=5184000,rainStrength=.05)]
for life,defense,flags,seed,rate in itertools.product([100,119,120,140,141,400,500],[0,8,9],conditions,[42,1147,-17,224892,66554],[0,1,2]):
 out.append(case('UpdateTime',life=life,defense=defense,seed=seed,dayRate=rate,**flags))
for flags,seed in itertools.product([dict(freezeRain=True),dict(lantern=True),dict(nextLantern=True),dict(busy=True),dict(expert=True),dict(remix=True),dict(surface=False),dict(king=True,hard=True),dict(oldStrength=.9)],seeds):
 out.append(case('UpdateTime',life=400,defense=10,seed=seed,**flags))
for day,time in [(True,26999.),(True,27000.),(True,48600.),(True,53999.),(False,16199.),(False,16200.),(False,32399.)]:
 for seed,rain in itertools.product(seeds[:3],[False,True]):out.append(case('UpdateTime',time=time,day=day,seed=seed,rain=rain,rainTime=10000,rainStrength=.5))
(HERE/'method-cases.json').write_text(json.dumps(out,indent=2)+'\n')
print(len(out),'declared independent complete-method cases')
