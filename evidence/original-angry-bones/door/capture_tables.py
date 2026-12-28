"""Read the actual tile-cut and drip metadata used by WorldGen.OpenDoor."""
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture_opening import CStream,make_host
from safeio import private_run,native_process,exclusive

with private_run('tables') as (run,_):
    s=CStream();s.info()
    s.dump_arr('drips','Terraria.ID.TileID+Sets','IsADripTile','bool')
    host=make_host(run)
    binary,_=native_process(host,run,s.end())
    result={k:v for k,v in s.decode(binary)}
    exclusive(run/'native.json',json.dumps(result,indent=2).encode())
    print(run)
    print(result)
