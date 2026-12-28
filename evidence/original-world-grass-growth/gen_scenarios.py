"""Declared native fixtures for the grass leaf. Only worlds and call sequences are declared; every expected value is captured from the real methods."""
import json,random,sys
W,H=60,40
rng=random.Random(20261119)
S=[]
def tile(x,y,active=1,type=0,liquid=0,lava=0,paint=0,fb=0,inv=0,wall=0):return [int(v) for v in (x,y,active,type,liquid,lava,paint,fb,inv,wall)]
def scenario(name,tiles,calls,seed=None,surface=25.0,growU=False):
    S.append({'name':name,'w':W,'h':H,'surface':surface,'growUnderground':growU,'seed':seed if seed is not None else rng.randint(1,10**6),'tiles':tiles,'calls':calls})
def growth(i,j,underground=False,minI=None,maxI=None,minJ=None,maxJ=None):
    return {'op':'growth','i':i,'j':j,'minI':i-1 if minI is None else minI,'maxI':i+2 if maxI is None else maxI,'minJ':j-1 if minJ is None else minJ,'maxJ':j+2 if maxJ is None else maxJ,'underground':underground}
def spread(x,y,dirt=0,grass=2,rep=False,color=(0,0,0)):return {'op':'spread','x':x,'y':y,'dirt':dirt,'grass':grass,'repeat':rep,'color':[int(c) for c in color]}
def edit(x,y,active,type,liquid=0,lava=0):return {'op':'edit','x':x,'y':y,'active':bool(active),'type':type,'liquid':liquid,'lava':bool(lava)}
def walls(r,x,y):return {'op':'walls','range':r,'x':x,'y':y}
KINDS=[('air',30),('dirt',24),('stone',14),('grass',16),('water',3),('lava',3),('sand',3),('plant',3),('platform',2),('mud',2)]
def rand_tile(x,y):
    k=rng.choices([a for a,_ in KINDS],[b for _,b in KINDS])[0]
    paint=rng.choice([0,0,0,5,12]);fb=rng.random()<.05;inv=rng.random()<.03
    if k=='air':return None
    if k=='dirt':return tile(x,y,1,0,paint=paint,fb=fb,inv=inv)
    if k=='stone':return tile(x,y,1,1)
    if k=='grass':return tile(x,y,1,2,paint=paint,fb=fb,inv=inv)
    if k=='water':return tile(x,y,0,0,liquid=rng.choice([40,255]))
    if k=='lava':return tile(x,y,0,0,liquid=rng.choice([40,255]),lava=1)
    if k=='sand':return tile(x,y,1,53)
    if k=='plant':return tile(x,y,1,3)
    if k=='platform':return tile(x,y,1,19)
    if k=='mud':return tile(x,y,1,59)
def world_block(cx,cy,hw,hh,extra_air=0):
    t=[]
    for x in range(cx-hw,cx+hw+1):
        for y in range(cy-hh,cy+hh+1):
            if 0<=x<W and 0<=y<H:
                c=rand_tile(x,y)
                if c:t.append(c)
    return t
# surface random worlds, mixed call sequences
for n in range(120):
    cx,cy=rng.randint(14,44),rng.randint(12,27)
    tiles=world_block(cx,cy,rng.randint(4,8),rng.randint(3,6))
    grass=[(t[0],t[1]) for t in tiles if t[3]==2 and t[2]]
    calls=[]
    for k in range(rng.randint(6,14)):
        r=rng.random()
        if grass and r<.55:
            i,j=rng.choice(grass)
            if rng.random()<.25:calls.append(growth(i,j,False,i-rng.randint(1,3),i+rng.randint(1,4),j-rng.randint(1,3),j+rng.randint(1,4)))
            else:calls.append(growth(i,j,False))
        elif r<.65:
            i,j=rng.randint(cx-6,cx+6),rng.randint(cy-4,cy+4);calls.append(growth(i,j,rng.random()<.4))
        elif r<.80:
            x,y=rng.randint(cx-6,cx+6),rng.randint(cy-4,cy+4)
            if rng.random()<.7:calls.append(spread(x,y,0,2,rng.random()<.5,(rng.choice([0,3,9]),rng.random()<.2,rng.random()<.1)))
            else:calls.append(spread(x,y,59,60,rng.random()<.5))
        elif r<.9:
            x,y=rng.randint(cx-6,cx+6),rng.randint(cy-4,cy+4);calls.append(edit(x,y,rng.random()<.6,rng.choice([0,1,2,53,59]),rng.choice([0,0,100]),0))
        else:
            calls.append(spread(rng.randint(cx-6,cx+6),rng.randint(cy-4,cy+4),0,2,True))
    scenario(f'random-surface-{n}',tiles,calls,growU=rng.random()<.3,surface=rng.choice([25.0,25.0,18.0,30.0]))
