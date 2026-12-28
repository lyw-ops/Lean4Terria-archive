import json
import struct
import sys
from pathlib import Path

work=Path(sys.argv[1])
item=json.loads((work/"itemcheck-reference.json").read_text())
world=json.loads((work/"world-mining-reference.json").read_text())

def body_bits(position):
    return [struct.unpack("<I", struct.pack("<f", coord))[0] for coord in position]

def snapshot(z):
    return dict(position=[int(q,16) for q in z["position_bits"]],
                velocity=[int(q,16) for q in z.get("velocity_bits",["0x0","0x0"])],
                itemTime=z["itemTime"], itemAnimation=z["itemAnimation"], toolTime=z["toolTime"])

reach=[dict(position=body_bits(pos),x=x,y=y,reachable=answer) for pos,x,y,answer in item["reach"]]
frames=[]
for event in world["frames"]:
    frames.append(dict(method=event["method"], after=snapshot(event["after"]), target=event.get("target"),
                       held=event.get("held",False), cell=event.get("cell"), damage=event.get("damage",0),
                       drops=event.get("drops",[])))
json.dump(dict(reach=reach, itemFrames=[dict(snapshot(z),damage=z["damage"]) for z in item["frames"]],
               start=snapshot(world["spawn"]), frames=frames), sys.stdout, separators=(",",":"))
