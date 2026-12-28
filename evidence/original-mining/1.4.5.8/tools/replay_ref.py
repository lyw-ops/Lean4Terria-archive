"""Generate reference responses from stock 1.4.5.8 methods in a scratch host."""
import argparse
import hashlib
import json
import struct
from pathlib import Path
from mining_ref import call, native_stream, run_host

def ground_cases():
    for tile in (0,1,2,6,7,8,9,22,23,25,37,38,53,56,57,58,59,60,70,109,147,
                 161,166,167,168,169,179,199,204,477,492,512,633,661,662):
        yield dict(name=f"copper_{tile}", x=2102, y=310, tile=tile, ceiling=None, ops=[35]*4)
    for tile, power in ((22,54),(22,55),(204,54),(204,55),(25,64),(25,65),
                        (56,54),(56,55),(58,64),(58,65),(37,49),(37,50)):
        yield dict(name=f"power_{tile}_{power}", x=2102, y=580, tile=tile, ceiling=None, ops=[power]*4)
    for top,fx,fy in ((5,0,0),(5,66,0),(5,88,66),(5,22,198),(80,0,0),
                      (80,54,0),(323,66,0),(323,0,0),(26,0,0),(77,0,0)):
        for tile in (0,2,1):
            yield dict(name=f"support_{tile}_{top}_{fx}_{fy}", x=2102, y=310, tile=tile,
                       ceiling=dict(type=top,frameX=fx,frameY=fy), ops=[35]*3)
    for ttl in (0, 11,12,13,20,36,45,47,48,59,60,61,115):
        yield dict(name=f"cache_decay_{ttl}", x=2102, y=310, tile=1, ceiling=None,
                   ops=[35]+[0]*ttl+[35,35,35])
    yield dict(name="hellstone_lava", x=1000, y=1001, tile=58, ceiling=None, ops=[65]*4)

def block(data):
    tid,flags,slope,liquid,kind,fx,fy,wall=struct.unpack("<HBBBBhhH",data)
    return dict(tile=tid if flags&1 else None, liquid=liquid, kind=kind if liquid else 0)

def raw_commands(s):
    raw_inputs=[]
    for x,y in ((1000,323),(2102,323),(3200,324),(2102,1000)):
        s.fill(x-2,y-2,x+2,y+2)
        for tile in range(754):
            if tile in (128,269,334):
                continue
            for fy in ((0,18,36,72,90) if tile == 137 else (0,)):
                s.tile(dict(x=x,y=y,type=tile,frameY=fy))
                for power in (0, 1, 35, 49, 50, 54, 55, 64, 65, 99, 100, 109, 110, 149, 150, 199, 200, 209, 210, 225):
                    raw_inputs.append([x,y,tile,fy,power])
                    call(s,52,x,y,power,tag="damage",fmt="<i")
    return raw_inputs

def hit_commands(s,cases):
    call(s,57,tag="items",fmt="items")
    for c in cases:
        x,y=c["x"],c["y"]
        s.new_player(); s.register(0)
        s.fill(x-4,y-4,x+4,y+4)
        for dx in (-2,-1,0,1,2):
            s.tile(dict(x=x+dx,y=y+1,type=1))
        if c["ceiling"]:
            s.tile(dict(x=x,y=y-1,**c["ceiling"]))
        s.tile(dict(x=x,y=y,type=c["tile"]))
        call(s,56,x,y,tag="permitted",fmt="<?")
        for op in c["ops"]:
            if op == 0: call(s,55)
            else: call(s,53,x,y,op,-1)
            s.dump_tiles("block",x,y,x,y)
            call(s,54,x,y,tag="damage",fmt="<i")
            if op != 0: call(s,57,tag="items",fmt="items")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("work", type=Path)
    parser.add_argument("osx")
    args=parser.parse_args()
    s=native_stream()
    raw_inputs=raw_commands(s)
    cases=list(ground_cases())
    hit_commands(s,cases)
    wire=s.end()
    raw, _, _=run_host(str(args.work/"host"),args.osx,str(args.work),"reference",wire)
    native=iter(s.decode(raw))
    for row in raw_inputs:
        row.append(next(native)[1])
    previous=next(native)[1]
    for c in cases:
        c["permitted"]=next(native)[1]
        c["results"]=[]
        for op in c["ops"]:
            b=block(next(native)[1])
            b["damage"]=next(native)[1]
            b["drops"]=[]
            if op != 0:
                items=next(native)[1]
                b["drops"]=[list(item) for old,item in zip(previous,items) if old != item and item[0] > 0]
                previous=items
            c["results"].append(b)
    assert next(native,None) is None
    path=args.work/"native-reference.json"
    path.write_text(json.dumps(dict(assembly_sha256=hashlib.sha256(
        (args.work/"host/Probe.app/Contents/Resources/TerrariaServer.exe").read_bytes()).hexdigest(),
        raw=raw_inputs,cases=cases),separators=(",",":"))+"\n")
    print(f"{len(raw_inputs)} raw damage checks and {sum(len(c['ops']) for c in cases)} states across {len(cases)} traces")
    for c in cases[:44]:
        info=[(b['tile'],b['damage'],b['drops']) for b in c['results']]
        print(c["name"],info)

if __name__ == "__main__":
    main()
