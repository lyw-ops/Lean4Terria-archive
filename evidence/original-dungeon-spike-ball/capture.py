"""Initial-input-driven native Dungeon Spike Ball (70) update runs."""
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base_probe import load_world,make_host,add_instrumentation,parse_log,PLAYER,object_at
from capture_opening import snapshot,player_reg,rng_capture
from forestlib import npc_reg,regsetf,cells2
from meleelib import spawn_npc
from safeio import WORLD,private_run,exclusive,native_process

X=3300
def setnpc(s,name,kind,value):npc_reg(s,0);regsetf(s,name,kind,value)

def cells(flat,key,box):
    return [[x,y,c['type'],c['half'],c['inActive'],c['slope'],c['liquid'],c['liquidType'],
             c['frameX'],c['frameY'],c['active'],c['wall'],c['color']]
            for (x,y),c in cells2(flat[key],*box).items()]

def capture():
    with private_run('controlled')as(run,_):
        print(run,flush=True)
        world=run/'world.wld';exclusive(world,WORLD.read_bytes())
        s=load_world(world)
        s.dump_arr('tileSolid','Terraria.Main','tileSolid','bool')
        s.dump_arr('tileSolidTop','Terraria.Main','tileSolidTop','bool')
        s.dump_arr('platforms','Terraria.ID.TileID+Sets','Platforms','bool')
        s.dump_arr('slimeCanContainItems','Terraria.ID.NPCID+Sets','SlimeCanContainItems','bool')
        s.getf_idx('frameCount','Main','npcFrameCount',70)
        s.gets('surface','Terraria.Main','worldSurface','f64');s.gets('rock','Terraria.Main','rockLayer','f64')
        specs=[('seed-'+str(i),600,1 if i%2==0 else -1,360) for i in range(15)]
        specs += [('all-solid',600,1,360),('above-target',600,1,360),('offscreen',600,1,180)]
        scenarios=[]
        for index,(name,y,direction,frames)in enumerate(specs):
            # Cover the entire 51-pixel hitbox over the AI20 orbit, including
            # WetCollision's neighbouring tiles; movement itself ignores solids.
            p=str(index);box=(X-64,y-24,X+64,y+24)
            for slot in range(200):npc_reg(s,slot);regsetf(s,'active','bool',False)
            for _ in range(60):s.callstatic('Terraria.NPC','UpdateProtectedSpawnSlots')
            s.fill(*box)
            for x in range(box[0],box[2]+1):s.tile(dict(x=x,y=y,type=1))
            if name=='all-solid':
                for xx in range(X-30,X+31):
                    for yy in range(y-12,y+5):s.tile(dict(x=xx,y=yy,type=1))
            if name=='ledge-and-wall':
                for x in [X+5,X+6]:s.tile(dict(x=x,y=y-1,type=1,halfBrick=True))
                for x in [X+10,X+11]:s.tile(dict(x=x,y=y-2,type=1,slope=1))
                for yy in range(y-5,y):s.tile(dict(x=X+18,y=yy,type=1))
            s.setf('Main','dayTime','bool',name!='surface-night')
            s.setf('player','position','vec2',((X+10*direction)*16-2,y*16-42))
            spawn_npc(s,p+'.spawn',X*16,y*16,70)
            if name=='hurt-regen':setnpc(s,'life','i32',100)
            if name=='above-target':s.setf('player','position','vec2',((X+10)*16-2,(y-30)*16-42))
            s.seed(81000+index)
            s.dump2(p+'.tiles',*box)
            snapshot(s,p+'.player',player_reg,PLAYER)
            scenarios.append(dict(name=name,seed=81000+index,anchor=[X*16,y*16],dayTime=name!='surface-night',
                                  life=100,frames=frames,box=box,rows=[]))
            for tick in range(frames):
                if name=='offscreen'and tick==100:s.setf('player','position','vec2',(100*16,100*16))
                snapshot(s,f'{p}.{tick}.player',player_reg,PLAYER)
                s.callstatic('Terraria.NPC','UpdateProtectedSpawnSlots')
                s.callm('npc','maininst','UpdateWorld_NPCs',[])
        host=make_host(run);add_instrumentation(run,host)
        binary,log=native_process(host,run,s.end())
        flat={k:v['ret']if isinstance(v,dict)and'ret'in v else v for k,v in s.decode(binary)}
        ticks=parse_log(log);cursor=0
        for index,c in enumerate(scenarios):
            p=str(index);assert flat[p+'.spawn']==0,flat[p+'.spawn']
            c['tiles']=cells(flat,p+'.tiles',c['box'])
            c['initialPlayer']=object_at(flat,p+'.player',PLAYER)
            for tick in range(c['frames']):
                records=ticks[cursor];cursor+=1
                c['rows'].append(dict(tick=tick+1,player=object_at(flat,f'{p}.{tick}.player',PLAYER),updates=records))
        report=dict(version='1.4.5.8',width=4200,height=1200,worldSurface=flat['surface'],rockLayer=flat['rock'],
                    frameCount=flat['frameCount'],slimeCanContainItems=flat['slimeCanContainItems'],
                    tileSolid=flat['tileSolid'],tileSolidTop=flat['tileSolidTop'],platforms=flat['platforms'],scenarios=scenarios)
        exclusive(run/'native.json',json.dumps(report,separators=(',',':')).encode())
        print('PASS capture',len(scenarios),'declared scenarios',len(ticks),'NPC phases, frameCount',flat['frameCount'],flush=True)

if __name__=='__main__':capture()