# exposed: a grass block next to dirt with open air above
for n in range(20):
    x0=rng.randint(14,40);y0=rng.randint(14,24)
    tiles=[tile(x0,y0,1,2)]+[tile(x0+d,y0,1,0) for d in (-1,1,2)]+[tile(x0+d,y0+1,1,1) for d in range(-2,4)]
    scenario(f'exposed-{n}',tiles,[growth(x0,y0)]*rng.randint(2,6)+[growth(x0,y0,minJ=y0-3,maxJ=y0+3)])
# repeat chain through recursion
for n in range(10):
    y0=rng.randint(14,22);tiles=[tile(x,y0,1,0) for x in range(16,44)]+[tile(x,y0+1,1,1) for x in range(15,45)]
    scenario(f'repeat-chain-{n}',tiles,[spread(rng.randint(18,40),y0,0,2,True),spread(30,y0,0,2,True),growth(20,y0-1)],surface=25.0)
# blocked / enclosed, lava exception, liquid
for n in range(20):
    x0=rng.randint(16,40);y0=rng.randint(14,24)
    tiles=[tile(x0+dx,y0+dy,1,1) for dx in (-1,0,1) for dy in (-1,0,1)]
    tiles=[t for t in tiles if not(t[0]==x0 and t[1]==y0)]+[tile(x0,y0,1,0),tile(x0-2,y0,1,2)]
    calls=[spread(x0,y0,0,2,False),growth(x0-2,y0)]
    kind=n%4
    if kind==1:tiles=[t for t in tiles if not(t[0]==x0+1 and t[1]==y0)];tiles.append(tile(x0+1,y0,0,0,liquid=200,lava=1))  # lava neighbour: enclosed
    if kind==2:tiles=[t for t in tiles if not(t[0]==x0+1 and t[1]==y0)];tiles.append(tile(x0+1,y0,0,0,liquid=0))          # air: exposed
    if kind==3:tiles=[t for t in tiles if not(t[0]==x0+1 and t[1]==y0)];tiles.append(tile(x0+1,y0,1,19))                    # platform (not solid)
    scenario(f'blocked-{n}',tiles,calls+[spread(x0,y0,0,2,False)],growU=n%2==0)
# already converted
for n in range(12):
    y0=rng.randint(14,22);tiles=[tile(x,y0,1,2) for x in range(18,40)]+[tile(x,y0+1,1,0) for x in range(18,40)]
    i=rng.randint(20,36);scenario(f'converted-{n}',tiles,[growth(i,y0),growth(i,y0,minJ=y0-2,maxJ=y0+3),growth(i,y0+1),growth(i,y0,True)])
# world edge
edges=[(10,20),(11,20),(49,20),(48,20),(30,10),(30,11),(30,29),(30,28),(9,20),(50,20),(30,9),(30,30),(0,0),(59,39),(10,10),(49,29)]
for n,(ex,ey) in enumerate(edges):
    tiles=[tile(ex+dx,ey+1,1,1) for dx in range(-2,3) if 0<=ex+dx<W and ey+1<H]+[tile(ex+dx,ey,1,0) for dx in (-2,-1,1,2) if 0<=ex+dx<W]
    if 0<=ex<W and 0<=ey<H:tiles.append(tile(ex,ey,1,2))
    tiles=[t for t in tiles if 0<=t[0]<W and 0<=t[1]<H]
    calls=[growth(ex,ey),spread(ex+1,ey,0,2,True),spread(ex-1,ey,0,2,True),growth(ex,ey,minI=ex-3,maxI=ex+4,minJ=max(0,ey-2),maxJ=ey+3)]
    scenario(f'edge-{ex}-{ey}',tiles,calls)
# the original throws when tile(i,minJ) is outside the array
scenario('edge-minJ-outside',[tile(30,12,1,2),tile(31,12,1,0)],[growth(30,12,minJ=-1),growth(30,12,minJ=H),growth(30,12)])
# SpreadGrassWalls: ordinary tiles, infected tiles with ordinary target walls, infected wall without a matching tile
for n in range(40):
    cx,cy=rng.randint(16,42),rng.randint(14,26);tiles=[]
    for x in range(cx-6,cx+7):
        for y in range(cy-5,cy+6):
            r=rng.random()
            ty=rng.choice([0,1,2,23,25,32,109,199,200,352,492,662]) if r<.6 else None
            wl=rng.choice([0,0,2,3,4,69,217,220,1,5,60,62,69]) if rng.random()<.5 else 0
            if ty is not None:tiles.append(tile(x,y,1,ty,wall=wl))
            elif wl:tiles.append(tile(x,y,0,0,wall=wl))
    calls=[walls(rng.randint(1,3),rng.randint(cx-3,cx+3),rng.randint(cy-3,cy+3)) for _ in range(rng.randint(6,16))]
    S.append({'name':f'walls-random-{n}','w':W,'h':H,'surface':25.0,'growUnderground':False,'seed':rng.randint(1,10**6),'tiles':tiles,'calls':calls})
