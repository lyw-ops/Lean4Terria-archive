"""Run original Player.UpdateSceneMetrics/UpdateBiomes at the snow and graveyard thresholds."""
from pathlib import Path
import json
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent/"probe"))
from findrecipes import build
from capture_prefixes import run

snow = [(x,y,147) for x in range(2050,2080) for y in range(260,310)]
graves = [(2060+i,298,85) for i in range(30)]
sunflowers = [(2060+i,297,27) for i in range(6)]
cases = dict(snow_below=snow[:-1], snow_at=snow, graves_below=graves[:27], graves_at=graves[:28],
             graves_sunflowers_below=graves[:29]+sunflowers[:4], graves_sunflowers_at=graves+sunflowers[:4])
out = []
for name, tiles in cases.items():
    s = build(dict(name=name))
    for x,y,id in tiles:
        s.tile(dict(x=x,y=y,type=id,active=True))
    s.callm2("scene", "player", "UpdateSceneMetrics", [])
    s.callm2("biomes", "player", "UpdateBiomes", [])
    for field in ("ZoneSnow","ZoneGraveyard"):
        s.callm2(field+"_after","player","get_"+field,[],ret="bool")
    state = run("root_recipe_biome_"+name, s)
    snow_on, grave_on = state["ZoneSnow_after"], state["ZoneGraveyard_after"]
    print(name, "snow", snow_on, "graveyard", grave_on, flush=True)
    out.append(dict(caseName=name,tiles=tiles,zoneSnow=snow_on,zoneGraveyard=grave_on,position=state["position"]))
(here / "biomes.native.json").write_text(json.dumps(out,separators=(",",":"))+"\n")
