import itertools
from plrlib import *
from framelib import cells2
s=PlrStream();host_base(s,sys.argv[1])
x,y=2052,285
cases=[]
for l,r,dl,dr in itertools.product(range(3),repeat=4):
    s.fill(x-2,y-2,x+3,y+3)
    for i in range(x-2,x+3):
        for j in range(y-2,y+3):
            s.tile(dict(x=i,y=j,type=0,active=False))
    s.tile(dict(x=x,y=y,type=19,frameX=0,frameY=0))
    cases.append((l,r,dl,dr))
    for i,j,kind in ((x-1,y,l),(x+1,y,r),(x-1,y+1,dl),(x+1,y+1,dr)):
        if kind:
            s.tile(dict(x=i,y=j,type=19 if kind==1 else 1,frameX=0,frameY=0))
    s.tileframe(x,y)
    s.dump2(str(len(cases)-1),x,y,x,y)
r,_=run_named('flat_platform_frame',s)
out=[]
for tag,raw in r:
    if tag.isnumeric():
        c=cells2(raw,x,y,x,y)[(x,y)]
        out.append(dict(mask=cases[int(tag)],fx=c['frameX'],fy=c['frameY'],active=c['active']))
json.dump(out,open(os.path.join(HERE,'platforms.json'),'w'))
for entry in out:
    if entry['mask'][2:]==(0,0):print(entry)
