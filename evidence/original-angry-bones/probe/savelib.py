"""Vanilla 1.4.5.8 .wld save/reload fixtures (host = private copy of TerrariaServer's Mono launcher + game assemblies, read-only)."""
import os, struct, hashlib, shutil
from placelib import *
from hostio import KIND
HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "source", "seed42_small.wld")       # read-only copy of .lake/original-world/1.4.5.8-seed42/seed42_small.wld
WORK = os.path.join(HERE, "work")
REGION = (2090, 295, 2115, 315)

class SStream(PStream):
    def gets(self, tag, aqtype, field, kind):
        self.b += bytes([64]) + bstr(aqtype + ", TerrariaServer") + bstr(field) + bytes([KIND[kind]])
        self.plan.append((tag, FMT[kind]))

STATICS = [("Terraria.Main", "validateSaves", "bool"), ("Terraria.Main", "WorldRollingBackupsCountToKeep", "i32"),
           ("Terraria.Main", "maxTilesX", "i32"), ("Terraria.Main", "maxTilesY", "i32"),
           ("Terraria.Main", "spawnTileX", "i32"), ("Terraria.Main", "spawnTileY", "i32"), ("Terraria.Main", "time", "f64"),
           ("Terraria.Main", "dayTime", "bool"), ("Terraria.Main", "worldSurface", "f64"), ("Terraria.Main", "rockLayer", "f64"),
           ("Terraria.WorldGen", "loadFailed", "bool"),
           ("Terraria.IO.WorldFile", "_versionNumber", "i32"), ("Terraria.IO.WorldFile", "_isWorldOnCloud", "bool")]

def statics(s, tag):
    for t, f, k in STATICS: s.gets("%s:%s.%s" % (tag, t.split(".")[-1], f), t, f, k)

def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()

def fresh_copy(name, source=None):
    os.makedirs(WORK, exist_ok=True)
    dst = os.path.join(WORK, name + ".wld")
    for ext in ("", ".bak", ".bak2"):
        if os.path.exists(dst + ext): os.remove(dst + ext)
    shutil.copyfile(source or SOURCE, dst); os.chmod(dst, 0o644)
    return dst

def run_named(name, s):
    data, log, ok = run_host(HOST, OSX, HERE, name, s.end(), check=False)
    if not ok:
        raise SystemExit("host failed: %s\n%s" % (name, "\n".join(l for l in log.splitlines() if "Exception" in l or l.strip().startswith("at "))[:3000]))
    return s.decode(data), log

def tick(s, use=False, mouse=None):
    s.swap("UpdatePlayers")
    s.setf("player", "controlUseItem", "bool", use)
    if mouse:
        s.setf("Main", "screenPosition", "vec2", (0.0, 0.0))
        s.setf("Main", "mouseX", "i32", mouse[0] * 16 + 8); s.setf("Main", "mouseY", "i32", mouse[1] * 16 + 8)
    s.calli("Update", WHO)
    s.swap("UpdateItems"); s.callm("ui", "maininst", "UpdateWorld_Items", [])
