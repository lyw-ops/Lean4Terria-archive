"""Scene water style probes (vanilla 1.4.5.8, private Mono host, isolated HOME work/home, private world copy work/seed42_sws.wld)."""
import os, struct, json
from craftlib import *
from projlib import regfield, regfarr
import craftlib, plrlib
HERE = os.path.dirname(os.path.abspath(__file__))
WORKD = os.path.join(HERE, "work")
SWORLD = os.path.join(WORKD, "seed42_sws.wld")

def run_work(name, s):
    os.makedirs(os.path.join(WORKD, name + ".save", "Players"), exist_ok=True)
    data, log, ok = run_host(HOST, OSX, WORKD, name, s.end(), check=False)
    if not ok:
        raise SystemExit("host failed: %s\n%s" % (name, "\n".join(l for l in log.splitlines() if "Exception" in l or l.strip().startswith("at ") or "rror" in l)[:4000]))
    return dict(s.decode(data)), log

def sm_reg(s): sf2reg(s, "Terraria.Main", "_playerSceneMetrics")
def smf(s, tag, field, kind): sm_reg(s); regfield(s, tag, field, kind)
def smget(s, tag, prop, kind="i32"): sm_reg(s); s.callm2(tag, "reg", "get_" + prop, [], ret=kind)
def scall(s, tag, typ, name, args=(), ret=None): s.callm2(tag, "static", name, list(args), ret=ret, static_type=typ)
