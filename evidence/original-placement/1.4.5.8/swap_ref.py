"""Capture how a starter Copper Pickaxe drives held-block replacement."""
import json,sys
from pathlib import Path
from placelib import PStream,boot,client_init,new_miner,run_host,HOST,OSX,cells2,collect_rng,draws_between

lab, world = (Path(arg).resolve() for arg in sys.argv[1:])
cases = [
    ("stone_to_dirt",2,1,0,True),
    ("dirt_to_stone",3,0,0,True),
    ("stone_slope_to_dirt",2,1,2,True),
    ("grass_to_stone",3,2,0,True),
    ("grass_to_dirt",2,2,0,True),
    ("stone_to_dirt_without_pick",2,1,0,False),
    ("hardstone_too_hard",2,25,0,True),
    ("same_stone",3,1,0,True),
    ("one_dirt_replaces_stone",2,1,0,True),
]
result = []
x,y=2105,303
patch=(x-1,y-1,x+1,y+1)
for name, item, tile, slope, pick in cases:
    s=PStream();boot(s,world);client_init(s);new_miner(s)
    s.setf("player","isControlledByFilm","bool",True)
    stack = 1 if name.startswith("one_") else 5
    s.setinv(0,item,stack)
    if pick: s.setinv(1,3509,1)
    s.tile(dict(x=x,y=y,type=tile,slope=slope,active=True))
    s.clear_items()
    s.dump2("terrain",*patch)
    s.swap("UpdatePlayers");s.rng_state("rng0")
    for tick in range(52):
        s.swap("UpdatePlayers")
        s.setf("player","controlUseItem","bool",tick<46)
        s.setf("Main","screenPosition","vec2",(0.0,0.0))
        s.setf("Main","mouseX","i32",x*16+8);s.setf("Main","mouseY","i32",y*16+8)
        s.calli("Update",1)
        s.defsnap([("player",key,k) for key,k in (
            ("position","vec2"),("velocity","vec2"),("itemAnimation","i32"),("itemAnimationMax","i32"),
            ("itemTime","i32"),("itemTimeMax","i32"))])
        s.snap("player")
        s.dumpinv("inventory")
        s.dump2("tiles",*patch)
        s.items("drops")
        s.rng_state("rng")
        s.swap("UpdateItems")
        s.callm("ui","maininst","UpdateWorld_Items",[])
    command = s.end()
    command_path = lab / ("swap-" + name + ".cmd.bin")
    response_path = lab / ("swap-" + name + ".res.bin")
    if command_path.is_file() and command_path.read_bytes() == command and response_path.stat().st_size:
        raw = response_path.read_bytes()
    else:
        raw,log,ok=run_host(HOST,OSX,str(lab),"swap-"+name,command,check=False)
        if not ok: sys.exit(log[-6000:])
    decoded=s.decode(raw)
    draws=collect_rng(decoded)
    rbefore, cursor = draws[0],0
    frames=[]
    for label,v in decoded:
        if label=="terrain": initial=cells2(v,*patch)
        elif label=="player": current=dict(player=v)
        elif label=="inventory": current["slot0"]=list(v[0])
        elif label=="tiles": current["tiles"]=cells2(v,*patch)
        elif label=="drops":
            event=dict(use=len(frames)<46,target=[x,y],**current,world_items=v)
            after = draws[len(frames)+1]
            event["rng"],cursor=draws_between(cursor,rbefore,after);rbefore=after
            frames.append(event)
    result.append(dict(name=name,initialItem=tile,copper=pick,slot0_before=[item,stack],
                       tiles_before=initial,ticks=frames))
    previous = None
    for i,f in enumerate(frames,1):
        placed=f["tiles"][(x,y)]
        state=f["slot0"], placed["type"],placed["slope"], f["world_items"]
        if state != previous or i in (1,16,31,46):
            p=f["player"]
            print(name,i,state,p["itemAnimation"],p["itemTime"],p["itemAnimationMax"],p["itemTimeMax"],f["rng"],file=sys.stderr)
        previous=state
for case in result:
    case["tiles_before"] = {"%d,%d" % k: t for k,t in case["tiles_before"].items()}
    for frame in case["ticks"]:
        frame["tiles"] = {"%d,%d" % k: t for k,t in frame["tiles"].items()}
print(json.dumps(result,separators=(",",":")))
