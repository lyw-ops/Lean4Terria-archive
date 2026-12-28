"""Create a native-saved flat door corridor, then reload and open it normally."""
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import safeio
from base_probe import load_world,make_host,add_instrumentation,parse_log
from capture import mark,events,geometries,setnpc,SMALL,X,Y
from meleelib import spawn_npc

door=Path(__file__).resolve().parent
production=door/'production';production.mkdir(exist_ok=True)
safeio.ROOT=production
from safeio import private_run,exclusive,native_process,regular,sha

source=door.parents[1]/'forest-desktop-integration/mechanic-hurt/session-3246-566-j2c9tr2s/dungeon.wld'
source_hash=sha(source)
destination=production/'Seed42-Dungeon-Flat-Door.wld'
if destination.exists():
    import uuid
    destination=production/f'Seed42-Dungeon-Flat-Door-{uuid.uuid4().hex[:8]}.wld'
with private_run('save') as(run,_):
    print('saving',run,flush=True)
    world=run/'Seed42-Dungeon-Flat-Door.wld';exclusive(world,regular(source).read_bytes())
    s=load_world(world)
    # This is input terrain only. No actor AI timer or open-door tile is set.
    box=(X-64,Y-12,X+64,Y+4);s.fill(*box)
    for x in range(X-64,X+65):
        for y in [Y,Y+1,Y-5]:s.tile(dict(x=x,y=y,type=44))
    for side in [X-64,X+64]:
        for y in range(Y-5,Y+2):s.tile(dict(x=side,y=y,type=44))
    s.tile(dict(x=X,y=Y-4,type=44))
    for row in range(3):s.tile(dict(x=X,y=Y-3+row,type=10,frameX=0,frameY=row*18))
    for x in range(box[0],box[2]+1):
        for y in range(box[1],box[3]+1):
            s.callm2('wall','static','PlaceWall',[('i32',x),('i32',y),('i32',9),('bool',True)],static_type='Terraria.WorldGen')
    s.callm2('save','static','SaveWorld',[('bool',False),('bool',False),('bool',False)],static_type='Terraria.IO.WorldFile')
    host=make_host(run)
    raw,log=native_process(host,run,s.end())
    s.decode(raw)
    assert sha(source)==source_hash
    exclusive(destination,regular(world).read_bytes())
    print('saved native world',destination,'sha256',sha(destination),flush=True)

with private_run('verify') as(run,_):
    print('reloading',run,flush=True)
    world=run/'Seed42-Dungeon-Flat-Door.wld';exclusive(world,regular(destination).read_bytes())
    s=load_world(world)
    for slot in range(200):setnpc(s,slot,'active','bool',False)
    s.setf('player','position','vec2',((X+10)*16-2,Y*16-42))
    # Match --scripted-door 3299,600: avoid the one-pixel overlap of 3300.
    spawn_npc(s,'bones',(X-2)*16+8,Y*16,31)
    s.seed(54321)
    s.dump2('before',*SMALL)
    for tick in range(180):
        mark(s,tick)
        s.callstatic('Terraria.NPC','UpdateProtectedSpawnSlots')
        s.callm('npc','maininst','UpdateWorld_NPCs',[])
    s.dump2('after',*SMALL)
    host=make_host(run);add_instrumentation(run,host)
    raw,log=native_process(host,run,s.end())
    flat={k:v['ret']if isinstance(v,dict)and'ret'in v else v for k,v in s.decode(raw)}
    ticks=parse_log(log);ev=events(log)
    opening=[tick+1 for tick,e in ev.items()if any(v==[-460011,1]for v in e)]
    after=geometries(flat,'after',SMALL)
    opened=[t for t in after if t[10]and t[2]==11]
    assert len(opened)==6,(opening,opened)
    assert opening and opening[0]<=90,opening
    report=dict(world=str(destination),worldSha256=sha(destination),source=str(source),sourceSha256=source_hash,
                playerTile=[X+10,Y],playerPosition=[(X+10)*16-2,Y*16-42],scriptedDoor=[X-1,Y],doorTile=[X,Y-3],
                npcNetId=31,npcAnchor=[(X-2)*16+8,Y*16],frames=180,openingTicks=opening,
                initialTiles=geometries(flat,'before',SMALL),finalTiles=after,
                rows=[dict(tick=i+1,npcs=t,events=ev[i])for i,t in enumerate(ticks)])
    exclusive(run/'native.json',json.dumps(report,separators=(',',':')).encode())
    fixture=production/('fixture.json'if not (production/'fixture.json').exists()else destination.stem+'.json')
    exclusive(fixture,json.dumps({k:v for k,v in report.items()if k not in['rows','initialTiles','finalTiles']},indent=2).encode())
    assert sha(source)==source_hash
    print('PASS native saved-world reload: 31 opens door at',opening,'; six type11 cells; player tile',X+10,Y,'anchor',(X-2)*16+8,Y*16,flush=True)
