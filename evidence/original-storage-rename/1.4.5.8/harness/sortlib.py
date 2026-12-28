"""ItemSorting probes on vanilla Terraria 1.4.5.8 (read-only Steam install, private Mono host, isolated HOME).
World = read-only copy source/seed42_small.wld copied into work/ per run; player 1 is a fresh local Classic player."""
import os, sys, json, shutil, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from banklib import *            # CStream, setup_native, put, player_reg, regf, regidx, regsetf, sf2reg, run_named ...
WORKDIR = os.path.join(HERE, "work"); os.makedirs(WORKDIR, exist_ok=True)
WLD = os.path.join(WORKDIR, "seed42_sort.wld")

def fresh_world():
    shutil.copyfile(os.path.join(HERE, "source", "seed42_small.wld"), WLD); os.chmod(WLD, 0o644)
    return WLD

def base(inv=()):
    s = CStream(); setup_native(s, list(inv), stand=2055, floor=296, world=fresh_world())
    # the desktop client runs with a language loaded; Item.Name (compared by three sorting layers) is the en-US text
    s.callm2("setlang", "sfield", "SetLanguage", [("i32", 1)], static_type="Terraria.Localization.LanguageManager", static_field="Instance")
    return s

def run(name, s):
    src = hashlib.sha256(open(os.path.join(HERE, "source", "seed42_small.wld"), "rb").read()).hexdigest()
    res, log = run_named(name, s)
    assert src == hashlib.sha256(open(os.path.join(HERE, "source", "seed42_small.wld"), "rb").read()).hexdigest()
    return res, log
