"""Read-only native Terraria 1.4.5.8 door and fighter observations.

All assembly instrumentation observes original methods; no AI, door, KillTile,
TileFrame, sound or random implementation is replaced.
"""
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from base_probe import add_instrumentation, load_world, make_host, parse_log
from capture_opening import CStream, WHO, rng_capture, snapshot, player_reg
from forestlib import cells2, npc_reg, regsetf, sf2reg, regf, regidx
from meleelib import spawn_npc
from safeio import WORLD, private_run, exclusive, native_process, sha

X, Y = 3300, 600
BOX = (X - 16, Y - 12, X + 16, Y + 4)
SMALL = (X - 3, Y - 5, X + 3, Y + 1)

def mark(s, n):
    s.callm2('marker', 'static', 'ProbeDoorMarker', [('i32', n)], static_type='Terraria.Main')

def setnpc(s, slot, name, kind, value):
    npc_reg(s, slot)
    regsetf(s, name, kind, value)

def arena(s, style, direction, blocked=False, missing=False, actuated=False, variant=0):
    s.fill(*BOX)
    for x in range(BOX[0], BOX[2] + 1):
        s.tile(dict(x=x, y=Y, type=1))
    s.tile(dict(x=X, y=Y-4, type=1))
    for row in range(3):
        if missing and row == 0:
            continue
        s.tile(dict(x=X, y=Y-3+row, type=10, frameX=(style // 36)*54 + variant*18,
                    frameY=(style % 36)*54 + row*18))
    if blocked:
        s.tile(dict(x=X+direction, y=Y-2, type=1, inActive=actuated))

def geometries(flat, key, box):
    return [[x,y,c['type'],c['half'],c['inActive'],c['slope'],c['liquid'],c['liquidType'],
             c['frameX'],c['frameY'],c['active'],c['wall'],c['color']]
            for (x,y),c in cells2(flat[key], *box).items()]

def events(log):
    output, current = {}, -1
    lines=iter(log.splitlines())
    lengths={-460010:3,-460011:1,-460020:5,-460030:6}
    for line in lines:
        if line == '-460000':
            current=int(next(lines)); output[current]=[]
        elif line in tuple(map(str,lengths)):
            n=int(line)
            args=[int(next(lines)) for _ in range(lengths[n])]
            if current >= 0: output[current].append([n,*args])
    return output

def capture():
    with private_run('native') as (run,_):
        print(run,flush=True)
        world=run/'dungeon.wld'; exclusive(world,WORLD.read_bytes())
        s=load_world(world)
        for i in range(200): setnpc(s,i,'active','bool',False)
        s.setf('Main','dayTime','bool',False)
        s.dump_arr('tileSolid','Terraria.Main','tileSolid','bool')
        s.dump_arr('tileSolidTop','Terraria.Main','tileSolidTop','bool')
        s.dump_arr('platforms','Terraria.ID.TileID+Sets','Platforms','bool')
        s.gets('worldSurface','Terraria.Main','worldSurface','f64')
        s.gets('rockLayer','Terraria.Main','rockLayer','f64')
        cases=[]
        # Actual native OpenDoor, each of the three clicked rows and both swings.
        for style in [0,1,5,10,11,12,13,18,35,36,37,53]:
            for direction in [-1,1]:
                for row in range(3):
                    cases.append(dict(style=style,direction=direction,row=row,blocked=False,missing=False))
        for direction in [-1,1]:
            for opts in [dict(blocked=True),dict(blocked=True,actuated=True),dict(missing=True)]:
                cases.append((dict(style=0,direction=direction,row=1,blocked=False,missing=False) | opts))
        for i,c in enumerate(cases):
            arena(s,c['style'],c['direction'],c['blocked'],c['missing'],c.get('actuated',False),i%3)
            p=f'open{i}'
            s.dump2(p+'.before',*SMALL)
            mark(s,10000+i)
            s.callm2(p+'.opened','static','OpenDoor',[('i32',X),('i32',Y-3+c['row']),('i32',c['direction'])],ret='bool',static_type='Terraria.WorldGen')
            s.dump2(p+'.after',*SMALL)
        scenarios=[]
        dims={31:(18,40),294:(18,40),295:(18,40),296:(18,40),-13:(16,36),-14:(20,46)}
        marker=20000
        for netid in dims:
            for direction in [-1,1]:
                for blocked in [False,True]:
                    index=len(scenarios); p=f'npc{index}'
                    arena(s,0,direction,blocked)
                    for slot in range(200):setnpc(s,slot,'active','bool',False)
                    width,height=dims[netid]
                    left=X*16-width-5 if direction==1 else (X+1)*16+5
                    s.setf('player','position','vec2',((X+10*direction)*16,Y*16-42))
                    spawn_npc(s,p+'.spawn',left+width//2,Y*16,netid)
                    for name,kind,value in [('direction','i32',direction),('spriteDirection','i32',direction),
                                            ('target','i32',WHO)]:setnpc(s,index,name,kind,value)
                    s.seed(30100+index)
                    s.dump2(p+'.before',*BOX)
                    snapshot(s,p+'.player',player_reg,dict(active='bool',dead='bool',ghost='bool',position='vec2',width='i32',height='i32',aggro='i32',itemAnimation='i32'))
                    frames=180
                    scenarios.append(dict(netId=netid,direction=direction,blocked=blocked,frames=frames,marker=marker))
                    for tick in range(frames):
                        mark(s,marker+tick)
                        s.callm('npc','maininst','UpdateWorld_NPCs',[])
                        s.dump2(f'{p}.{tick}.tiles',*SMALL)
                    marker+=frames
        host=make_host(run);add_instrumentation(run,host)
        binary,log=native_process(host,run,s.end())
        flat={k:v['ret'] if isinstance(v,dict) and 'ret' in v else v for k,v in s.decode(binary)}
        observed=events(log);ticks=parse_log(log)
        opening=[]
        for i,c in enumerate(cases):
            p=f'open{i}'
            opening.append(dict(**c,before=geometries(flat,p+'.before',SMALL),after=geometries(flat,p+'.after',SMALL),
                                opened=flat[p+'.opened'],events=observed[10000+i]))
        cursor=0
        for index,c in enumerate(scenarios):
            p=f'npc{index}'
            c['tiles']=geometries(flat,p+'.before',BOX)
            c['player']={k:flat[p+'.player.'+k] for k in ['active','dead','ghost','position','width','height','aggro','itemAnimation']}
            c['rows']=[]
            for tick in range(c['frames']):
                records=ticks[cursor];cursor+=1
                assert len(records)==1,(index,tick,len(records))
                c['rows'].append(dict(npc=records[0],tiles=geometries(flat,f'{p}.{tick}.tiles',SMALL),events=observed[c['marker']+tick]))
        assert cursor==len(ticks)
        report=dict(version='1.4.5.8',worldSha256=sha(world),box=BOX,checkBox=SMALL,width=4200,height=1200,
                    surface=flat['worldSurface'],rock=flat['rockLayer'],tileSolid=flat['tileSolid'],tileSolidTop=flat['tileSolidTop'],
                    platforms=flat['platforms'],opening=opening,scenarios=scenarios)
        exclusive(run/'native.json',json.dumps(report,separators=(',',':')).encode())
        print('PASS capture',len(opening),'OpenDoor cases',len(scenarios),'fighter scenarios',len(ticks),'updates',flush=True)

if __name__=='__main__':capture()
