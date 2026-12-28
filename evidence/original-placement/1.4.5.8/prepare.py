"""Normalize local Player.Update traces, ignoring cosmetic frame coordinates."""
import json,sys


def shape(c):
    return (5 if c["half"] else c["slope"]) if c["active"] else 0


def tile(k,c):
    x,y=map(int,k.split(","))
    return dict(x=x,y=y,tile=c["type"] if c["active"] else None,shape=shape(c),wall=c["wall"])


def bits(p,name):
    return [int(bit,16) for bit in p[name+"_bits"]]


def prepare(c):
    frames = c["ticks"]
    copper = c.get("copper", False)
    # Successful swap traces include the generated drop on the swap frame.
    # Pickup after that frame has its own native fixtures.
    if copper:
        start_id = c["initialItem"]
        for i, t in enumerate(frames):
            x,y=t["target"]
            if t["tiles"][f"{x},{y}"]["type"] != start_id:
                frames = frames[:i+1]
                break
    return dict(
        name=c["name"], initial=c["slot0_before"], copper=copper,
        terrain=[tile(k,v) for k,v in c["tiles_before"].items()],
        frames=[
            dict(x=t["target"][0], y=t["target"][1], held=t["use"],
                 slot=t["slot0"], drops=[d["type"] if isinstance(d,dict) else d[1] for d in t["world_items"]], position=bits(t["player"],"position"),
                 velocity=bits(t["player"],"velocity"),
                 timing={name:t["player"][name] for name in ("itemAnimation","itemTime","itemAnimationMax","itemTimeMax")},
                 terrain=[tile(k,v) for k,v in t["tiles"].items()])
            for t in frames]
    )


cases = [case for path in sys.argv[1:] for case in json.load(open(path))]
print(json.dumps([prepare(c) for c in cases],separators=(",",":")))
