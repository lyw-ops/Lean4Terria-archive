from pathlib import Path
import json
import sys

from banklib import CStream, run_named, setup_native

s = CStream()
setup_native(s, [])
for style in range(-1, 256):
    s.callm2(str(style), "static", "GetItemDrop_Workbenches",
             [("i32", style)], ret="i32", static_type="Terraria.WorldGen")
results, _ = run_named("root_workbench_style_drops", s)
drops = {int(style): value["ret"] for style, value in results if style.lstrip("-").isdigit()}
assert drops[0] == 36
assert len(drops) == 257
Path(sys.argv[1]).write_text(json.dumps(drops, indent=2) + "\n")
non_default = [(style, item) for style, item in drops.items() if item != drops[-1]]
print(f"{len(drops)} native style calls. Fallback {drops[-1]}. Non-default mappings: {non_default}")
