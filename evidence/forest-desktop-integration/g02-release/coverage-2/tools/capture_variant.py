"""Search driver (coverage-2): one capture of a parametrised timeline scenario, exactly as timeline.py's
__main__ does it (--audio, real client), then a birth summary.
usage (repo root): capture_variant.py cavern X Y TICKS"""
import json, sys, os
from pathlib import Path
CAP = Path('~/Lean4Terria/.lake/original-player-death-client')
sys.dont_write_bytecode = True
sys.path.insert(0, str(CAP))
os.chdir(CAP)
import timeline as T

kind = sys.argv[1]
if kind == 'cavern':
    x, y, ticks = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    sc = T.g02_cavern('g02s_cavern_%d_%d' % (x, y), (x, y), ticks)
else:
    raise SystemExit('unknown kind')
sc["bestiaryPlaceholder"] = True
sc["declaredBestiaryReferenceEqual"] = False
sc["declaredMouseOversClearBeforeUpdate"] = True
sc["name"] += "-real-client-audio-on"
sc["nativeClient"] = {"dedServ": False, "gameMenu": False, "netMode": 0, "audioSupported": True, "maxDustToDraw": 6000, "soundVolume": 1, "ambientVolume": 1, "isSelectedApplication": True, "dustStage": True, "drawDustExecuted": False, "sourceImage": "Terraria.exe", "runtimeIdentity": "TerrariaServer", "captureCameraProjection": True, "sdlDummyNonGpuWindow": True}
base = sc["name"].split('-')[0]
with T.private_run("run-" + base) as run:
    print("capturing", run, flush=True)
    T.exclusive(run / "scenario.json", json.dumps(sc, indent=1).encode())
    T.capture(run, sc)
d = json.loads((run / 'native.json').read_text())
prev = set()
births = []
for r in d['rows']:
    now = {(i, s['netID']) for i, s in enumerate(r['slots']) if s['active']}
    for b in sorted(now - prev):
        births.append((r['tick'], b[1]))
    prev = now
print('RUN', run, 'BIRTHS', births, flush=True)
