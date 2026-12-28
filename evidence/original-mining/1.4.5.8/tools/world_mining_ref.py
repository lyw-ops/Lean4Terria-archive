"""Native Spawn, dry walking, and local ItemCheck on one loaded 1.4.5.8 world."""
import argparse
import hashlib
import json
from pathlib import Path

from mining_ref import call, native_stream, run_host
from replay_ref import block

FIELDS = [("player",n,k) for n,k in [
    ("position","vec2"),("velocity","vec2"),("direction","i32"),("jump","i32"),
    ("itemAnimation","i32"),("itemTime","i32"),("toolTime","i32"),("wet","bool"),
]]

def stream(world):
    s = native_stream()
    s.set_world(str(world.resolve()))
    s.callstatic("Terraria.WorldGen","serverLoadWorldCallBack")
    s.setf("Main","netMode","i32",0)
    s.setf("Main","screenWidth","i32",800)
    s.setf("Main","screenHeight","i32",600)
    s.setf("Main","screenPosition","vec2",[33290,4630])
    call(s,61,800,600)
    s.new_player()
    s.register(1)
    s.setf("player","active","bool",True)
    s.spawn(1)
    s.defsnap(FIELDS)
    s.snap("spawn")
    call(s,57,tag="items",fmt="items")

    ops=[]
    def walk(count):
        s.register(1)
        s.setf("player","controlRight","bool",True)
        s.setf("player","controlUseItem","bool",False)
        for _ in range(count):
            s.calli("Update",1)
            s.snap("walk")
            ops.append(dict(method="walk"))

    def mine(x,y,held,count):
        s.register(0)
        s.setf("player","controlRight","bool",False)
        s.setf("player","controlUseItem","bool",held)
        s.setf("player","tileTargetX","i32",x)
        s.setf("player","tileTargetY","i32",y)
        s.setf("Main","mouseX","i32",x*16+8-33290)
        s.setf("Main","mouseY","i32",y*16+8-4630)
        for _ in range(count):
            s.call0("ItemCheck")
            s.snap("mine")
            s.dump_tiles("cell",x,y,x,y)
            call(s,54,x,y,tag="damage",fmt="<i")
            call(s,57,tag="items",fmt="items")
            ops.append(dict(method="mine",target=[x,y],held=held))

    walk(56)
    call(s,58,3509)
    s.setf("player","IsAllowedToHoldItems","bool",True)
    s.setf("player","releaseUseItem","bool",True)
    mine(2108,304,True,34)
    mine(2106,305,False,10)
    mine(2106,305,True,31)
    walk(45)
    return s,ops

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("work",type=Path)
    cli.add_argument("osx")
    cli.add_argument("world",type=Path)
    a=cli.parse_args()
    source_hash=hashlib.sha256(a.world.read_bytes()).hexdigest()
    s,ops=stream(a.world)
    raw,_,_=run_host(str(a.work/"host"),a.osx,str(a.work),"world_mining",s.end())
    assert source_hash==hashlib.sha256(a.world.read_bytes()).hexdigest()
    refs=iter(s.decode(raw))
    tag,spawn=next(refs)
    assert tag=="spawn"
    tag,initial_items=next(refs)
    assert tag=="items"
    for op in ops:
        tag,after=next(refs)
        assert tag==op["method"]
        op["after"]=after
        if tag=="mine":
            op["cell"]=block(next(refs)[1])
            op["damage"]=next(refs)[1]
            items=next(refs)[1]
            op["drops"]=[list(item) for old,item in zip(initial_items,items) if old != item and item[0] > 0]
            initial_items=items
    assert next(refs,None) is None
    (a.work/"world-mining-reference.json").write_text(
        json.dumps(dict(world_sha256=source_hash,spawn=spawn,frames=ops),separators=(",",":"))+"\n")
    print(f"{len(ops)} frames from the fully loaded world")
    print("drops",[(i,o["target"],o["drops"]) for i,o in enumerate(ops) if o.get("drops")])
    print("spawn",spawn["position"],"end",ops[-1]["after"]["position"])

if __name__ == "__main__":
    main()
