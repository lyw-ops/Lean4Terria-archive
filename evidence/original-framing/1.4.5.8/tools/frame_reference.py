"""Read sprite atlas coordinates from the local Terraria 1.4.5.8 runtime."""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import struct

from mining_ref import call, native_stream, run_host

# Neighbors in the order used by TileFrameCosmetic.
OFFSETS = ((0,-1), (0,1), (-1,0), (1,0), (-1,1), (1,1), (-1,-1), (1,-1))
RECT=(2040,265,2165,340)

def world_patch(work, osx, after_mining=False):
    world=work/"seed42_small.wld"
    digest=hashlib.sha256(world.read_bytes()).hexdigest()
    s=native_stream()
    s.set_world(str(world.resolve()))
    s.callstatic("Terraria.WorldGen","serverLoadWorldCallBack")
    if after_mining:
        s.setf("Main","netMode","i32",0)
        for x,y,times in [(2108,304,3),(2106,305,2)]:
            for _ in range(times):
                call(s,53,x,y,35,-1)
    left,top,right,bottom=RECT
    frame_region=range(left-2,right+3),range(top-2,bottom+3)
    for x in frame_region[0]:
        for y in frame_region[1]:
            variant=(x*17+y*31)%3
            call(s,64,x,y,variant)
            call(s,62,x,y)
            call(s,65,x,y)
    for x in range(left,right+1):
        for y in range(top,bottom+1):
            call(s,63,x,y,tag="frames",fmt="<4i")
    s.dump_tiles("tiles",*RECT)
    raw,_,_=run_host(str(work/"host"),osx,str(work),"world_frames_after" if after_mining else "world_frames",s.end())
    assert digest==hashlib.sha256(world.read_bytes()).hexdigest()
    result=s.decode(raw)
    cells=[]
    for f,tile in zip(result[:-1],struct.iter_unpack("<HBBBBhhH",result[-1][1]),strict=True):
        tid,flags,slope,amount,liquid,fx,fy,wall=tile
        cell=[tid if flags&1 else -1,slope if not flags&2 else 5,wall,*f[1]]
        cells.append(cell)
    # Match the world id straight from the .wld header. The replay validates its whole hash.
    import sys
    sys.path.insert(0,str(work.parent.parent/"original-movement/1.4.5.8/full-world-probe/tools"))
    import wld_probe
    r=wld_probe.R(world.read_bytes())
    h=wld_probe.parse_file_header(r)
    r.p=h["section_offsets_raw"][0]
    header=wld_probe.parse_header(r, h) if hasattr(wld_probe,"parse_header") else None
    if header is None:
        r.str(); r.str(); r.u64(); r.raw(16); world_id=r.u32()
    else:
        world_id=header["world_id"]
    (work/("seed42-frames-after.json" if after_mining else "seed42-frames.json")).write_text(json.dumps(dict(worldId=world_id, left=left, top=top,
        width=right-left+1, height=bottom-top+1,cells=cells), separators=(",",":"))+"\n")
    print(f"Captured {len(cells)} runtime foreground/wall pairs in seed 42 ({digest})")

def flat_matrix(work, osx, mode):
    # Flat local atlases at a fixed point. The deterministic inputs are the
    # explicit frame variation and the tiles of the complete neighborhood.
    out={}
    for center in [0,1,2,38,40,53,59,161]:
        s=native_stream()
        x,y=1000,300
        s.fill(x-4,y-4,x+4,y+4)
        s.tile(dict(x=x,y=y,type=center))
        # Same-material cases for the other ordinary non-frame-important terrain.
        palette=(None,0,1,2) if center <=2 and mode=="mixed" else (None,center)
        cases=0
        for ids in itertools.product(palette,repeat=len(OFFSETS)):
            s.tile(dict(x=x,y=y,type=center,frameX=-1,frameY=-1))

            for (dx,dy),type_ in zip(OFFSETS,ids):
                s.tile(dict(x=x+dx,y=y+dy,type=0 if type_ is None else type_,active=type_ is not None))
            for variant in range(3):
                call(s,64,x,y,variant)
                call(s,62,x,y)
                call(s,63,x,y,tag="frame",fmt="<4i")
            cases += 1
        raw,_,_=run_host(str(work/"host"),osx,str(work),f"matrix_{center}",s.end())
        assert len(raw)==cases*3*16
        fs=[list(p[:2]) for p in struct.iter_unpack("<4i",raw)]
        out[str(center)]={"palette":palette,"frames":fs}
        print(center,cases*3,flush=True)
    (work/f"frames-{mode}.json").write_text(json.dumps(out,separators=(",",":"))+"\n")

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("work",type=Path)
    cli.add_argument("osx")
    cli.add_argument("scope",choices=["world","world-after","same","mixed"])
    a=cli.parse_args()
    if a.scope in ("world","world-after"):
        world_patch(a.work,a.osx,a.scope=="world-after")
    else:
        flat_matrix(a.work,a.osx,a.scope)

if __name__=="__main__":
    main()