# designed Convert-free infected-wall cases: target wall 63..68 exists but no matching infected tile is within range
for n,(wall_here,target_wall) in enumerate([(3,63),(3,64),(3,65),(3,66),(3,67),(3,68),(69,63),(217,66),(220,68),(3,62),(3,69)]):
    cx,cy=30,20;tiles=[tile(x,y,1,rng.choice([0,1,2]),wall=(wall_here if (x,y)==(cx,cy) else target_wall if x!=cx else 0)) for x in range(cx-5,cx+6) for y in range(cy-4,cy+5)]
    S.append({'name':f'walls-designed-{n}','w':W,'h':H,'surface':25.0,'growUnderground':False,'seed':rng.randint(1,10**6),'tiles':tiles,'calls':[walls(r,cx,cy) for r in (1,2,3)]*4})
# walls: infected walls with safe tiles (no Convert), varied target-wall patterns so the drawn offsets decide the outcome
for n in range(40):
    cx,cy=rng.randint(18,40),rng.randint(15,25);tiles=[]
    for x in range(cx-6,cx+7):
        for y in range(cy-5,cy+6):
            wl=rng.choice([0,3,62,63,64,65,66,67,68,69,70,217])
            tiles.append(tile(x,y,1,rng.choice([0,1,2,53]),wall=wl))
    S.append({'name':f'walls-pattern-{n}','w':W,'h':H,'surface':25.0,'growUnderground':False,'seed':rng.randint(1,10**6),'tiles':tiles,'calls':[walls(rng.randint(1,3),rng.randint(cx-3,cx+3),rng.randint(cy-3,cy+3)) for _ in range(20)]})
# SpreadGrass with a dirt type that CanBeClearedDuringGeneration forbids (and one that allows) at the same exposed spot
for n,dirt_type in enumerate([41,43,44,226,237,367,396,404,481,59,1,53]):
    y0=rng.randint(14,22);tiles=[tile(x,y0,1,dirt_type) for x in range(24,34)]+[tile(x,y0+1,1,1) for x in range(23,35)]
    scenario(f'clearable-{dirt_type}',tiles,[spread(28,y0,dirt_type,2,True),spread(26,y0,dirt_type,60,False)],surface=25.0,growU=True)
# walls that reach Convert (declared boundary): both sides must stop with an error at the same call
for n in range(60):
    cx,cy=rng.randint(18,40),rng.randint(15,25);tiles=[]
    for x in range(cx-6,cx+7):
        for y in range(cy-5,cy+6):
            tiles.append(tile(x,y,1,rng.choice([0,1,2,23,25,32,199,200,352,109,110,492]),wall=rng.choice([0,3,62,63,64,65,66,67,68,69,70,217])))
    S.append({'name':f'walls-convert-{n}','w':W,'h':H,'surface':25.0,'growUnderground':False,'seed':rng.randint(1,10**6),'tiles':tiles,'calls':[walls(rng.randint(1,3),rng.randint(cx-3,cx+3),rng.randint(cy-3,cy+3)) for _ in range(12)]})
# a forest tree above exposed dirt next to grass: the tree stays valid on plain grass, so nothing else happens
for n in range(8):
    x0=rng.randint(18,38);y0=rng.randint(15,22)
    tiles=[tile(x0,y0,1,2),tile(x0+1,y0,1,0),tile(x0+1,y0-1,1,5),tile(x0+1,y0-2,1,5),tile(x0+1,y0+1,1,1),tile(x0,y0+1,1,1),tile(x0+2,y0,1,1),tile(x0+2,y0-1,0,0)]
    scenario(f'tree-above-{n}',tiles,[growth(x0,y0),spread(x0+1,y0,0,2,True)])
# infected tile exactly at distance `range` (search-box edge): Convert is reached only with an inclusive box
for n in range(16):
    cx,cy=30,20;r=1+n%3;side=n//3 % 4
    tiles=[tile(x,y,1,1,wall=(3 if (x,y)==(cx,cy) else 63)) for x in range(cx-6,cx+7) for y in range(cy-6,cy+7)]
    ex,ey=[(cx+r,cy),(cx-r,cy),(cx,cy+r),(cx,cy-r)][side]
    tiles=[t for t in tiles if (t[0],t[1])!=(ex,ey)]+[tile(ex,ey,1,23,wall=63)]
    S.append({'name':f'walls-box-edge-{n}','w':W,'h':H,'surface':25.0,'growUnderground':False,'seed':rng.randint(1,10**6),'tiles':tiles,'calls':[walls(r,cx,cy)]*10})
json.dump({'scenarios':S},open(sys.argv[1] if len(sys.argv)>1 else 'scenarios.json','w'))
print(len(S),'scenarios')
