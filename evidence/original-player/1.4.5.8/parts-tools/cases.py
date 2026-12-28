from pathlib import Path
import json, random, struct, sys

p = Path(sys.argv[1]); rand = random.Random(1458)
cmd = bytearray(struct.pack('<Bf',15,2401*16))
for kind,id,yes in [(0,1,True),(0,19,True),(1,19,True)]:
    cmd.extend(struct.pack('<BBi?',5,kind,id,yes))

def fb(v): return struct.unpack('<I',struct.pack('<f',v))[0]
def tile(x,y,id=0,half=False,slope=0,act=False,frame=0):
    cmd.extend(struct.pack('<BiiH??B?hh',2,x,y,id,id!=0,half,slope,act,0,frame))
rect=[(x,y) for x in range(5,16) for y in range(4,16)]
static=[(x,y) for x,y in rect if 8<=x<=12 and 8<=y<=12]
for x,y in rect: tile(x,y)
traces=[]
for op in (12,13,14):
    for i in range(500):
        for x,y in static: tile(x,y)
        width=rand.choice([10,20,25]); height=rand.choice([12,32,42]); direction=rand.choice([-1,1]); flag=bool(i%2)
        vel=[rand.randrange(-16,17)/2,rand.randrange(-10,25)/2]
        pos=[rand.randrange(260,361)/2, rand.randrange(284,357)/2-height]
        stepSpeed=rand.choice([1,.2,2.3]); gfx=rand.choice([0,3,-4.5])
        cells=[]
        if op==13:
            if direction==-1: pos[1]=rand.randrange(290,345)/2
            for x,y in rand.sample(static,rand.randrange(1,11)):
                id=rand.choice([1,1,19]); shape=rand.randrange(6); frame=rand.choice([0,0,900]) if id==19 else 0
                act=rand.randrange(5)==0
                tile(x,y,id,shape==1,max(0,shape-1),act,frame)
                cells.append(dict(x=x,y=y,id=id,shape=shape,actuated=act,frameY=frame,amount=0,lava=False))
        else:
            pos[1]=rand.randrange(293,345)/2-height
            choices=[(x,y) for x,y in static if 9<=y<=12]
            for x,y in rand.sample(choices,rand.randrange(1,12)):
                id=rand.choice([0,0,1,19]) if op==14 else 0
                lava=bool(rand.randrange(2)); fill=rand.randrange(1,256) if id==0 else 0
                half=id!=0 and rand.randrange(2)==0
                if id==0: cmd.extend(struct.pack('<BiiB?',11,x,y,fill,lava))
                else: tile(x,y,id,half)
                cells.append(dict(x=x,y=y,id=id,shape=int(half),actuated=False,frameY=0,amount=fill,lava=lava))
        item=dict(op=op,position=list(map(fb,pos)),velocity=list(map(fb,vel)),width=width,height=height,
          gravity=direction,flag=flag,gfx=fb(gfx),stepSpeed=fb(stepSpeed),cells=cells,fallThrough=i%7==0)
        if op==12: cmd.extend(struct.pack('<B4fii??',op,*pos,*vel,width,height,item['fallThrough'],flag))
        else: cmd.extend(struct.pack('<B6fiii?',op,*pos,*vel,stepSpeed,gfx,width,height,direction,flag))
        traces.append(item)
cmd.append(0)
(p/'parts-commands.bin').write_bytes(cmd)
(p/'parts-cases.json').write_text(json.dumps(traces,separators=(',',':')))
print(f'{len(traces)} cases, {len(cmd)} command bytes')
