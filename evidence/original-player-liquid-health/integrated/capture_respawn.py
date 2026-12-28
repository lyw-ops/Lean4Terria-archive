"""Capture original spawn, immunity and buff tables for the desktop health integration."""
import json
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "probe"))
from hlib import PF, RStream, WHO, load_replica
from droplib import client_init
from plrlib import run_named

s = RStream()
load_replica(s)
client_init(s)
s.callstatic("Terraria.Lighting", "Initialize")
s.callstatic("Terraria.Map.MapHelper", "Initialize")
s.combat_font_stub()
s.setf("Main", "myPlayer", "i32", WHO)
s.gets("skipLockout", "Terraria.Player", "DeadSkipLockoutTime", "i32")
s.gets("timerMax", "Terraria.Player", "respawnTimerMax", "i32")
for label, field in (("persistent", "persistentBuff"), ("noSave", "buffNoSave")):
    s.sf2reg("Terraria.Main", field)
    s.dumpreg(label)
s.defsnap([("player", field, kind) for field, kind in PF])
for max_life in (100, 180, 220, 500):
    s.new_player()
    s.register(WHO)
    s.newinto("Terraria.Player+SavedPlayerDataWithAnnoyingRules", "player", "savedPerPlayerFieldsThatArentInThePlayerClass")
    s.callm2("creative", "sfield", "ResetDataForNewPlayer", [("player", None)], static_type="Terraria.GameContent.Creative.CreativePowerManager", static_field="Instance")
    s.setf("player", "active", "bool", True)
    s.spawn(1)
    for field, kind, value in [
        ("statLife", "i32", 0), ("statLifeMax", "i32", max_life), ("statLifeMax2", "i32", max_life),
        ("breath", "i32", 2), ("breathCD", "i32", 4), ("respawnTimer", "i32", 2),
        ("dead", "bool", True), ("position", "vec2", (16128.0, 1718.0)),
        ("velocity", "vec2", (2.0, -4.0)), ("lifeRegenTime", "f32", 7.0),
        ("lifeRegenCount", "i32", -9)
    ]:
        s.setf("player", field, kind, value)
    s.snap(f"{max_life}.start")
    for tick in range(1, 4):
        s.callm2s("swap", "Terraria.Main", "SwapRandom", [("str", "UpdatePlayers")])
        s.keys(set())
        s.calli("Update", WHO)
        s.snap(f"{max_life}.{tick}")

records, _ = run_named("liquid_health_integrated_respawn", s)
result = dict(records)
for name in ("persistent", "noSave"):
    result[name] = [i for i, value in enumerate(result[name]) if value]
(here / "respawn-native.json").write_text(json.dumps(result, indent=2) + "\n")
for name in ("skipLockout", "timerMax", "persistent", "noSave", "100.1", "100.2", "180.2", "220.2", "500.2", "220.3"):
    v = result[name]
    if isinstance(v, dict):
        v = {f:v[f] for f in ("statLife", "breath", "breathCD", "immune", "immuneTime", "immuneNoBlink", "dead",
                              "respawnTimer", "lifeRegenTime", "lifeRegenCount", "position", "velocity")}
    print(name, v)
