"""Gap probe: IngameFancyUI.OpenVirtualKeyboard(2) on dresser 21 in the server build. -> ../results/open_vk_gap.json"""
import json
from sortlib import *
s = base()
s.setf("player", "chest", "i32", 21); s.setf("player", "chestX", "i32", 3218); s.setf("player", "chestY", "i32", 602)
s.callm2("assetsNull", "static", "ReferenceEquals", [("null", None), ("null", None)], ret="bool", static_type="Terraria.Main") if False else None
s.callm2("open", "static", "OpenVirtualKeyboard", [("i32", 2)], static_type="Terraria.UI.IngameFancyUI")
data, log, ok = run_host(HOST, OSX, HERE, "probe_open_vk", s.end(), check=False)
out = dict(host_ok=ok, log=[l for l in log.splitlines() if "Exception" in l or l.strip().startswith("at ")][:14])
json.dump(out, open(os.path.join(HERE, "..", "results", "open_vk_gap.json"), "w"), indent=1); print(json.dumps(out, indent=1))
