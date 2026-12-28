import argparse
import json
from pathlib import Path
from mining_ref import call, native_stream, run_host

SNAP = [("player", n, k) for n,k in [
    ("tileRangeX","i32"),("tileRangeY","i32"),("itemAnimation","i32"),("itemTime","i32"),
    ("toolTime","i32"),("channel","bool"),("controlUseItem","bool"),("releaseUseItem","bool"),
    ("pickSpeed","f32"),("position","vec2")
]]

def setup(s, target=(1002,282),pos=(16002,4470)):
    s.fill(985,270,1015,295)
    s.tile(dict(x=target[0],y=target[1],type=1))
    for k,t,v in [("position","vec2",pos),("controlUseItem","bool",True),("releaseUseItem","bool",True),
                  ("active","bool",True),("IsAllowedToHoldItems","bool",True),
                  ("tileTargetX","i32",target[0]),("tileTargetY","i32",target[1])]:
        s.setf("player",k,t,v)
    call(s,58,3509)
    call(s,60,tag="stats",fmt="<5i")

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("work",type=Path)
    cli.add_argument("osx")
    cli.add_argument("--no-frames",action="store_true")
    a=cli.parse_args()
    s=native_stream()
    s.setf("Main","screenWidth","i32",800)
    s.setf("Main","screenHeight","i32",600)
    s.setf("Main","screenPosition","vec2",[15600,4200])
    s.setf("Main","mouseX","i32",438)
    s.setf("Main","mouseY","i32",320)
    call(s,61,800,600)
    setup(s)
    s.defsnap(SNAP)
    s.snap("initial")
    positions=((16000,4480),(16012,4470),(16011.999,4470),(16012.001,4470),(16002,4470),(16021.5,4484.25))
    checks=[]
    for pos in positions:
        s.setf("player","position","vec2",pos)
        for x in range(994,1009):
            for y in range(273,288):
                s.setf("player","tileTargetX","i32",x)
                s.setf("player","tileTargetY","i32",y)
                call(s,59,tag="reach",fmt="<?")
                checks.append([list(pos),x,y])
    print(f"Sampling {len(checks)} reach positions")
    s.setf("player","position","vec2",[16002,4470])
    s.setf("player","tileTargetX","i32",1002)
    s.setf("player","tileTargetY","i32",282)
    if not a.no_frames:
        for i in range(52):
            s.call0("ItemCheck")
            s.snap(f"frame{i}")
            call(s,54,1002,282,tag="cache",fmt="<i")
    raw,log,ok=run_host(str(a.work/"host"),a.osx,str(a.work),"itemcheck" if not a.no_frames else "reach",s.end(),check=False)
    if not ok:
        raise SystemExit(log[-3200:])
    d=s.decode(raw)
    stats,initial=d[0][1],d[1][1]
    answers=d[2:2+len(checks)]
    for check, answer in zip(checks, answers):
        check.append(answer[1])
    ds=d[2+len(checks):]
    frames=[dict(ds[i][1],damage=ds[i+1][1]) for i in range(0,len(ds),2)]
    print("stats",stats,"initial",initial)
    print("damage changes",[(i,z["damage"],z["itemTime"],z["itemAnimation"],z["toolTime"]) for i,z in enumerate(frames) if i==0 or frames[i-1]["damage"]!=z["damage"]])
    (a.work/("reach-reference.json" if a.no_frames else "itemcheck-reference.json")).write_text(
        json.dumps(dict(stats=stats,initial=initial,reach=checks,frames=frames),separators=(",",":"))+"\n")

if __name__ == "__main__":
    main()
