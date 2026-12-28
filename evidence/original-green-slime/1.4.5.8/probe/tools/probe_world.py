import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hostio import *
host, osx, work, world = sys.argv[1:5]
F = [("player","position","vec2"),("player","velocity","vec2"),("player","direction","i32"),("player","fallStart","i32"),("player","wet","bool"),("player","statLife","i32"),("player","active","bool"),("player","dead","bool"),
     ("Main","maxTilesX","i32"),("Main","maxTilesY","i32"),("Main","spawnTileX","i32"),("Main","spawnTileY","i32"),("Main","worldSurface","f64"),("Main","rockLayer","f64"),
     ("Main","leftWorld","f32"),("Main","rightWorld","f32"),("Main","topWorld","f32"),("Main","bottomWorld","f32"),("Main","netMode","i32"),("Main","myPlayer","i32"),("Main","gameMenu","bool")]
s = Stream(); s.info(); s.setf("Main","dedServ","bool",True); s.new_main(); s.callstatic("Terraria.Lang","InitializeLegacyLocalization"); s.callmain("Initialize")
s.new_player(); s.defsnap(F); s.snap("beforeLoad")
s.set_world(os.path.abspath(world)); s.callstatic("Terraria.WorldGen","serverLoadWorldCallBack"); s.snap("afterLoad")
s.setf("Main","netMode","i32",0)
s.new_player(); s.register(1); s.setf("player","active","bool",True); s.snap("newPlayer")
s.spawn(1); s.snap("afterSpawn")
for i in range(6): s.calli("Update", 1); s.snap("U%d"%i)
data, log, ok = run_host(host, osx, work, "probe_world", s.end(), check=False)
print("ok", ok); print("\n".join(l for l in log.splitlines() if ("at Terraria" in l or "Exception" in l) and "ERROR" not in l)[:2500]); print(log[-600:] if ok else "")
if ok:
    for tag, v in s.decode(data):
        if isinstance(v, dict): print(tag, " ".join("%s=%s"%(k,(round(x,4) if isinstance(x,float) else [round(y,3) for y in x] if isinstance(x,list) else x)) for k,x in v.items() if not k.endswith("_bits")))
