from pathlib import Path
import itertools,json
HERE=Path(__file__).resolve().parent
out=[]
def case(action='UpdateWeather',**kw):return dict(action=action,**kw)
# All external gates, including the freeze-wind/lantern nesting.
for net,menu,background,freeze,lantern,focus in itertools.product([0,1,2],[False,True],[0,1],[False,True],[False,True],[(True,False),(False,False),(False,True)]):
 out.append(case(net=net,menu=menu,background=background,freezeWind=freeze,lantern=lantern,selected=focus[0],playUnfocused=focus[1],thunderDelay=1,thunderDistance=20,lightningSpeed=.1))
for seed,alpha,bg,pending,counter in itertools.product([42,1147,-17],[0.,.1,.5,1.],[(-1.,0.),(0.,.5),(1.,1.)],[-21,49,66,100,101,200],[0,1,2]):
 out.append(case(seed=seed,alpha=alpha,rainStrength=alpha,cloudBG=bg[0],cloudBGAlpha=bg[1],pending=pending,weatherCounter=counter,clouds=70))
# Original independent GUID values are observed before FastRandom uses them.
for seed,life,wind,extreme,counter in itertools.product([42,1147,-17,0,1],[100,119,120,400,500],[-.85,-.7,-.35,0.,.35,.7,.85],[0,1,2,20],[-1,0,1,2]):
 out.append(case(seed=seed,life=life,wind=wind,extreme=extreme,windCounter=counter,weatherCounter=1))
for seed,force,skip,flashy,shimmer in itertools.product([42,1147,-17,0,1,2,7,11],[False,True],[False,True],[False,True],[-.1,0.,.1]):
 out.append(case('NewLightning',seed=seed,force=force,skipSound=skip,flashy=flashy,shimmer=shimmer))
for seed,wind,rain,gates in itertools.product([42,1147,-17,0,1,2,7,11],[-.8,-.7,-.6,-.5,0.,.5,.6,.7,.8],[.5,.6,.7,.8,.9,1.],[{},dict(centerTileY=600),dict(atmo=.999),dict(remix=True)]):
 out.append(case(seed=seed,wind=wind,rainStrength=rain,storm=True,**gates))
for seed,delay,speed,flash,flags in itertools.product([42,1147,-17],[0,1,2],[0.,.1],[0.,.99,1.], [{},dict(thunderSkip=True),dict(selected=False),dict(selected=False,playUnfocused=True)]):
 out.append(case(seed=seed,thunderDelay=delay,thunderDistance=50,lightningSpeed=speed,lightning=flash,centerY=6000,**flags))
for timer,alpha,rate,raining,storm,net,menu in itertools.product([-10.,-1.,0.,1.,1.1,2.,10000.],[0.,.1,.5,1.],[0,1,2,60],[False,True],[False,True],[0,1,2],[False,True]):
 out.append(case('updateCloudLayer',cloudBG=timer,alpha=alpha,dayRate=rate,raining=raining,storm=storm,net=net,menu=menu))
(HERE/'matrix-cases.json').write_text(json.dumps(out,indent=2)+'\n')
# Unmodified original control excludes only branches requiring GUID observation.
plain=[x for x in out if x.get('windCounter',100000)>1]
(HERE/'unmodified-cases.json').write_text(json.dumps(plain,indent=2)+'\n')
print(len(out),'observed;',len(plain),'unmodified complete calls')
