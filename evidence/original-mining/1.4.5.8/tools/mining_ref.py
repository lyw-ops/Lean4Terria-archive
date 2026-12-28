import argparse
import json
import struct
from pathlib import Path
from hostio import Stream, run_host

TABLES = {"Terraria.Main": ("tileNoFail", "tileDungeon", "tileRope", "tileMoss"),
          "Terraria.ID.TileID+Sets": ("Clouds", "tileMossBrick", "IsATreeTrunk", "PreventsTileRemovalIfOnTopOfIt")}

def native_stream():
    stream = Stream()
    stream.setf("Main", "dedServ", "bool", True)
    stream.new_main()
    stream.callstatic("Terraria.Lang", "InitializeLegacyLocalization")
    stream.callmain("Initialize")
    stream.setf("Main", "maxTilesX", "i32", 4200)
    stream.setf("Main", "maxTilesY", "i32", 1200)
    stream.setf("Main", "worldSurface", "f64", 323)
    stream.setf("Main", "netMode", "i32", 0)
    stream.new_player()
    stream.register(0)
    return stream

def call(s, op, *params, tag=None, fmt=None):
    s.b += bytes([op]) + struct.pack("<" + "i" * len(params), *params)
    if tag is not None:
        s.plan.append((tag, fmt))

def tables(s):
    for type_name, names in TABLES.items():
        for name in names:
            s.dump_arr(name, type_name, name, "bool")

def smoke(s):
    tables(s)
    s.fill(995,275,1005,285)
    s.tile(dict(x=1000,y=280,type=1))
    call(s, 52, 1000,280,35, tag="stone_raw", fmt="<i")
    call(s, 56, 1000,280, tag="can_kill", fmt="<?")
    call(s, 53, 1000,280,35,-1)
    call(s, 54, 1000,280, tag="cache", fmt="<i")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("work", type=Path)
    parser.add_argument("osx")
    args=parser.parse_args()
    s = native_stream()
    smoke(s)
    raw, log, ok=run_host(str(args.work/"host"), args.osx, str(args.work), "smoke", s.end())
    decoded=dict(s.decode(raw))
    tables_out={k:v[:-1] for k,v in decoded.items() if isinstance(v,list)}
    print({k:len(v) for k,v in tables_out.items()}, {k:v for k,v in decoded.items() if not isinstance(v,list)})
    (args.work/"mining-tables.json").write_text(json.dumps(tables_out,separators=(",",":")))

if __name__ == "__main__":
    main()
